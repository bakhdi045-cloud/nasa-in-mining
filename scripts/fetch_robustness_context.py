"""Public context for the robustness study (protocol cases/benguerir-opera-robustness/protocol.json, priority 1).

Reads, from public sources and without any account:
  - Copernicus DEM GLO-30 (COG on AWS open data), window around the study footprint widened by 10 km (+ margin);
  - ESA WorldCover 2020 v100 (COG on AWS), same window;
  - OSM quarry / industrial / mineshaft polygons through the Overpass API (raw response kept);
  - the Maus et al. (2022) v2 global mining polygons from the local cache (.cache/public-research), clipped to the window.
Writes crops to cases/benguerir-opera-robustness/inputs/ and their provenance (URL, read time, SHA-256, licence).
No radar value is read here.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

import sqlite3
import numpy as np
from pyproj import Transformer
import rasterio
from rasterio.windows import from_bounds
import requests
from shapely import wkb
from shapely.geometry import box, mapping, shape, Polygon, LineString
from shapely.ops import polygonize, transform, unary_union

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "cases/benguerir-opera-robustness"
OUT = CASE / "inputs"
ZONES = ROOT / "cases/benguerir-public-pilot/output/zones.geojson"
GPKG = ROOT / ".cache/public-research/global_mining_polygons_v2.gpkg"
DEM_URL = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N32_00_W008_00_DEM/Copernicus_DSM_COG_10_N32_00_W008_00_DEM.tif"
WC_URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v100/2020/map/ESA_WorldCover_10m_2020_v100_N30W009_Map.tif"
OVERPASS = "https://overpass-api.de/api/interpreter"
UA = "nasa-in-mining research script (public data; contact via repository)"
WIDEN_M = 10000 + 2000          # 10 km ring + 2 km margin for the 500 m exclusion buffer and slope edges
ENV = {"AWS_NO_SIGN_REQUEST": "YES", "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_USERAGENT": UA, "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def window_wgs84():
    study = shape(next(f for f in json.loads(ZONES.read_text(encoding="utf-8"))["features"] if f["id"] == "study")["geometry"])
    fwd = Transformer.from_crs(4326, 32629, always_xy=True).transform
    inv = Transformer.from_crs(32629, 4326, always_xy=True).transform
    s = transform(fwd, study)
    w, so, e, n = s.bounds
    utm = box(w - WIDEN_M, so - WIDEN_M, e + WIDEN_M, n + WIDEN_M)
    return transform(inv, utm).bounds, utm.bounds


def crop(url: str, bounds_wgs, out: Path) -> dict:
    with rasterio.Env(**ENV):
        with rasterio.open(url) as src:
            win = from_bounds(*bounds_wgs, src.transform).round_offsets().round_lengths()
            arr = src.read(1, window=win)
            prof = src.profile.copy()
            prof.update(width=arr.shape[1], height=arr.shape[0], transform=src.window_transform(win), driver="GTiff",
                        compress="deflate", tiled=False, blockxsize=None, blockysize=None)
            prof.pop("blockxsize"), prof.pop("blockysize")
            tags = src.tags()
    with rasterio.open(out, "w", **prof) as dst:
        dst.write(arr, 1)
    return {"url": url, "read_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "file": out.relative_to(ROOT).as_posix(),
            "sha256": sha(out), "shape": list(arr.shape), "crs": str(prof["crs"]), "dtype": str(arr.dtype), "source_tags": {k: tags[k] for k in list(tags)[:12]}}


def overpass(bounds_wgs) -> dict:
    w, s, e, n = bounds_wgs
    q = f"""[out:json][timeout:120];
(way["landuse"~"quarry|industrial"]({s},{w},{n},{e});
 relation["landuse"~"quarry|industrial"]({s},{w},{n},{e});
 way["man_made"="mineshaft"]({s},{w},{n},{e});
 way["industrial"="mine"]({s},{w},{n},{e}););
out geom;"""
    r = requests.post(OVERPASS, data={"data": q}, headers={"User-Agent": UA}, timeout=200)
    r.raise_for_status()
    raw = r.json()
    path = OUT / "osm_overpass_quarry_industrial.json"
    path.write_text(json.dumps(raw, sort_keys=True), encoding="utf-8", newline="\n")
    polys = []
    for el in raw.get("elements", []):
        tags = el.get("tags", {})
        if el["type"] == "way" and el.get("geometry"):
            pts = [(p["lon"], p["lat"]) for p in el["geometry"]]
            if len(pts) >= 4 and pts[0] == pts[-1]:
                polys.append((Polygon(pts), {"osm": f"way/{el['id']}", **{k: tags.get(k) for k in ("landuse", "man_made", "industrial", "name")}}))
        elif el["type"] == "relation":
            lines = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in el.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
            for poly in polygonize(lines):
                polys.append((poly, {"osm": f"relation/{el['id']}", **{k: tags.get(k) for k in ("landuse", "man_made", "industrial", "name")}}))
    fc = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": p, "geometry": mapping(g)} for g, p in polys if g.is_valid and g.area > 0]}
    gj = OUT / "osm_quarry_industrial.geojson"
    gj.write_text(json.dumps(fc), encoding="utf-8", newline="\n")
    return {"endpoint": OVERPASS, "query": q, "read_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "osm_base": raw.get("osm3s", {}).get("timestamp_osm_base"),
            "raw_file": path.relative_to(ROOT).as_posix(), "raw_sha256": sha(path), "polygons_file": gj.relative_to(ROOT).as_posix(), "polygons_sha256": sha(gj),
            "n_polygons": len(fc["features"]), "license": "ODbL-1.0, (c) OpenStreetMap contributors"}


def maus(bounds_wgs) -> dict:
    """GeoPackage read with sqlite3 (standard GPKG binary header + WKB), as in docs/research/.../check_mining_polygons.py."""
    clip = box(*bounds_wgs)
    conn = sqlite3.connect(GPKG.as_uri() + "?mode=ro", uri=True)
    table, col, srs = conn.execute("SELECT table_name, column_name, srs_id FROM gpkg_geometry_columns").fetchone()
    if srs != 4326:
        raise ValueError("expected WGS84")
    envelopes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
    feats = []
    for (blob,) in conn.execute(f'SELECT "{col}" FROM "{table}"'):
        if not blob or blob[:2] != b"GP":
            continue
        g = wkb.loads(blob[8 + envelopes[(blob[3] >> 1) & 7]:])
        if g.intersects(clip):
            feats.append({"type": "Feature", "properties": {}, "geometry": mapping(g)})
    conn.close()
    gj = OUT / "maus2022_mining_polygons_clip.geojson"
    gj.write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8", newline="\n")
    return {"source": "Maus et al. (2022), global mining polygons v2, DOI 10.1594/PANGAEA.942325", "license": "CC BY-SA 4.0", "local_file": GPKG.relative_to(ROOT).as_posix(),
            "local_sha256": sha(GPKG), "srs": srs, "table": table, "n_polygons": len(feats), "clip_file": gj.relative_to(ROOT).as_posix(), "clip_sha256": sha(gj)}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    bounds_wgs, bounds_utm = window_wgs84()
    prov = {"window_wgs84": bounds_wgs, "window_utm29n": bounds_utm, "widen_m": WIDEN_M}
    prov["dem"] = {**crop(DEM_URL, bounds_wgs, OUT / "copernicus_dem_glo30_crop.tif"), "product": "Copernicus DEM GLO-30 (DSM, TanDEM-X 2011-2015)",
                   "license": "Copernicus DEM licence (free use with attribution): (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA"}
    prov["worldcover"] = {**crop(WC_URL, bounds_wgs, OUT / "worldcover2020_v100_crop.tif"), "product": "ESA WorldCover 10 m 2020 v100", "license": "CC BY 4.0, (c) ESA WorldCover project 2020 / Contains modified Copernicus Sentinel data (2020) processed by ESA WorldCover consortium"}
    try:
        prov["osm"] = overpass(bounds_wgs)
    except Exception as exc:  # recorded, never hidden
        prov["osm"] = {"status": "missing", "error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    prov["maus"] = maus(bounds_wgs)
    (OUT / "provenance.json").write_text(json.dumps(prov, indent=1, default=str), encoding="utf-8", newline="\n")
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk in ("sha256", "n_polygons", "shape", "status", "error")}) for k, v in prov.items()}, default=str, indent=1))


if __name__ == "__main__":
    sys.exit(main())

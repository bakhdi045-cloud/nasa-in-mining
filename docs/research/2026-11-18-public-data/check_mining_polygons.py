"""Download the public Maus et al. v2 GeoPackage to ignored cache and inspect Benguerir.

Metadata result only is written to the research folder. No study boundary is changed.
Source: DOI 10.1594/PANGAEA.942325, CC BY-SA 4.0, imagery baseline 2019.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3

import requests
from shapely import wkb
from shapely.geometry import box, shape
from shapely.ops import transform, unary_union
from pyproj import Transformer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
URL = "https://download.pangaea.de/dataset/942325/files/global_mining_polygons_v2.gpkg"
TARGET = ROOT / ".cache/public-research/global_mining_polygons_v2.gpkg"
LIMIT = 30 * 1024 * 1024


def main():
    result = {"checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source_url": URL,
              "doi": "10.1594/PANGAEA.942325", "license": "CC-BY-SA-4.0", "imagery_baseline": "2019",
              "scope": "spatial intersection with mapped study area; not an operator boundary or a change reference"}
    try:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        if not TARGET.exists():
            r = requests.get(URL, headers={"User-Agent": "Benguerir-public-research/1.0"}, stream=True, timeout=(10, 60))
            r.raise_for_status()
            raw = bytearray()
            for chunk in r.iter_content(65536):
                raw.extend(chunk)
                if len(raw) > LIMIT:
                    raise ValueError("dataset exceeds bounded download size")
            if not raw.startswith(b"SQLite format 3"):
                raise ValueError("response is not a SQLite GeoPackage")
            TARGET.write_bytes(raw)
        raw = TARGET.read_bytes()
        result.update({"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
        conn = sqlite3.connect(TARGET.as_uri() + "?mode=ro", uri=True)
        table, col, srs = conn.execute("SELECT table_name, column_name, srs_id FROM gpkg_geometry_columns").fetchone()
        assert srs == 4326, "expected WGS84"
        assert re.fullmatch(r"[A-Za-z0-9_]+", table) and re.fullmatch(r"[A-Za-z0-9_]+", col)
        aoi = box(-7.9135, 32.1641, -7.7417, 32.3480)
        zones = json.loads((ROOT / "cases/benguerir-surface-study/zones.geojson").read_text(encoding="utf-8"))
        study = shape(next(f for f in zones["features"] if f["id"] == "study")["geometry"])
        control = shape(next(f for f in zones["features"] if f["id"] == "control")["geometry"])
        hits = []
        envelopes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
        for (blob,) in conn.execute(f'SELECT "{col}" FROM "{table}"'):
            if not blob or blob[:2] != b"GP":
                continue
            g = wkb.loads(blob[8 + envelopes[(blob[3] >> 1) & 7]:])
            if g.intersects(aoi):
                hits.append(g)
        conn.close()
        local = unary_union(hits)
        project = Transformer.from_crs(4326, 32629, always_xy=True).transform
        st, mp = transform(project, study), transform(project, local)
        ct = transform(project, control)
        result.update({"status": "downloaded_and_intersection_checked", "polygons_intersecting_bbox": len(hits),
                       "historical_study_area_km2": st.area / 1e6, "mining_polygons_area_inside_bbox_km2": transform(project, local.intersection(aoi)).area / 1e6,
                       "fraction_historical_study_overlapping_published_polygons": st.intersection(mp).area / st.area,
                       "control_area_km2": ct.area / 1e6,
                       "control_overlap_published_mining_km2": ct.intersection(mp).area / 1e6,
                       "fraction_control_overlapping_published_polygons": ct.intersection(mp).area / ct.area,
                       "warning": "Containment is not boundary accuracy; polygons may include mining infrastructure and predate the radar observations."})
    except Exception as exc:
        result.update({"status": "check_failed", "exception": type(exc).__name__})
    (HERE / "mining_polygons_check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

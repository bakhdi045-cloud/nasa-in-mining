"""Inventory of REAL optical observations that could support an independent, strict, reserve reference lot (no radar values used).

For each HH radar window that has a sufficient temporal reference (development windows listed too, flagged as such) the script
asks the public catalogues, with pagination and recorded provenance, for scenes that bracket the radar acquisitions:
    before scene : 0 <= start(earlier radar acquisition) - scene <= 3.0 days
    after scene  : 0 <= scene - start(later radar acquisition)   <= 3.0 days
using exact UTC datetimes (3.2 days is not 3 days; scenes just outside are listed with their exact excess).

Sources queried (all public metadata, no purchase, no token printed):
  - Sentinel-2 L2A, Earth Search STAC (the source of the study's optical data);
  - NASA HLS S30 / L30 v2.0 through CMR (LP DAAC);
  - Landsat Collection 2 Level-2 through the Earth Search STAC (metadata; the assets are requester-pays on AWS: access is probed, not assumed).
Physical acquisitions are identified across distributors: an HLS S30 granule is a Sentinel-2 acquisition (same sensing time and tile),
an HLS L30 / Landsat scene is a Landsat acquisition; several products of one acquisition are ONE acquisition.

Local quality is recomputed on the study and control regions from the Sentinel-2 scene classification (SCL), not from the tile cloud
percentage; scenes missing from the local cache are read (SCL + bands, study window only) from the public COGs.

Outputs (cases/benguerir-surface-study/optical_inventory/): inventory.json, inventory.csv, INVENTORY.md, catalogue_responses/*.json.gz
Run: python scripts/inventory_optical_references.py [--no-download]
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timedelta, timezone
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys

import numpy as np
import rasterio
import requests
from rasterio.features import geometry_mask
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nasa_in_mining.access import sentinel2 as s2acc  # noqa: E402
from nasa_in_mining.access.remote import USER_AGENT  # noqa: E402

CASE = ROOT / "cases" / "benguerir-surface-study"
OUT = CASE / "optical_inventory"
STRICT_D, EXPLORATORY_D = 3.0, 8.0
CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"
EARTH = "https://earth-search.aws.element84.com/v1/search"
SCL_CLEAR = (4, 5, 6)


def family(source: str) -> str:
    return "sentinel2" if source in ("sentinel-2-l2a", "hls-s30-v2.0") else "landsat"


def dt(s: str) -> datetime:
    s = s.replace("Z", "+00:00")
    d = datetime.fromisoformat(s[:26] if "." in s else s[:19]) if "+" not in s else datetime.fromisoformat(s)
    return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)


def save_response(name: str, payload) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "catalogue_responses").mkdir(exist_ok=True)
    raw = json.dumps(payload, sort_keys=True).encode()
    path = OUT / "catalogue_responses" / f"{name}.json.gz"
    with gzip.GzipFile(filename="", mode="wb", fileobj=open(path, "wb"), mtime=0) as g:
        g.write(raw)
    return {"file": f"catalogue_responses/{name}.json.gz", "sha256_uncompressed": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def _req(method: str, url: str, tries: int = 4, **kw):
    """requests with bounded retries on timeouts / server errors; every failure after the last try is raised, never hidden."""
    import time
    for i in range(tries):
        try:
            r = requests.request(method, url, **kw)
            if r.status_code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(3 * (i + 1))
                continue
            return r
        except (requests.Timeout, requests.ConnectionError):
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def stac_search(collection: str, bbox, start: str, end: str, limit: int = 100) -> dict:
    body = {"collections": [collection], "bbox": list(bbox), "datetime": f"{start}/{end}", "limit": limit}
    url, method, items, pages, matched, requests_log = EARTH, "POST", {}, 0, None, []
    cur = body
    while url:
        r = _req(method, url, json=cur if method == "POST" else None, headers={"User-Agent": USER_AGENT}, timeout=90)
        requests_log.append({"url": url, "method": method, "status": r.status_code})
        r.raise_for_status()
        page = r.json()
        pages += 1
        matched = page.get("numberMatched", matched)
        for it in page.get("features", []):
            items.setdefault(it["id"], it)
        nxt = next((link for link in page.get("links", []) if link.get("rel") == "next"), None)
        if not nxt or not page.get("features"):
            break
        url, method = nxt["href"], nxt.get("method", "GET")
        if method == "POST":
            cur = {**cur, **nxt.get("body", {})} if nxt.get("merge") else nxt.get("body", cur)
        if pages > 100:
            raise RuntimeError("pagination did not terminate")
    return {"request": body, "endpoint": EARTH, "requested_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "pages": pages,
            "number_matched": matched, "n_unique": len(items), "complete": matched is None or matched == len(items), "http": requests_log,
            "items": sorted(items.values(), key=lambda i: i["properties"]["datetime"])}


def cmr_search(short_name: str, bbox, start: str, end: str, page_size: int = 200) -> dict:
    params = {"short_name": short_name, "bounding_box": ",".join(map(str, bbox)), "temporal": f"{start},{end}", "page_size": page_size, "sort_key": "start_date"}
    headers, found, pages, hits, log = {"User-Agent": USER_AGENT}, {}, 0, None, []
    while True:
        r = _req("GET", CMR, params=params, headers=headers, timeout=120)
        log.append({"status": r.status_code})
        r.raise_for_status()
        pages += 1
        hits = int(r.headers.get("CMR-Hits", hits or 0))
        ents = r.json()["feed"]["entry"]
        for e in ents:
            found.setdefault(e["id"], e)
        after = r.headers.get("CMR-Search-After")
        if not ents or not after or len(found) >= hits:
            break
        headers = {**headers, "CMR-Search-After": after}
    return {"request": params, "endpoint": CMR, "requested_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "pages": pages,
            "number_matched": hits, "n_unique": len(found), "complete": hits == len(found), "http": log,
            "items": sorted(found.values(), key=lambda e: e["time_start"])}


def windows_from_study() -> list[dict]:
    s = json.loads((CASE / "output" / "study.json").read_text(encoding="utf-8"))
    acq = {a["acquisition_id"]: a for a in s["acquisitions"]}
    out = []
    for w in s["windows"]:
        p = next(x for x in w["pols"] if x["pol"] == "HH")
        if w["status"] != "computed" or p["baseline"]["status"] != "ok":
            continue
        out.append({"window_id": w["window_id"], "direction": w["direction"], "development": w["development_window"],
                    "t0": dt(acq[w["before_id"]]["time_utc"]), "t1": dt(acq[w["after_id"]]["time_utc"]),
                    "before_acq": w["before_id"], "after_acq": w["after_id"], "baseline_pairs": p["baseline"]["n_pairs"]})
    return out, s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-download", action="store_true", help="catalogue and local cache only")
    args = ap.parse_args()
    wins, study = windows_from_study()
    zones = json.loads((CASE / "zones.geojson").read_text(encoding="utf-8"))
    geoms = {f["id"]: shape(f["geometry"]) for f in zones["features"]}
    region = unary_union([geoms["study"], geoms["control"]])
    bbox = region.bounds
    start = (min(w["t0"] for w in wins) - timedelta(days=EXPLORATORY_D)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end = (max(w["t1"] for w in wins) + timedelta(days=EXPLORATORY_D)).strftime("%Y-%m-%dT%H:%M:%SZ")
    queries = {}
    queries["s2_l2a_earthsearch"] = stac_search("sentinel-2-l2a", bbox, start, end)
    queries["hls_s30_cmr"] = cmr_search("HLSS30", bbox, start, end)
    queries["hls_l30_cmr"] = cmr_search("HLSL30", bbox, start, end)
    try:
        queries["landsat_c2_l2_earthsearch"] = stac_search("landsat-c2-l2", bbox, start, end)
    except Exception as exc:                                           # recorded, never hidden
        queries["landsat_c2_l2_earthsearch"] = {"error": f"{type(exc).__name__}: {exc}", "items": [], "n_unique": 0, "complete": False}
    provenance = {}
    for name, q in queries.items():
        provenance[name] = {k: v for k, v in q.items() if k != "items"} | ({"response": save_response(name, q["items"])} if q["items"] else {})

    # ---- normalise every catalogue item to a physical acquisition
    cands = []
    for it in queries["s2_l2a_earthsearch"]["items"]:
        pr = it["properties"]
        poly = shape(it["geometry"])
        dtk = pr.get("s2:datatake_id", "")                                            # one datatake = one overpass = one physical acquisition (tiles 29SPR and 29SNR share it)
        cands.append({"source": "sentinel-2-l2a", "product_id": it["id"], "acquisition": f"S2:{dtk[5:20] if dtk else pr['datetime'][:19]}",
                      "platform": pr.get("platform"), "utc": pr["datetime"], "tile": pr.get("grid:code"), "resolution_m": 10, "tile_cloud_pct": pr.get("eo:cloud_cover"),
                      "footprint_covers_region": bool(poly.buffer(1e-6).contains(region)), "access": "public COG (Earth Search)", "item": it})
    for e in queries["hls_s30_cmr"]["items"]:
        m = re.search(r"HLS\.S30\.T(\w+)\.(\d{7})T(\d{6})", e["title"])
        sens = datetime.strptime(m.group(2) + m.group(3), "%Y%j%H%M%S").replace(tzinfo=timezone.utc) if m else dt(e["time_start"])
        cands.append({"source": "hls-s30-v2.0", "product_id": e["title"], "acquisition": f"S2:{sens.strftime('%Y%m%dT%H%M%S')}",       # HLS names the Sentinel-2 datatake start "platform": "Sentinel-2 (HLS S30)",
                      "utc": sens.isoformat(), "tile": m.group(1) if m else None, "resolution_m": 30, "tile_cloud_pct": None, "footprint_covers_region": None,
                      "access": "LP DAAC Earthdata cloud (token required)", "item": {"concept_id": e["id"], "time_start": e["time_start"]}})
    for e in queries["hls_l30_cmr"]["items"]:
        m = re.search(r"HLS\.L30\.T(\w+)\.(\d{7})T(\d{6})", e["title"])
        sens = datetime.strptime(m.group(2) + m.group(3), "%Y%j%H%M%S").replace(tzinfo=timezone.utc) if m else dt(e["time_start"])
        cands.append({"source": "hls-l30-v2.0", "product_id": e["title"], "acquisition": f"LANDSAT:{sens.strftime('%Y-%m-%dT%H')}", "platform": "Landsat 8/9 (HLS L30)",   # same date and hour = one overpass
                      "utc": sens.isoformat(), "tile": m.group(1) if m else None, "resolution_m": 30, "tile_cloud_pct": None, "footprint_covers_region": None,
                      "access": "LP DAAC Earthdata cloud (token required)", "item": {"concept_id": e["id"], "time_start": e["time_start"]}})
    for it in queries["landsat_c2_l2_earthsearch"]["items"]:
        pr = it["properties"]
        cands.append({"source": "landsat-c2-l2", "product_id": it["id"], "acquisition": f"LANDSAT:{pr['datetime'][:13]}", "platform": pr.get("platform"), "utc": pr["datetime"],
                      "tile": f"{pr.get('landsat:wrs_path')}/{pr.get('landsat:wrs_row')}", "resolution_m": 30, "tile_cloud_pct": pr.get("eo:cloud_cover"),
                      "footprint_covers_region": bool(shape(it["geometry"]).buffer(1e-6).contains(region)), "access": "AWS usgs-landsat (requester pays) / USGS EROS login: not probed as available",
                      "item": it})

    # ---- local quality (Sentinel-2 SCL on study and control) ; read scenes missing from the cache
    s2dir = ROOT / "data" / "S2"
    ref = next(s2dir.glob("*/stack.tif"))
    with rasterio.open(ref) as src:
        tr, shp, epsg, crs = src.transform, (src.height, src.width), src.crs.to_epsg(), src.crs
    from pyproj import Transformer
    from shapely.ops import transform as stransform
    fwd = Transformer.from_crs(4326, epsg, always_xy=True).transform
    mask = {k: geometry_mask([mapping(stransform(fwd, geoms[k]))], out_shape=shp, transform=tr, invert=True) for k in ("study", "control")}
    bounds_utm = (tr.c, tr.f + tr.e * shp[0], tr.c + tr.a * shp[1], tr.f)
    local_log = []

    def s2_quality(c):
        if c["source"] != "sentinel-2-l2a" or c["tile"] != "MGRS-29SPR":
            return None
        folder = s2dir / c["product_id"]
        if not (folder / "scl.tif").exists():
            if args.no_download:
                return {"status": "not_in_local_cache"}
            try:
                rec = s2acc.read_item(c["item"], bounds_utm, epsg, s2dir)
                local_log.append({"product_id": c["product_id"], "action": "read the study window from the public COGs", "bytes_note": "SCL + 6 bands, study window only", "sha256": rec["files"]})
            except Exception as exc:
                return {"status": f"access_error: {type(exc).__name__}: {exc}"}
        with rasterio.open(folder / "scl.tif") as src:
            scl = src.read(1)
        clear = np.isin(scl, SCL_CLEAR)
        # context-clear per 21 x 21 cell window is evaluated for the pair, not the scene
        return {"status": "ok", "clear_study": float(clear[mask["study"]].mean()), "clear_control": float(clear[mask["control"]].mean()), "scl_path": str((folder / "scl.tif").relative_to(ROOT)),
                "scl_sha256": json.loads((folder / "provenance.json").read_text(encoding="utf-8"))["files"]["scl.tif"]}

    for c in cands:
        c["quality"] = s2_quality(c) if c["source"] == "sentinel-2-l2a" else None


    # ---- HLS L30 Fmask on the study and control regions (Landsat family). DIAGNOSTIC: the bit layout used (bit 1 cloud, bit 2 adjacent to
    # cloud/shadow, bit 3 cloud shadow; 255 = fill) was read in TEXT only from the Google Earth Engine catalogue mirror of the LP DAAC metadata;
    # the official table (HLS User Guide v2, Table 4) is an image that could not be read here. It is therefore recorded as unverified.
    from nasa_in_mining.access import remote as _remote
    fmask_quality = {}
    need = set()
    for w in wins:
        if w["development"]:
            continue
        for c in cands:
            if c["source"] == "hls-l30-v2.0" and c["tile"] == "29SPR":
                t = dt(c["utc"])
                if 0 <= (w["t0"] - t).total_seconds() / 86400 <= STRICT_D or 0 <= (t - w["t1"]).total_seconds() / 86400 <= STRICT_D:
                    need.add(c["product_id"])
    ents = {e["title"]: e for e in queries["hls_l30_cmr"]["items"]}
    for pid in sorted(need):
        link = next((l["href"] for l in ents[pid].get("links", []) if l["href"].endswith("Fmask.tif")), None)
        if args.no_download or not link:
            fmask_quality[pid] = {"status": "not_read"}
            continue
        try:
            rf = _remote.RangeFile(link)
            with rasterio.Env(GDAL_HTTP_USERAGENT=USER_AGENT):
                with rasterio.open(rf._signed) as src:
                    from rasterio.windows import from_bounds as _fb
                    from pyproj import Transformer as _T
                    tt = _T.from_crs(4326, src.crs, always_xy=True).transform
                    zs = {k: stransform(tt, geoms[k]) for k in ("study", "control")}
                    xmin, ymin, xmax, ymax = unary_union(list(zs.values())).bounds
                    win = _fb(xmin, ymin, xmax, ymax, src.transform).round_offsets().round_lengths()
                    arr = src.read(1, window=win, boundless=True, fill_value=255)
                    wt = src.window_transform(win)
            out = {"status": "ok_unverified_bit_layout", "bits_used": "bit1 cloud, bit2 adjacent cloud/shadow, bit3 cloud shadow (GEE mirror); fill 255", "resolution_m": abs(wt.a)}
            clear = ((arr & 0b1110) == 0) & (arr != 255)
            for k, g in zs.items():
                m = geometry_mask([mapping(g)], out_shape=arr.shape, transform=wt, invert=True)
                out[f"clear_{k}"] = float(clear[m].mean()) if m.any() else None
            fmask_quality[pid] = out
        except Exception as exc:
            fmask_quality[pid] = {"status": f"access_error: {type(exc).__name__}: {str(exc)[:100]}"}
    acq_q = {}
    for c in cands:
        if c["source"] == "hls-l30-v2.0" and c["product_id"] in fmask_quality and fmask_quality[c["product_id"]].get("status", "").startswith("ok"):
            acq_q[c["acquisition"]] = fmask_quality[c["product_id"]]
    for c in cands:
        if c["source"] in ("landsat-c2-l2", "hls-l30-v2.0") and c["acquisition"] in acq_q:
            c["quality"] = {**acq_q[c["acquisition"]], "status": "ok", "scl_path": None, "scl_sha256": None, "note": "HLS L30 Fmask of the same Landsat acquisition (bit layout from a mirror, unverified)"}

    # ---- per window: bracketing candidates with exact deltas
    rows = []
    for w in wins:
        for c in cands:
            t = dt(c["utc"])
            before_gap = (w["t0"] - t).total_seconds() / 86400
            after_gap = (t - w["t1"]).total_seconds() / 86400
            for role, gap in (("before", before_gap), ("after", after_gap)):
                if -0.0 <= gap <= EXPLORATORY_D:
                    q = c["quality"] or {}
                    usable = (q.get("status") == "ok" and q["clear_study"] >= 0.9 and q["clear_control"] >= 0.8)
                    reason = ("within the strict bracket" if gap <= STRICT_D else f"outside the strict 3.0 d bracket by {gap - STRICT_D:.2f} d")
                    if c["source"] == "sentinel-2-l2a" and c["tile"] != "MGRS-29SPR":
                        reason += "; other tile (not read)"
                    elif c["source"] == "sentinel-2-l2a" and q.get("status") == "ok" and not usable:
                        reason += f"; local clear fraction {q['clear_study']:.2f} study / {q['clear_control']:.2f} control (required 0.90 / 0.80)"
                    elif c["source"] != "sentinel-2-l2a" and q.get("status") == "ok":
                        reason += (f"; Landsat-family local clear fraction {q['clear_study']:.2f} study / {q['clear_control']:.2f} control (Fmask bit layout unverified)"
                                   if usable else f"; Landsat-family local clear fraction {q['clear_study']:.2f} study / {q['clear_control']:.2f} control (required 0.90 / 0.80; Fmask bit layout unverified)")
                    elif c["source"] != "sentinel-2-l2a":
                        reason += "; quality not assessed (30 m product / other distributor)"
                    rows.append({"window_id": w["window_id"], "development": w["development"], "radar_t0": w["t0"].isoformat(), "radar_t1": w["t1"].isoformat(), "role": role,
                                 "source": c["source"], "product_id": c["product_id"], "physical_acquisition": c["acquisition"], "scene_utc": c["utc"],
                                 "offset_days": round(gap, 4), "within_strict": gap <= STRICT_D, "resolution_m": c["resolution_m"], "tile": c["tile"],
                                 "tile_cloud_pct": c["tile_cloud_pct"], "clear_study": q.get("clear_study"), "clear_control": q.get("clear_control"),
                                 "quality_status": q.get("status", "not_assessed"), "usable_nominal": bool(usable) if q.get("status") == "ok" else None, "quality_source": ("Sentinel-2 SCL (local cache)" if c["source"] == "sentinel-2-l2a" else "HLS L30 Fmask (mirror bit layout, unverified)" if q.get("status") == "ok" else None),
                                 "access": c["access"], "reason": reason,
                                 "role_for_lot": "development" if w["development"] else "reserve_candidate",
                                 "admissible_strict_reserve": (None if (q.get("status") != "ok" or (c["source"] == "sentinel-2-l2a" and c["tile"] != "MGRS-29SPR")) else
                                                               bool(gap <= STRICT_D and usable and not w["development"])),
                                 "quality_note": q.get("note") or q.get("bits_used"),
                                 "local_scl": q.get("scl_path"), "local_scl_sha256": (q.get("scl_sha256"))})
    # ---- strict pairs per window and the maximum number of independent strict groups
    by_w = {}
    for w in wins:
        rs = [r for r in rows if r["window_id"] == w["window_id"]]
        bef = [r for r in rs if r["role"] == "before" and r["within_strict"]]
        aft = [r for r in rs if r["role"] == "after" and r["within_strict"]]
        pairs = []
        for b, a in itertools.product(bef, aft):
            if b["physical_acquisition"] == a["physical_acquisition"]:
                continue
            if family(b["source"]) != family(a["source"]):        # a before/after pair must come from one sensor family (S2 incl. HLS S30, or Landsat incl. HLS L30)
                continue
            ok = bool(b["usable_nominal"] and a["usable_nominal"])
            pairs.append({"before": b["product_id"], "after": a["product_id"], "acq": {b["physical_acquisition"], a["physical_acquisition"]}, "usable_nominal_sentinel2": ok,
                          "sources": [b["source"], a["source"]], "same_source_family": b["source"] == a["source"]})
        by_w[w["window_id"]] = {"strict_before": len(bef), "strict_after": len(aft), "pairs": pairs}
    # independence: collapse products of one physical acquisition; development acquisitions are excluded for the reserve lot
    dev_acq = set()
    for w in wins:
        if w["development"]:
            for pr in by_w[w["window_id"]]["pairs"]:
                dev_acq |= pr["acq"]

    def best_groups(only_usable: bool):
        opts = {}
        for w in wins:
            if w["development"]:
                continue
            ps = [p for p in by_w[w["window_id"]]["pairs"] if (p["usable_nominal_sentinel2"] or not only_usable) and not (p["acq"] & dev_acq)]
            # a distinct physical acquisition set per option
            opts[w["window_id"]] = [frozenset(p["acq"]) for p in ps]
        best = []
        ws = [k for k, v in opts.items() if v]
        for r in range(len(ws), 0, -1):
            for comb in itertools.combinations(ws, r):
                for choice in itertools.product(*[opts[k] for k in comb]):
                    flat = [a for c_ in choice for a in c_]
                    if len(flat) == len(set(flat)):
                        return {"max_independent_groups": r, "windows": list(comb), "example": [sorted(c_) for c_ in choice]}
        return {"max_independent_groups": 0, "windows": [], "example": []}

    # ---- access probes for the 30 m families (no bit is read: the HLS Fmask table could not be read as text, see INVENTORY.md)
    from nasa_in_mining.access import remote
    probes = {}
    strict_non_dev = {(r["window_id"], r["product_id"]) for r in rows if r["within_strict"] and not r["development"] and family(r["source"]) == "landsat"}
    by_pid = {c["product_id"]: c for c in cands}
    seen = set()
    for _, pid in sorted(strict_non_dev):
        if pid in seen:
            continue
        seen.add(pid)
        c = by_pid[pid]
        try:
            if c["source"] == "landsat-c2-l2":
                href = c["item"]["assets"].get("qa_pixel", {}).get("href")
                if href and href.startswith("s3://"):
                    probes[pid] = {"asset": "qa_pixel", "href_scheme": "s3", "result": "not_attempted_s3_requester_pays",
                                   "note": "the asset is an s3:// URI of the usgs-landsat bucket (requester pays): reading it needs an AWS account that pays; none is configured and none is added"}
                    continue
                r = requests.head(href, timeout=30, allow_redirects=True, headers={"User-Agent": USER_AGENT}) if href else None
                probes[pid] = {"asset": "qa_pixel", "href_host": re.sub(r"^(https?://[^/]+).*", r"\1", href or ""), "http_status": None if r is None else r.status_code,
                               "result": "accessible" if (r is not None and r.status_code == 200) else "access_denied_or_requester_pays" if (r is not None and r.status_code in (401, 403)) else "unknown"}
            else:
                href = next((l["href"] for l in by_pid[pid]["item"].get("links", [])), None)
                probes[pid] = {"asset": "Fmask", "result": "not_probed_href_in_cmr_record"}
                ent = next((e for e in queries["hls_l30_cmr"]["items"] if e["title"] == pid), None)
                fm = next((l["href"] for l in (ent or {}).get("links", []) if l["href"].endswith("Fmask.tif")), None)
                if fm:
                    rf = remote.RangeFile(fm)                    # resolves the Earthdata redirect with the local credential (never printed)
                    probes[pid] = {"asset": "Fmask", "href_host": re.sub(r"^(https?://[^/]+).*", r"\1", fm), "result": "accessible_with_earthdata_credential", "size_bytes": rf.size,
                                   "note": "access verified; bits NOT interpreted: the official Fmask bit table (HLS User Guide v2, Table 4) is an image that could not be read as text in this session"}
        except Exception as exc:
            probes[pid] = {"result": f"error: {type(exc).__name__}: {str(exc)[:120]}"}

    # ---- native visible-band resolution of Sentinel-2 (availability, not a claim of more detail at 20 m)
    native = None
    try:
        sample = next(c for c in cands if c["source"] == "sentinel-2-l2a" and c["tile"] == "MGRS-29SPR")
        res = {}
        with rasterio.Env(**s2acc.GDAL_ENV):
            for band in ("blue", "green", "red"):
                with rasterio.open(sample["item"]["assets"][band]["href"]) as src:
                    res[band] = src.res[0]
        native = {"product_id": sample["product_id"], "resolution_m": res}
    except Exception as exc:
        native = {"error": f"{type(exc).__name__}: {exc}"}

    # ---- variant "locally clear units" (protocol 1.2.0, defined before any selection): radar-agnostic universe per Sentinel-2 pair
    from scipy import ndimage
    variant = []
    kblock = 3
    nr, nc = shp[0] // kblock, shp[1] // kblock
    blk = {z: (np.add.reduceat(np.add.reduceat(mask[z].astype(int), np.arange(0, nr * kblock, kblock), axis=0), np.arange(0, nc * kblock, kblock), axis=1) == kblock ** 2) for z in ("study", "control")}
    for w in wins:
        if w["development"]:
            continue
        for pr in by_w[w["window_id"]]["pairs"]:
            if pr["sources"] != ["sentinel-2-l2a", "sentinel-2-l2a"]:
                continue
            pa, pb = by_pid[pr["before"]], by_pid[pr["after"]]
            if pa["tile"] != "MGRS-29SPR" or pb["tile"] != "MGRS-29SPR" or (pa["quality"] or {}).get("status") != "ok" or (pb["quality"] or {}).get("status") != "ok":
                continue
            with rasterio.open(ROOT / pa["quality"]["scl_path"]) as a_, rasterio.open(ROOT / pb["quality"]["scl_path"]) as b_:
                joint = np.isin(a_.read(1), SCL_CLEAR) & np.isin(b_.read(1), SCL_CLEAR)
            frac = ndimage.uniform_filter(joint.astype("float32"), size=21, mode="constant", cval=0.0)
            centres = frac[1:nr * kblock:kblock, 1:nc * kblock:kblock]
            row = {"window_id": w["window_id"], "before": pr["before"], "after": pr["after"], "nominal_usable": pr["usable_nominal_sentinel2"]}
            for z in ("study", "control"):
                tot = int(blk[z].sum())
                kept = int((blk[z] & (centres >= 0.95)).sum())
                row[f"{z}_blocks"] = tot
                row[f"{z}_blocks_locally_clear"] = kept
                row[f"{z}_share_kept"] = round(kept / tot, 4) if tot else None
            variant.append(row)
    def best_groups_family(fam: str, only_usable: bool):
        opts = {}
        for w in wins:
            if w["development"]:
                continue
            opts[w["window_id"]] = [frozenset(p["acq"]) for p in by_w[w["window_id"]]["pairs"]
                                    if family(by_pid[p["before"]]["source"]) == fam and (p["usable_nominal_sentinel2"] or not only_usable) and not (p["acq"] & dev_acq)]
        ws = [k for k, v in opts.items() if v]
        for r in range(len(ws), 0, -1):
            for comb in itertools.combinations(ws, r):
                for choice in itertools.product(*[opts[k] for k in comb]):
                    flat = [a for c_ in choice for a in c_]
                    if len(flat) == len(set(flat)):
                        return {"max_independent_groups": r, "windows": list(comb)}
        return {"max_independent_groups": 0, "windows": []}

    def fam_groups(fam: str):
        opts = {}
        for w in wins:
            if w["development"]:
                continue
            opts[w["window_id"]] = [frozenset(p["acq"]) for p in by_w[w["window_id"]]["pairs"] if family(by_pid[p["before"]]["source"]) == fam and not (p["acq"] & dev_acq)]
        ws = [k for k, v in opts.items() if v]
        for r in range(len(ws), 0, -1):
            for comb in itertools.combinations(ws, r):
                for choice in itertools.product(*[opts[k] for k in comb]):
                    flat = [a for c_ in choice for a in c_]
                    if len(flat) == len(set(flat)):
                        return {"max_independent_groups": r, "windows": list(comb)}
        return {"max_independent_groups": 0, "windows": []}
    by_pid_early = {c["product_id"]: c for c in cands}
    by_pid = by_pid_early
    result = {"by_family_nominal_quality": {"sentinel2": best_groups_family("sentinel2", True), "landsat_unverified_fmask": best_groups_family("landsat", True)},
              "by_family_catalogue_availability_ignoring_quality": {"sentinel2": fam_groups("sentinel2"), "landsat": fam_groups("landsat")},
              "strict_reserve_nominal_any_family": best_groups(True), "strict_reserve_catalogue_availability_ignoring_quality": best_groups(False)}

    inv = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "protocol": "protocol_v1.2.0.json (optical_inventory)",
           "study_run": study["run_id"], "bbox_wgs84": list(bbox), "period": [start, end], "strict_days": STRICT_D, "exploratory_days": EXPLORATORY_D,
           "queries": provenance, "local_reads": local_log, "windows": [{k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in w.items()} for w in wins],
           "per_window": {k: {"strict_before": v["strict_before"], "strict_after": v["strict_after"], "n_pairs": len(v["pairs"]),
                              "n_pairs_usable_nominal": sum(1 for p in v["pairs"] if p["usable_nominal_sentinel2"])} for k, v in by_w.items()},
           "development_acquisitions": sorted(dev_acq), "result": result, "access_probes_landsat_family": probes, "hls_l30_fmask_quality": fmask_quality,
           "sentinel2_native_visible_resolution": native, "variant_locally_clear_units": variant,
           "notes": ["Sentinel-2 L2A scenes of other tiles are listed, not read.", "HLS and Landsat 30 m products are inventoried for availability; their local quality, masks and radiometric factors were not assessed here (see INVENTORY.md).",
                     "An HLS S30 granule derived from a Sentinel-2 scene is the same physical acquisition as that scene."]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "inventory.json").write_text(json.dumps(inv, indent=1, default=str), encoding="utf-8", newline="\n")
    with open(OUT / "inventory.csv", "w", newline="", encoding="utf-8") as f:
        w_ = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w_.writeheader()
        w_.writerows(rows)
    print(json.dumps({"queries": {k: (v.get("n_unique"), v.get("number_matched"), v.get("complete")) for k, v in provenance.items()}, "result": result,
                      "per_window": inv["per_window"]}, indent=1, default=str))


if __name__ == "__main__":
    main()

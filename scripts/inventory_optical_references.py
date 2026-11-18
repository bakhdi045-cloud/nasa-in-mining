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

Local quality (protocol 1.3.0) is measured PER PRODUCT on the study and control regions from the product's own QA band: Sentinel-2 SCL,
HLS Fmask (S30 and L30), Landsat C2 QA_PIXEL; never from a tile cloud percentage and never copied from one product to another.
Every QA crop is stored (qa_chips/*.tif, SHA-256 in inventory.json) so the fractions are recomputed offline by scripts/verify_optical_quality.py.
Statuses: accepted / rejected_quality / rejected_coverage / unknown_not_read / unknown_access_refused / unknown_read_error.
Three bounds are reported: catalogue availability >= possible with unknowns >= confirmed (groups of acquisitions with disjoint physical acquisitions).

Outputs (cases/benguerir-surface-study/optical_inventory/): inventory.json, inventory.csv, INVENTORY.md, catalogue_responses/*.json.gz
Run: python scripts/inventory_optical_references.py [--refresh-catalogues] [--remeasure]
  default: reuse the saved raw catalogue responses and the stored QA chips (deterministic); the flags re-query / re-read.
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
from nasa_in_mining.surface import optical_quality as oq  # noqa: E402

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


PC_STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/"
PC_SAS = "https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2"
PROTOCOL = CASE / "protocol_v1.3.1.json"


def load_saved_catalogues() -> tuple[dict, dict]:
    """The raw responses saved by the previous inventory run (deterministic re-analysis) and their recorded provenance."""
    prev = json.loads((OUT / "inventory.json").read_text(encoding="utf-8"))
    queries = {}
    for name, prov in prev["queries"].items():
        if "response" in prov:
            with gzip.open(OUT / prov["response"]["file"], "rb") as g:
                raw = g.read()
            if hashlib.sha256(raw).hexdigest() != prov["response"]["sha256_uncompressed"]:
                raise RuntimeError(f"saved catalogue response {name} does not match its recorded SHA-256")
            queries[name] = {**prov, "items": json.loads(raw)}
        else:
            queries[name] = {**prov, "items": []}
    return queries, {k: v for k, v in prev["queries"].items()}


def read_window(opener, region_bounds_wgs84, fill: int, dtype=None):
    """Read the QA window covering the study + control bounds from an opened raster; boundless, filled with the product's fill value."""
    from pyproj import Transformer
    from rasterio.windows import from_bounds
    with opener() as src:
        tt = Transformer.from_crs(4326, src.crs, always_xy=True).transform
        xs, ys = zip(*[tt(x, y) for x in (region_bounds_wgs84[0], region_bounds_wgs84[2]) for y in (region_bounds_wgs84[1], region_bounds_wgs84[3])])
        win = from_bounds(min(xs), min(ys), max(xs), max(ys), src.transform).round_offsets().round_lengths()
        arr = src.read(1, window=win, boundless=True, fill_value=fill)
        return arr, src.window_transform(win), src.crs, [int(win.col_off), int(win.row_off), int(win.width), int(win.height)], src.res[0]


def pc_signed(product_id: str):
    """Planetary Computer: anonymous, free, no account. The short-lived SAS token is used in memory and never written or printed."""
    import time
    time.sleep(1.0)                                                # polite pacing: the service answers 429 to bursts
    it = _req("GET", PC_STAC + product_id, tries=6, headers={"User-Agent": USER_AGENT}, timeout=60)
    it.raise_for_status()
    item = it.json()
    tok = _req("GET", PC_SAS, tries=6, headers={"User-Agent": USER_AGENT}, timeout=60)
    tok.raise_for_status()
    qa = item["assets"]["qa_pixel"]
    return qa["href"] + "?" + tok.json()["token"], re.sub(r"\?.*", "", qa["href"]), qa.get("classification:bitfields")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh-catalogues", action="store_true", help="query the catalogues again instead of reusing the saved raw responses")
    ap.add_argument("--remeasure", action="store_true", help="read the QA bands again instead of reusing the stored chips")
    args = ap.parse_args()
    wins, study = windows_from_study()
    zones = json.loads((CASE / "zones.geojson").read_text(encoding="utf-8"))
    geoms = {f["id"]: shape(f["geometry"]) for f in zones["features"]}
    region = unary_union([geoms["study"], geoms["control"]])
    bbox = region.bounds
    start = (min(w["t0"] for w in wins) - timedelta(days=EXPLORATORY_D)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end = (max(w["t1"] for w in wins) + timedelta(days=EXPLORATORY_D)).strftime("%Y-%m-%dT%H:%M:%SZ")
    if args.refresh_catalogues:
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
    else:
        queries, provenance = load_saved_catalogues()

    # ---- normalise every catalogue item to a physical acquisition
    cands = []
    for it in queries["s2_l2a_earthsearch"]["items"]:
        pr = it["properties"]
        poly = shape(it["geometry"])
        dtk = pr.get("s2:datatake_id", "")                                            # one datatake = one overpass = one physical acquisition (tiles 29SPR and 29SNR share it)
        cands.append({"source": "sentinel-2-l2a", "product_id": it["id"], "acquisition": f"S2:{dtk[5:20] if dtk else pr['datetime'][:19]}",
                      "platform": pr.get("platform"), "utc": pr["datetime"], "tile": pr.get("grid:code"), "resolution_m": 10, "tile_cloud_pct": pr.get("eo:cloud_cover"),
                      "footprint_covers_region": bool(poly.buffer(1e-6).contains(region)), "access": "public COG (Earth Search)", "policy": oq.POLICY_S2, "item": it})
    for e in queries["hls_s30_cmr"]["items"]:
        m = re.search(r"HLS\.S30\.T(\w+)\.(\d{7})T(\d{6})", e["title"])
        sens = datetime.strptime(m.group(2) + m.group(3), "%Y%j%H%M%S").replace(tzinfo=timezone.utc) if m else dt(e["time_start"])
        cands.append({"source": "hls-s30-v2.0", "product_id": e["title"], "acquisition": f"S2:{sens.strftime('%Y%m%dT%H%M%S')}",       # HLS names the Sentinel-2 datatake start
                      "platform": "Sentinel-2 (HLS S30)", "utc": sens.isoformat(), "tile": m.group(1) if m else None, "resolution_m": 30, "tile_cloud_pct": None,
                      "footprint_covers_region": None, "access": "LP DAAC Earthdata cloud (token required)", "policy": oq.POLICY_HLS,
                      "item": {"concept_id": e["id"], "time_start": e["time_start"], "links": e.get("links", [])}})
    for e in queries["hls_l30_cmr"]["items"]:
        m = re.search(r"HLS\.L30\.T(\w+)\.(\d{7})T(\d{6})", e["title"])
        sens = datetime.strptime(m.group(2) + m.group(3), "%Y%j%H%M%S").replace(tzinfo=timezone.utc) if m else dt(e["time_start"])
        cands.append({"source": "hls-l30-v2.0", "product_id": e["title"], "acquisition": f"LANDSAT:{sens.strftime('%Y-%m-%dT%H')}", "platform": "Landsat 8/9 (HLS L30)",   # same date and hour = one overpass
                      "utc": sens.isoformat(), "tile": m.group(1) if m else None, "resolution_m": 30, "tile_cloud_pct": None, "footprint_covers_region": None,
                      "access": "LP DAAC Earthdata cloud (token required)", "policy": oq.POLICY_HLS,
                      "item": {"concept_id": e["id"], "time_start": e["time_start"], "links": e.get("links", [])}})
    for it in queries["landsat_c2_l2_earthsearch"]["items"]:
        pr = it["properties"]
        cands.append({"source": "landsat-c2-l2", "product_id": it["id"], "acquisition": f"LANDSAT:{pr['datetime'][:13]}", "platform": pr.get("platform"), "utc": pr["datetime"],
                      "tile": f"{pr.get('landsat:wrs_path')}/{pr.get('landsat:wrs_row')}", "resolution_m": 30, "tile_cloud_pct": pr.get("eo:cloud_cover"),
                      "footprint_covers_region": bool(shape(it["geometry"]).buffer(1e-6).contains(region)),
                      "access": "Planetary Computer blob (anonymous SAS, no account); the Earth Search href is s3:// requester-pays", "policy": oq.POLICY_LANDSAT, "item": {"id": it["id"]}})
    by_pid = {c["product_id"]: c for c in cands}

    # ---- which products are measured: every Sentinel-2 29SPR product (as before) and every product inside a strict bracket of a non-development window
    def gaps(c, w):
        t = dt(c["utc"])
        return (w["t0"] - t).total_seconds() / 86400, (t - w["t1"]).total_seconds() / 86400
    measure = set()
    for c in cands:
        if c["source"] == "sentinel-2-l2a" and c["tile"] == "MGRS-29SPR":
            measure.add(c["product_id"])
    for w in wins:
        if w["development"]:
            continue
        for c in cands:
            b, a = gaps(c, w)
            if 0 <= b <= STRICT_D or 0 <= a <= STRICT_D:
                measure.add(c["product_id"])

    # ---- measurement per product (own QA band, own policy), chips stored
    chips_dir = OUT / "qa_chips"
    s2dir = ROOT / "data" / "S2"
    from nasa_in_mining.access import remote as _remote
    zones_json = zones
    results: dict[str, dict] = {}
    bitfields_landsat = None
    pc_routes = {}
    for pid in sorted(measure):
        c = by_pid[pid]
        chip = chips_dir / f"{pid}.tif"
        rec = {"product_id": pid, "source": c["source"], "policy": c["policy"], "status": oq.UNK_NOT_READ, "reason": "not attempted", "access_route": c["access"]}
        try:
            if chip.exists() and not args.remeasure:
                rec["origin"] = "stored chip"
            else:
                if c["source"] == "sentinel-2-l2a":
                    if c["tile"] == "MGRS-29SPR" and (s2dir / pid / "scl.tif").exists():
                        import rasterio as _rio
                        with _rio.open(s2dir / pid / "scl.tif") as src:
                            arr, tr, crs, win_ = src.read(1), src.transform, src.crs, [0, 0, src.width, src.height]
                        rec["origin"] = "local cache of the study window (data/S2), copied to the chip"
                    else:
                        href = c["item"]["assets"]["scl"]["href"]
                        with rasterio.Env(**s2acc.GDAL_ENV):
                            arr, tr, crs, win_, _ = read_window(lambda: rasterio.open(href), bbox, 0)
                        rec["origin"] = "read from the public COG (window)"
                elif c["source"] in ("hls-s30-v2.0", "hls-l30-v2.0"):
                    link = next((l["href"] for l in c["item"]["links"] if l["href"].endswith("Fmask.tif")), None)
                    if not link:
                        raise OSError("no Fmask link in the CMR record")
                    rf = _remote.RangeFile(link)
                    with rasterio.Env(GDAL_HTTP_USERAGENT=USER_AGENT):
                        arr, tr, crs, win_, _ = read_window(lambda: rasterio.open(rf._signed), bbox, 255)
                    rec["origin"] = "read from the LP DAAC Fmask COG (window)"
                else:
                    href, host_path, bf = pc_signed(pid)
                    bitfields_landsat = bitfields_landsat or bf
                    with rasterio.Env(GDAL_HTTP_USERAGENT=USER_AGENT):
                        arr, tr, crs, win_, _ = read_window(lambda: rasterio.open(href), bbox, 1)
                    rec["origin"] = "read from the Planetary Computer blob (window)"
                    pc_routes[pid] = host_path
                oq.write_chip(chip, arr, crs, tr, {"product_id": pid, "policy": c["policy"], "utc": c["utc"], "source": c["source"], "read_window": win_})
            fr = oq.fractions_from_chip(chip, c["policy"], zones_json)
            rec["bit_fractions"] = oq.bits_from_chip(chip, c["policy"], zones_json)
            status, reason = oq.classify(fr["study"], fr["control"])
            with rasterio.open(chip) as src:
                rec.update({"status": status, "reason": reason, "clear_study": fr["study"]["clear"], "clear_control": fr["control"]["clear"],
                            "valid_study": fr["study"]["valid"], "valid_control": fr["control"]["valid"],
                            "chip": f"qa_chips/{pid}.tif", "chip_sha256": hashlib.sha256(chip.read_bytes()).hexdigest(), "chip_bytes": chip.stat().st_size,
                            "chip_crs": str(src.crs), "chip_transform": list(src.transform)[:6], "chip_shape": [src.height, src.width], "chip_dtype": src.dtypes[0],
                            "resolution_m": abs(src.transform.a), "tags": src.tags()})
        except Exception as exc:                                  # recorded per product, never hidden: refusal vs read error vs (never) quality
            rec.update({"status": oq.access_status(exc), "reason": f"{type(exc).__name__}: {str(exc)[:160]}"})
        results[pid] = rec
        print(f"{pid[:44]:44s} {rec['status']:24s} {rec.get('clear_study') if rec.get('clear_study') is None else round(rec['clear_study'], 3)} {rec.get('clear_control') if rec.get('clear_control') is None else round(rec['clear_control'], 3)}", flush=True)

    # ---- rows per window and product (exact bracket offsets), statuses per product
    rows = []
    for w in wins:
        for c in cands:
            b, a = gaps(c, w)
            for role, gap in (("before", b), ("after", a)):
                if not (0.0 <= gap <= EXPLORATORY_D):
                    continue
                q = results.get(c["product_id"])
                status = q["status"] if q else oq.UNK_NOT_READ
                within = gap <= STRICT_D
                reason = ("within the strict bracket" if within else f"outside the strict 3.0 d bracket by {gap - STRICT_D:.2f} d")
                if q:
                    reason += f"; {c['policy']}: {q['reason']}"
                elif c["source"] != "sentinel-2-l2a" or c["tile"] != "MGRS-29SPR":
                    reason += "; quality not measured (outside the strict bracket of a reserve candidate window)"
                rows.append({"window_id": w["window_id"], "development": w["development"], "radar_t0": w["t0"].isoformat(), "radar_t1": w["t1"].isoformat(), "role": role,
                             "source": c["source"], "product_id": c["product_id"], "physical_acquisition": c["acquisition"], "scene_utc": c["utc"],
                             "offset_days": round(gap, 4), "within_strict": within, "resolution_m": c["resolution_m"], "tile": c["tile"], "tile_cloud_pct": c["tile_cloud_pct"],
                             "quality_policy": c["policy"], "quality_status": status, "quality_reason": (q or {}).get("reason", "not measured"),
                             "clear_study": (q or {}).get("clear_study"), "clear_control": (q or {}).get("clear_control"),
                             "valid_study": (q or {}).get("valid_study"), "valid_control": (q or {}).get("valid_control"),
                             "qa_chip": (q or {}).get("chip"), "qa_chip_sha256": (q or {}).get("chip_sha256"), "access": c["access"], "reason": reason,
                             "role_for_lot": "development" if w["development"] else "reserve_candidate"})

    # ---- acquisitions, pairs, bounds
    pairs_by_w, pair_table, infos = {}, [], {}
    for w in wins:
        rs = [r for r in rows if r["window_id"] == w["window_id"] and r["within_strict"]]
        acq = {}
        for r in rs:
            acq.setdefault((r["role"], r["physical_acquisition"]), []).append(r)
        info = {k: {"status": oq.acquisition_status([r["quality_status"] for r in v]), "products": sorted({r["product_id"] for r in v}),
                    "statuses": {r["product_id"]: r["quality_status"] for r in v}} for k, v in acq.items()}
        infos[w['window_id']] = info
        ps = []
        for (rb, ab), vb in info.items():
            if rb != "before":
                continue
            for (ra, aa), va in info.items():
                if ra != "after" or ab == aa or ab.startswith("S2") != aa.startswith("S2"):
                    continue
                ps.append({"acq": (ab, aa), "class": oq.pair_class(vb["status"], va["status"]), "before_status": vb["status"], "after_status": va["status"]})
        pairs_by_w[w["window_id"]] = ps
        for p_ in ps:
            pair_table.append({"window_id": w["window_id"], "development": w["development"], "before_acquisition": p_["acq"][0], "after_acquisition": p_["acq"][1],
                               "family": "sentinel2" if p_["acq"][0].startswith("S2") else "landsat", "before_status": p_["before_status"], "after_status": p_["after_status"], "class": p_["class"],
                               "before_products": info[("before", p_["acq"][0])]["products"], "after_products": info[("after", p_["acq"][1])]["products"],
                               "before_product_statuses": info[("before", p_["acq"][0])]["statuses"], "after_product_statuses": info[("after", p_["acq"][1])]["statuses"]})
    dev_acq = set()
    for w in wins:
        if w["development"]:
            for p_ in pairs_by_w[w["window_id"]]:
                dev_acq |= set(p_["acq"])
    reserve_pairs = {k: v for k, v in pairs_by_w.items() if not next(x for x in wins if x["window_id"] == k)["development"]}
    overall = oq.bounds(reserve_pairs, dev_acq)
    by_family = {fam: oq.bounds({k: [p_ for p_ in v if p_["acq"][0].startswith("S2") == (fam == "sentinel2")] for k, v in reserve_pairs.items()}, dev_acq)
                 for fam in ("sentinel2", "landsat")}
    # sensitivity: the one-sensor-family rule lifted (a Landsat scene before and a Sentinel-2 scene after), same statuses and thresholds
    cross = {}
    for wid, info in infos.items():
        if wid not in reserve_pairs:
            continue
        cross[wid] = [{"acq": (ab, aa), "class": oq.pair_class(vb["status"], va["status"])}
                      for (rb, ab), vb in info.items() if rb == "before" for (ra, aa), va in info.items() if ra == "after" and ab != aa]
    sensitivity_cross_family = oq.bounds(cross, dev_acq)
    n_conf = overall["confirmed"]["max_independent_groups"]
    result = {"bounds": overall, "bounds_by_family": by_family, "sensitivity_without_family_rule": sensitivity_cross_family, "required_groups": 3, "confirmed_deficit": max(0, 3 - n_conf),
              "possible_deficit": max(0, 3 - overall["possible_with_unknowns"]["max_independent_groups"]),
              "status_counts_measured_products": {k: sum(1 for r in results.values() if r["status"] == k) for k in oq.PRODUCT_STATUSES}}

    # ---- native visible-band resolution of Sentinel-2 (availability, not a claim of more detail)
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

    # ---- variant "locally clear units" (protocol 1.2.0): Sentinel-2 L2A pairs of non-development windows, radar-agnostic universe
    from scipy import ndimage
    variant = []
    ref = next(s2dir.glob("*/stack.tif"))
    with rasterio.open(ref) as src:
        tr, shp, epsg = src.transform, (src.height, src.width), src.crs.to_epsg()
    from pyproj import Transformer
    from shapely.ops import transform as stransform
    fwd = Transformer.from_crs(4326, epsg, always_xy=True).transform
    mask = {k: geometry_mask([mapping(stransform(fwd, geoms[k]))], out_shape=shp, transform=tr, invert=True) for k in ("study", "control")}
    kblock = 3
    nr, nc = shp[0] // kblock, shp[1] // kblock
    blk = {z: (np.add.reduceat(np.add.reduceat(mask[z].astype(int), np.arange(0, nr * kblock, kblock), axis=0), np.arange(0, nc * kblock, kblock), axis=1) == kblock ** 2) for z in ("study", "control")}
    for pr_ in pair_table:
        if pr_["development"] or pr_["family"] != "sentinel2":
            continue
        a_ = [p for p in pr_["before_products"] if by_pid[p]["source"] == "sentinel-2-l2a" and by_pid[p]["tile"] == "MGRS-29SPR"]
        b_ = [p for p in pr_["after_products"] if by_pid[p]["source"] == "sentinel-2-l2a" and by_pid[p]["tile"] == "MGRS-29SPR"]
        if not a_ or not b_ or not (s2dir / a_[0] / "scl.tif").exists() or not (s2dir / b_[0] / "scl.tif").exists():
            continue
        with rasterio.open(s2dir / a_[0] / "scl.tif") as a, rasterio.open(s2dir / b_[0] / "scl.tif") as b:
            joint = np.isin(a.read(1), (4, 5, 6)) & np.isin(b.read(1), (4, 5, 6))
        frac = ndimage.uniform_filter(joint.astype("float32"), size=21, mode="constant", cval=0.0)
        centres = frac[1:nr * kblock:kblock, 1:nc * kblock:kblock]
        row = {"window_id": pr_["window_id"], "before": a_[0], "after": b_[0], "pair_class": pr_["class"]}
        for z in ("study", "control"):
            tot = int(blk[z].sum())
            kept = int((blk[z] & (centres >= 0.95)).sum())
            row.update({f"{z}_blocks": tot, f"{z}_blocks_locally_clear": kept, f"{z}_share_kept": round(kept / tot, 4) if tot else None})
        variant.append(row)

    protocol_sha = hashlib.sha256(PROTOCOL.read_bytes()).hexdigest()
    inv = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "protocol": "protocol_v1.3.1.json (optical_inventory), extends 1.2.0, supersedes 1.3.0", "protocol_sha256": protocol_sha,
           "study_run": study["run_id"], "bbox_wgs84": list(bbox), "period": [start, end], "strict_days": STRICT_D, "exploratory_days": EXPLORATORY_D,
           "catalogues": "saved raw responses of the run recorded in queries (reused)" if not args.refresh_catalogues else "queried again in this run",
           "queries": provenance, "windows": [{k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in w.items()} for w in wins],
           "development_acquisitions": sorted(dev_acq), "result": result, "pairs": pair_table,
           "products_measured": results, "landsat_qa_pixel_bitfields_from_item_metadata": bitfields_landsat,
           "access_routes": {"landsat_c2_qa_pixel": "Planetary Computer STAC + anonymous SAS token (free, no account); token never stored", "blob_paths_read": sorted(set(pc_routes.values()))[:3] + (["..."] if len(pc_routes) > 3 else []),
                             "hls_fmask": "LP DAAC through the Earthdata token already configured (never printed)", "sentinel2_scl": "public COG on Earth Search (no signature)"},
           "sentinel2_native_visible_resolution": native, "variant_locally_clear_units": variant,
           "notes": ["Qualities are per product; none is copied to another product or distributor.",
                     "Sentinel-2 L2A and HLS S30 of one datatake, Landsat C2 and HLS L30 of one overpass, are one physical acquisition for independence.",
                     "Unknown is not rejected: the possible bound keeps pairs without rejected acquisitions; the confirmed bound keeps only accepted ones."]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "inventory.json").write_text(json.dumps(inv, indent=1, default=str), encoding="utf-8", newline="\n")
    with open(OUT / "inventory.csv", "w", newline="", encoding="utf-8") as f:
        w_ = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w_.writeheader()
        w_.writerows(rows)
    print(json.dumps({"bounds": {k: v["max_independent_groups"] for k, v in overall.items()}, "by_family": {f_: {k: v["max_independent_groups"] for k, v in b.items()} for f_, b in by_family.items()},
                      "status_counts": result["status_counts_measured_products"]}, indent=1))


if __name__ == "__main__":
    main()

"""Anonymous metadata-only feasibility search over Benguerir; no tokens or data processing.

Stores bounded CMR/STAC responses and summaries beside this script. A catalogue
intersection is not a guarantee of valid pixels. Does not alter published studies.
"""
from collections import Counter
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re

import requests

OUT = Path(__file__).resolve().parent
BBOX = [-7.9135, 32.1641, -7.7417, 32.3480]
CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"
PC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
EARTH = "https://earth-search.aws.element84.com/v1/search"
UA = {"User-Agent": "Benguerir-public-research-feasibility/1.0"}


def save(name, data):
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True).encode()
    path = OUT / "catalogue_responses" / f"{name}.json.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as fh, gzip.GzipFile(fileobj=fh, filename="", mode="wb", mtime=0) as z:
        z.write(raw)
    return {"path": path.relative_to(OUT).as_posix(), "sha256_uncompressed": hashlib.sha256(raw).hexdigest()}


def cmr(name, collection, start, end):
    params = {"short_name": collection, "bounding_box": ",".join(map(str, BBOX)),
              "temporal": f"{start},{end}", "page_size": 2000, "sort_key": "start_date"}
    entries, pages, hits = [], 0, None
    headers = dict(UA)
    while pages < 4:
        r = requests.get(CMR, params=params, headers=headers, timeout=(10, 35))
        r.raise_for_status()
        payload = r.json()
        batch = payload["feed"]["entry"]
        hits = int(r.headers.get("CMR-Hits", len(batch)))
        entries.extend(batch)
        pages += 1
        cursor = r.headers.get("CMR-Search-After")
        if not batch or len(entries) >= hits or not cursor:
            break
        headers["CMR-Search-After"] = cursor
    unique = {e["id"]: e for e in entries}
    days = sorted({e["time_start"][:10] for e in unique.values()})
    tracks = Counter()
    for e in unique.values():
        m = re.search(r"RTC-S1_(T\d+-\d+-IW\d)_", e.get("title", ""))
        if m:
            tracks[m.group(1)] += 1
    return {"name": name, "status": "ok", "endpoint": CMR, "request": params,
            "hits": hits, "unique_granules": len(unique), "pages": pages, "complete": len(unique) == hits,
            "unique_sensing_dates": len(days), "first": days[0] if days else None, "last": days[-1] if days else None,
            "bursts_granule_counts_not_independent_samples": dict(tracks),
            "examples": [e.get("title") for e in list(unique.values())[:2]], "response": save(name, list(unique.values()))}


def stac(name, endpoint, collection, period):
    # A small sample is sufficient to establish catalogue presence; no total inferred.
    params = {"collections": collection, "bbox": ",".join(map(str, BBOX)), "datetime": period, "limit": 3}
    r = requests.get(endpoint, params=params, headers=UA, timeout=(10, 35))
    r.raise_for_status()
    payload = r.json()
    items = payload.get("features", [])
    return {"name": name, "status": "ok", "endpoint": endpoint, "request": params,
            "returned_sample": len(items), "complete": False,
            "examples": [{"id": i["id"], "datetime": i["properties"].get("datetime"),
                          "orbit_state": i["properties"].get("sat:orbit_state"), "asset_names": sorted(i.get("assets", {}))} for i in items],
            "response": save(name, payload)}


def safe(job):
    fn, args = job
    try:
        return fn(*args)
    except Exception as exc:
        # No credentials are used; avoid printing request URLs in exception messages.
        return {"name": args[0], "status": "access_failed", "exception": type(exc).__name__}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--retry-failed", action="store_true")
    args = parser.parse_args()
    jobs = [(cmr, (f"opera_{year}", "OPERA_L2_RTC-S1_V1", f"{year}-01-01T00:00:00Z", f"{year}-12-31T23:59:59Z"))
            for year in (2018, 2020, 2022, 2024, 2025)]
    jobs += [(cmr, ("opera_2026", "OPERA_L2_RTC-S1_V1", "2026-01-01T00:00:00Z", "2026-11-18T00:00:00Z")),
             (cmr, ("nisar_validated_2026", "NISAR_L2_GCOV_V1", "2026-10-21T00:00:00Z", "2026-11-18T00:00:00Z")),
             (stac, ("pc_s1_rtc_2020", PC, "sentinel-1-rtc", "2020-01-01T00:00:00Z/2020-12-31T23:59:59Z")),
             (stac, ("s2_2018", EARTH, "sentinel-2-l2a", "2018-06-01T00:00:00Z/2018-08-31T23:59:59Z")),
             (stac, ("landsat_2015", PC, "landsat-c2-l2", "2015-06-01T00:00:00Z/2015-08-31T23:59:59Z"))]
    previous = None
    if args.retry_failed:
        previous = json.loads((OUT / "catalogue_checks.json").read_text(encoding="utf-8"))
        (OUT / "catalogue_checks_before_retry.json").write_text(json.dumps(previous, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        failed = {r["name"] for r in previous["queries"] if r["status"] != "ok"}
        jobs = [j for j in jobs if j[1][0] in failed]
    with ThreadPoolExecutor(max_workers=2 if args.retry_failed else 3) as pool:
        rows = list(pool.map(safe, jobs))
    if previous:
        fresh = {r["name"]: r for r in rows}
        rows = [fresh.get(r["name"], r) for r in previous["queries"]]
    out = {"checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "bbox_wgs84": BBOX,
           "purpose": "public-data student feasibility, metadata only, no inference about image quality or mining activity", "queries": rows}
    (OUT / "catalogue_checks.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for row in rows:
        print(json.dumps({k: v for k, v in row.items() if k not in ("request", "examples", "response", "bursts_granule_counts_not_independent_samples")}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

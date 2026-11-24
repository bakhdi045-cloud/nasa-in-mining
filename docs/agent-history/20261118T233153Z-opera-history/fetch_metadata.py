"""Fetch complete public OPERA CMR metadata snapshots, without opening any product asset."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import time

import requests

HERE = Path(__file__).resolve().parent
URL = "https://cmr.earthdata.nasa.gov/search/granules.umm_json"
COLLECTION = "C2777436413-ASF"
BBOX = (-7.9136, 32.1641, -7.7416, 32.3480)
YEARS = tuple(range(2020, 2026))
UNSAFE_URL = re.compile(rb"X-Amz-Signature=|[?&]sig=|Bearer [a-zA-Z0-9._-]{16,}", re.I)


def request_page(session, params, headers):
    for attempt in range(3):
        try:
            response = session.get(URL, params=params, headers=headers, timeout=(10, 30))
            response.raise_for_status()
            return response
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as exc:
            retryable = not isinstance(exc, requests.HTTPError) or exc.response.status_code in {429, 500, 502, 503, 504}
            if attempt == 2 or not retryable:
                raise
            print(f"Retry {params['temporal'][:4]} attempt {attempt + 2}: {type(exc).__name__}", flush=True)
            time.sleep(attempt + 1)


def fetch(year):
    params = {"collection_concept_id": COLLECTION, "bounding_box": ",".join(map(str, BBOX)),
              "temporal": f"{year}-01-01T00:00:00Z,{year}-12-31T23:59:59.999Z",
              "page_size": 400, "sort_key": "start_date"}
    headers = {"User-Agent": "nasa-in-mining-public-historical-inventory/1.0"}
    entries = {}
    hits = None
    with requests.Session() as session:
        # Use the public catalogue without netrc authentication or local Earthdata state.
        session.trust_env = False
        for pages in range(1, 11):
            response = request_page(session, params, headers)
            reported = int(response.headers["CMR-Hits"])
            if hits is not None and hits != reported:
                raise ValueError("CMR-Hits changed during pagination")
            if response.headers.get("CMR-Timed-Out", "").lower() == "true":
                raise ValueError("CMR reported a truncated request")
            hits = reported
            rows = response.json()["items"]
            for row in rows:
                meta = row["meta"]
                if meta["collection-concept-id"] != COLLECTION:
                    raise ValueError("Unexpected CMR collection")
                entries[meta["concept-id"]] = row
            if len(entries) >= hits:
                break
            cursor = response.headers.get("CMR-Search-After")
            if not rows or not cursor:
                raise ValueError("Incomplete CMR pagination")
            headers["CMR-Search-After"] = cursor
    if len(entries) != hits:
        raise ValueError("CMR unique concept count differs from hit count")
    snapshot = {"query": params, "endpoint": URL, "checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "cmr_hits": hits, "unique_concepts": len(entries), "pages": pages,
                "items": [entries[key] for key in sorted(entries)]}
    payload = json.dumps(snapshot, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if UNSAFE_URL.search(payload):
        raise ValueError("Refusing to store signed metadata URLs")
    folder = HERE / "catalogue"
    folder.mkdir(exist_ok=True)
    path = folder / f"{year}.json.gz"
    temporary = path.with_suffix(".tmp")
    temporary.write_bytes(gzip.compress(payload, mtime=0))
    temporary.replace(path)
    return {"year": year, "status": "ok", "hits": hits, "pages": pages,
            "snapshot": path.relative_to(HERE).as_posix(), "sha256": hashlib.sha256(payload).hexdigest()}


def safe_fetch(year):
    try:
        return fetch(year)
    except Exception as exc:
        return {"year": year, "status": "error", "error": type(exc).__name__, "http_status":
                exc.response.status_code if isinstance(exc, requests.HTTPError) else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("years", type=int, choices=YEARS, nargs="+")
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(safe_fetch, dict.fromkeys(args.years)))
    for record in results:
        print(json.dumps(record), flush=True)
    return any(r["status"] != "ok" for r in results)


if __name__ == "__main__":
    raise SystemExit(main())

"""Download and verify the 46 Benguerir T154 summer acquisitions selected from NASA CMR."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import urlsplit

import rasterio
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nasa_in_mining.access.remote import session  # noqa: E402

INVENTORY = ROOT / "docs/agent-history/20261118T233153Z-opera-history"
OUTPUT = ROOT / ".cache/opera-history-t154"
HOSTS = {"cumulus.asf.earthdatacloud.nasa.gov", "datapool.asf.alaska.edu"}
LAYERS = ("VV", "VH", "mask")
NAME = re.compile(r"OPERA_L2_RTC-S1_T154-\d+-IW3_\d{8}T\d{6}Z_\d{8}T\d{6}Z_S1A_30_v1\.0")


class SizeOrDigestMismatch(ValueError):
    """The returned file does not match the catalogue."""


def source_plan():
    table = INVENTORY / "tables/priority_summers.csv"
    with table.open(encoding="utf-8-sig", newline="") as stream:
        dates = list(csv.DictReader(stream))
    refs = {}
    for row in dates:
        for ref in row["cmr_ids"].split("|"):
            if not re.fullmatch(r"G\d+-ASF", ref) or ref in refs:
                raise ValueError("Duplicate or invalid CMR reference")
            refs[ref] = row["date_utc"]
    summary = json.loads((INVENTORY / "tables/summary.json").read_text(encoding="utf-8"))
    snapshots, jobs = {}, []
    for item in summary["inputs"]:
        path = INVENTORY / item["path"]
        raw = gzip.decompress(path.read_bytes())
        sha = hashlib.sha256(raw).hexdigest()
        if sha != item["sha256_uncompressed"]:
            raise ValueError(f"Metadata hash differs: {path.name}")
        snapshots[item["path"]] = sha
        for record in json.loads(raw)["items"]:
            ref = record["meta"]["concept-id"]
            if ref not in refs:
                continue
            day = refs[ref]
            umm = record["umm"]
            granule = umm["GranuleUR"]
            if not NAME.fullmatch(granule) or umm["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"][:10] != day:
                raise ValueError("Catalogue record does not match the selected granule")
            assets = {a["Name"]: a for a in umm["DataGranule"]["ArchiveAndDistributionInformation"]}
            for layer in LAYERS:
                filename = f"{granule}_{layer}.tif"
                md5 = assets[filename]["Checksum"]
                length = assets[filename]["SizeInBytes"]
                if md5["Algorithm"] != "MD5" or not re.fullmatch(r"[a-fA-F0-9]{32}", md5["Value"]) or not 0 < length < 12 * 1024**2:
                    raise ValueError(f"Unsupported size or checksum: {filename}")
                urls = []
                for item in umm["RelatedUrls"]:
                    url = urlsplit(item["URL"])
                    if (item["Type"] == "GET DATA" and url.scheme == "https" and url.netloc in HOSTS
                            and not url.query and not url.fragment and url.path.endswith("/" + filename)):
                        urls.append(item["URL"])
                    if (item["Type"] == "GET DATA VIA DIRECT ACCESS" and url.scheme == "s3"
                            and url.netloc == "asf-cumulus-prod-opera-products"
                            and url.path == f"/OPERA_L2_RTC-S1/{granule}/{filename}" and not url.query and not url.fragment):
                        urls.append("https://cumulus.asf.earthdatacloud.nasa.gov/OPERA" + url.path)
                if not urls:
                    raise ValueError(f"No official link for {filename}")
                jobs.append({"date": day, "granule_id": granule, "cmr_id": ref, "layer": layer,
                             "path": f"{day[:4]}/{day}/{filename}", "size_bytes": length,
                             "expected_md5": md5["Value"].lower(),
                             "urls": sorted(set(urls), key=lambda link: (urlsplit(link).hostname != "cumulus.asf.earthdatacloud.nasa.gov", link))})
    if len(dates) != 46 or len(refs) != 92 or len(jobs) != 276 or len({j["path"] for j in jobs}) != len(jobs):
        raise ValueError("Download plan differs from the selected 46 dates, 92 granules and 276 files")
    if sum(j["size_bytes"] for j in jobs) != sum(int(d["advertised_bytes_vv_vh_mask"]) for d in dates):
        raise ValueError("Total size differs from the selection")
    return sorted(jobs, key=lambda j: j["path"]), {
        "selection": table.relative_to(ROOT).as_posix(), "selection_sha256": hashlib.sha256(table.read_bytes()).hexdigest(),
        "catalogue_sha256_uncompressed": snapshots,
    }


def verify(path, job):
    if path.stat().st_size != job["size_bytes"]:
        raise SizeOrDigestMismatch("Size differs")
    md5, sha256 = hashlib.md5(usedforsecurity=False), hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(256 * 1024), b""):
            md5.update(chunk)
            sha256.update(chunk)
    if md5.hexdigest() != job["expected_md5"]:
        raise SizeOrDigestMismatch("MD5 differs")
    with rasterio.open(path) as ds:
        dtype = "uint8" if job["layer"] == "mask" else "float32"
        if ds.driver != "GTiff" or ds.count != 1 or ds.crs.to_epsg() != 32629 or ds.res != (30, 30) or ds.dtypes != (dtype,):
            raise ValueError("Missing expected single-band RTC grid or dtype")
        return {"sha256": sha256.hexdigest(), "width": ds.width, "height": ds.height, "epsg": ds.crs.to_epsg(),
                "transform": list(ds.transform)[:6], "dtype": dtype}


def download(job, offline):
    path = OUTPUT / job["path"]
    if path.is_file():
        try:
            return {**job, **verify(path, job), "status": "cached_verified"}
        except (SizeOrDigestMismatch, ValueError, rasterio.errors.RasterioIOError):
            if offline:
                return {**job, "status": "invalid_cache"}
    if offline:
        return {**job, "status": "missing"}
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".tif.part")
    failures = []
    with session(auth=True) as client:
        for attempt in range(3):
            for url in job["urls"]:
                try:
                    with client.get(url, headers={"Accept-Encoding": "identity"}, timeout=(12, 45), stream=True) as response:
                        response.raise_for_status()
                        if response.status_code != 200:
                            raise SizeOrDigestMismatch("Response is not a complete file")
                        transferred = 0
                        with partial.open("wb") as output:
                            for chunk in response.iter_content(256 * 1024):
                                transferred += len(chunk)
                                if transferred > job["size_bytes"]:
                                    raise SizeOrDigestMismatch("Size exceeds catalogue")
                                output.write(chunk)
                    # Use the byte content even when the server redirects to a signed URL.
                    validated = verify(partial, job)
                    partial.replace(path)
                    return {**job, **validated, "status": "downloaded_verified", "source": url}
                except (requests.RequestException, OSError, ValueError, rasterio.errors.RasterioIOError) as exc:
                    response_error = (f":{exc.response.status_code}" if isinstance(exc, requests.HTTPError) else "")
                    failures.append(f"{urlsplit(url).hostname}:{type(exc).__name__}{response_error}")
                finally:
                    if partial.exists():
                        partial.unlink()
    return {**job, "status": "download_failed", "failures": failures}


def verify_grids(results):
    grids = {}
    for item in results:
        if item["status"].endswith("_verified"):
            grids.setdefault(item["granule_id"], set()).add(
                (item["width"], item["height"], item["epsg"], tuple(item["transform"])))
    if any(len(grid) != 1 for grid in grids.values()):
        raise ValueError("Grid mismatch between the mask and radar layers of a granule")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sample", action="store_true", help="First date of 2020 and 2023 to exercise both ASF endpoints")
    mode.add_argument("--verify-only", action="store_true", help="Verify all local files without contacting ASF")
    parser.add_argument("--workers", type=int, choices=range(1, 11), default=8)
    args = parser.parse_args()
    jobs, inputs = source_plan()
    if args.sample:
        days = {next(j["date"] for j in jobs if j["date"].startswith(year)) for year in ("2020", "2023")}
        jobs = [j for j in jobs if j["date"] in days]
    OUTPUT.mkdir(parents=True, exist_ok=True)
    missing_bytes = sum(j["size_bytes"] for j in jobs if not (OUTPUT / j["path"]).exists())
    if not args.verify_only and shutil.disk_usage(OUTPUT).free < missing_bytes + 64 * 1024**2:
        raise OSError("Insufficient space for the selected downloads")
    print(f"Starting {len(jobs)} files from {len({j['date'] for j in jobs})} dates", flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(download, job, args.verify_only) for job in jobs]
        for task in as_completed(futures):
            outcome = task.result()
            results.append(outcome)
            if not outcome["status"].endswith("_verified"):
                print(json.dumps({k: outcome[k] for k in ("path", "status", "failures") if k in outcome}), flush=True)
            if len(results) % 12 == 0 or len(results) == len(jobs):
                print(f"Progress {len(results)}/{len(jobs)}: {dict(Counter(r['status'] for r in results))}", flush=True)
    verify_grids(results)
    valid = [r for r in results if r["status"].endswith("_verified")]
    summary = {"status": "complete" if len(valid) == len(jobs) else "incomplete",
               "checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "cache": OUTPUT.relative_to(ROOT).as_posix(), "inputs": inputs, "planned_files": len(jobs),
               "verified_files": len(valid), "verified_bytes": sum(r["size_bytes"] for r in valid),
               "complete_dates": sum(n == 6 for n in Counter(r["date"] for r in valid).values()),
               "files": sorted(results, key=lambda r: r["path"])}
    name = "sample.json" if args.sample else "verification.json" if args.verify_only else "download.json"
    (OUTPUT / name).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("files", "inputs")}), flush=True)
    return 0 if summary["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())

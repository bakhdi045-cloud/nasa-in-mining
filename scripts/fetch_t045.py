"""Priority 4: select the admissible Sentinel-1A T045 summers (protocol rules, decided before reading any T045 pixel) and download
only their first three and last three acquisitions (VV, VH, mask), verified by size, MD5 and grid.

Outputs: cases/benguerir-opera-robustness/t045/selection.csv (every T045 summer with its reason), .cache/opera-t045/ (files) and
.cache/opera-t045/download.json, copied to cases/benguerir-opera-robustness/t045/download_manifest.json.
Run: python scripts/fetch_t045.py [--plan-only]
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import date
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import fetch_opera_history as F  # noqa: E402  (download and verification functions reused)

INV = ROOT / "docs/agent-history/20261118T233153Z-opera-history"
CASE = ROOT / "cases/benguerir-opera-robustness/t045"
F.OUTPUT = ROOT / ".cache/opera-t045"
NAME = re.compile(r"OPERA_L2_RTC-S1_T045-\d+-IW2_\d{8}T\d{6}Z_\d{8}T\d{6}Z_S1A_30_v1\.0")
BURSTS = "T045-094696-IW2|T045-094697-IW2"


def median_date(ds):
    return sorted(ds)[1]


def select():
    acq = list(csv.DictReader(open(INV / "tables/acquisitions.csv", encoding="utf-8-sig")))
    t154 = json.loads((ROOT / "docs/agent-history/20261119T011856Z-opera-download/download_manifest.json").read_text(encoding="utf-8"))
    t154_dates = sorted({f["date"] for f in t154["files"]})
    rows, chosen = [], []
    for year in range(2020, 2026):
        cand = sorted((r for r in acq if r["relative_orbit"] == "T045" and r["season"] == "JJA" and r["season_year"] == str(year)), key=lambda r: r["date_utc"])
        s1a = [r for r in cand if r["platform"] == "Sentinel-1A"]
        others = sorted({r["platform"] for r in cand} - {"Sentinel-1A"})
        reasons = []
        if any(r["product_version"] != "1.0" or r["sas_version"] != "1.0.2" for r in s1a):
            reasons.append("product or SAS version differs from 1.0 / 1.0.2")
        if any(r["burst_ids"] != BURSTS or float(r["coverage_study_pct"]) < 100 or float(r["coverage_control_pct"]) < 100 or r["assets_vv_vh_mask_listed"] != "True" for r in s1a):
            reasons.append("a burst missing or catalogue coverage of the zones below 100 %")
        days = [date.fromisoformat(r["date_utc"]) for r in s1a]
        if {d.month for d in days} != {6, 7, 8}:
            reasons.append("June, July and August not all present")
        gaps = [(b - a).days for a, b in zip(days, days[1:])]
        if any(g != 12 for g in gaps):
            reasons.append(f"consecutive acquisitions not all 12 days apart (gaps {gaps})")
        if len(s1a) < 6:
            reasons.append("fewer than six acquisitions")
        early, late = [r["date_utc"] for r in s1a[:3]], [r["date_utc"] for r in s1a[-3:]]
        t_e, t_l = [d for d in t154_dates if d[:4] == str(year)][:3], [d for d in t154_dates if d[:4] == str(year)][-3:]
        de = abs((date.fromisoformat(median_date(early)) - date.fromisoformat(median_date(t_e))).days) if early else None
        dl = abs((date.fromisoformat(median_date(late)) - date.fromisoformat(median_date(t_l))).days) if late else None
        if de is None or de > 12 or dl > 12:
            reasons.append(f"early/late medians more than 12 days from T154 ({de} / {dl} days)")
        ok = not reasons
        rows.append({"summer": year, "s1a_acquisitions": len(s1a), "other_platforms_excluded": "|".join(others), "s1a_dates": "|".join(r["date_utc"] for r in s1a),
                     "early_dates": "|".join(early), "late_dates": "|".join(late), "t154_early": "|".join(t_e), "t154_late": "|".join(t_l),
                     "early_median_offset_days": de, "late_median_offset_days": dl, "admissible": ok, "reasons": "; ".join(reasons) or "all rules met"})
        if ok:
            chosen += [r for r in s1a if r["date_utc"] in early + late]
    return rows, chosen


def plan(chosen):
    refs = {}
    for r in chosen:
        for ref in r["cmr_ids"].split("|"):
            refs[ref] = r["date_utc"]
    summary = json.loads((INV / "tables/summary.json").read_text(encoding="utf-8"))
    jobs = []
    for item in summary["inputs"]:
        raw = gzip.decompress((INV / item["path"]).read_bytes())
        if hashlib.sha256(raw).hexdigest() != item["sha256_uncompressed"]:
            raise ValueError(f"metadata hash differs: {item['path']}")
        for rec in json.loads(raw)["items"]:
            ref = rec["meta"]["concept-id"]
            if ref not in refs:
                continue
            umm, day = rec["umm"], refs[ref]
            granule = umm["GranuleUR"]
            if not NAME.fullmatch(granule) or umm["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"][:10] != day:
                raise ValueError("catalogue record does not match")
            assets = {a["Name"]: a for a in umm["DataGranule"]["ArchiveAndDistributionInformation"]}
            for layer in F.LAYERS:
                fn = f"{granule}_{layer}.tif"
                md5, length = assets[fn]["Checksum"], assets[fn]["SizeInBytes"]
                urls = []
                for u in umm["RelatedUrls"]:
                    s = F.urlsplit(u["URL"])
                    if u["Type"] == "GET DATA" and s.scheme == "https" and s.netloc in F.HOSTS and s.path.endswith("/" + fn) and not s.query:
                        urls.append(u["URL"])
                    if u["Type"] == "GET DATA VIA DIRECT ACCESS" and s.scheme == "s3" and s.netloc == "asf-cumulus-prod-opera-products" and s.path == f"/OPERA_L2_RTC-S1/{granule}/{fn}":
                        urls.append("https://cumulus.asf.earthdatacloud.nasa.gov/OPERA" + s.path)
                jobs.append({"date": day, "granule_id": granule, "cmr_id": ref, "layer": layer, "path": f"{day[:4]}/{day}/{fn}", "size_bytes": length,
                             "expected_md5": md5["Value"].lower(), "urls": sorted(set(urls), key=lambda l: (F.urlsplit(l).hostname != "cumulus.asf.earthdatacloud.nasa.gov", l))})
    if len(jobs) != len(refs) * 3:
        raise ValueError(f"plan incomplete: {len(jobs)} files for {len(refs)} granules")
    return sorted(jobs, key=lambda j: j["path"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan-only", action="store_true")
    args = ap.parse_args()
    CASE.mkdir(parents=True, exist_ok=True)
    rows, chosen = select()
    with open(CASE / "selection.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    jobs = plan(chosen)
    total = sum(j["size_bytes"] for j in jobs)
    print(json.dumps({"admissible": [r["summer"] for r in rows if r["admissible"]], "excluded": {r["summer"]: r["reasons"] for r in rows if not r["admissible"]},
                      "dates": len({j["date"] for j in jobs}), "files": len(jobs), "bytes": total}), flush=True)
    if args.plan_only:
        return 0
    F.OUTPUT.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(F.OUTPUT).free < total + 256 * 1024 ** 2:
        raise OSError("insufficient disk space")
    results = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for t in as_completed([pool.submit(F.download, j, False) for j in jobs]):
            results.append(t.result())
            if len(results) % 12 == 0 or len(results) == len(jobs):
                print(f"Progress {len(results)}/{len(jobs)}: {dict(Counter(r['status'] for r in results))}", flush=True)
    F.verify_grids(results)
    ok = [r for r in results if r["status"].endswith("_verified")]
    out = {"status": "complete" if len(ok) == len(jobs) else "incomplete", "planned_files": len(jobs), "verified_files": len(ok), "verified_bytes": sum(r["size_bytes"] for r in ok),
           "selection_sha256": hashlib.sha256((CASE / "selection.csv").read_bytes()).hexdigest(), "files": sorted(results, key=lambda r: r["path"])}
    (F.OUTPUT / "download.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    shutil.copyfile(F.OUTPUT / "download.json", CASE / "download_manifest.json")
    print(json.dumps({k: v for k, v in out.items() if k != "files"}), flush=True)
    return 0 if out["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())

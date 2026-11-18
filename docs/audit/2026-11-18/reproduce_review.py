"""Read-only follow-up review; outputs only its requested evidence JSON.

Synthetic probes stay in memory; no annotations or published study files are changed.
"""
from collections import Counter
from datetime import datetime, timezone
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

import numpy as np
import rasterio

from nasa_in_mining.surface import backscatter, packet, references

ROOT = Path(__file__).resolve().parents[3]
CASE = ROOT / "cases/benguerir-surface-study"
OUT = CASE / "output"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_hashes(entries, base):
    return {"count": len(entries), "bad": [x["path"] for x in entries
            if not (base / x["path"]).is_file() or sha(base / x["path"]) != x["sha256"]]}


def diff_paths(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [p for k in sorted(a.keys() | b.keys()) if k != "manifest"
                for p in diff_paths(a.get(k), b.get(k), path + "/" + k)]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [p for i, (x, y) in enumerate(zip(a, b)) for p in diff_paths(x, y, path + "/" + str(i))]
    return [path] if a != b else []


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    study = read(OUT / "study.json")
    manifest = study["manifest"]
    rerun_dir = CASE / "runs" / args.run
    rerun = read(rerun_dir / "study.json")
    old = read(ROOT / "docs/agent-history/20261116T145009Z-validation-foundations/baseline/study_20261116T131850Z.json")
    old_hashes = {x["path"]: x["sha256"] for x in old["manifest"]["outputs"]}
    frame = read(OUT / "annotation/analyst/sampling_frame.json")
    windows = {w["window_id"]: w for w in study["windows"]}
    inputs, outputs = check_hashes(manifest["inputs"], ROOT), check_hashes(manifest["outputs"], OUT)
    different = [o["path"] for o in manifest["outputs"] if sha(OUT / o["path"]) != sha(rerun_dir / o["path"])]
    geometry = {w["window_id"]: (w["before_id"], w["after_id"]) for w in study["windows"]}
    bad_baselines, ratios, significant = [], [], 0
    for w in study["windows"]:
        hh = next(p for p in w["pols"] if p["pol"] == "HH")
        b = hh["baseline"]
        if b["status"] == "ok":
            ids = list(geometry[w["window_id"]]) + [a for p in b["pair_ids"] for a in geometry[p]]
            if len(set(ids)) != len(ids):
                bad_baselines.append(w["window_id"])
            ratio = hh["flags"]["ratio"]
            ratios.append(ratio["value"])
            significant += bool(ratio["uncertainty"] and ratio["uncertainty"]["low"] > 1)

    cache, sampled_flag_counts, mixed, partial, touching_calibration, unique = {}, [], [], [], [], set()
    duplicated = []
    for u in frame["units"]:
        key = (u["lot"], u["block_row"], u["block_col"])
        if key in unique:
            duplicated.append(u["public_id"])
        unique.add(key)
        r0, c0 = u["block_row"] * 3, u["block_col"] * 3
        if u["stratum"].endswith("_control"):
            # One analysis-cell margin plus each of the nine cells; 1 km checkerboard blocks = 50 cells.
            if any((r // 50 + c // 50) % 2 == 0 for r in range(r0-1, r0+4) for c in range(c0-1, c0+4)):
                touching_calibration.append(u["public_id"])
        if not u["stratum"].startswith("flagged"):
            continue
        wid = u["window_id"]
        if wid not in cache:
            with rasterio.open(OUT / "rasters" / f"flags_HH_{wid}.tif") as src:
                flags = src.read(1)
                valid = flags != src.nodata
            cache[wid] = (flags, valid)
        flags, valid = cache[wid]
        optical = next(c for c in windows[wid]["optical"] if c["mode"] == u["mode"])
        clear = np.ones((3, 3), bool)
        for side in ("before_item", "after_item"):
            with rasterio.open(ROOT / "data/S2" / optical[side] / "scl.tif") as src:
                scl = src.read(1, window=((r0, r0+3), (c0, c0+3)))
            clear &= np.isin(scl, [4, 5, 6])
        v = valid[r0:r0+3, c0:c0+3] & clear
        f = (flags[r0:r0+3, c0:c0+3] != 0) & v
        nv, nf = int(v.sum()), int(f.sum())
        sampled_flag_counts.append(nf)
        if nf < nv:
            mixed.append(u["public_id"])
        if nv < 9:
            partial.append(u["public_id"])

    # Prove the definition mismatch, and that dates/window are not part of the opaque identity.
    fl = np.zeros((3, 3), bool)
    va = fl.copy()
    va.flat[:5] = True
    fl.flat[:3] = True
    fr, _ = references.frame(fl, va, np.ones_like(fl), np.zeros_like(fl))
    unit = frame["units"][0]
    changed = dict(unit, window_id="SYNTHETIC_DIFFERENT_WINDOW", optical_before="2099-01-01", optical_after="2099-02-01")
    old_id = references.opaque_ids([unit], frame["seed"])[0]["public_id"]
    changed_id = references.opaque_ids([changed], frame["seed"])[0]["public_id"]
    p = np.array([[1., 1.], [1., 100.]], dtype="float32")
    q0 = np.zeros((2, 2), dtype="uint16")
    q1 = q0.copy()
    q0[1, 1] = q1[0, 0] = backscatter.REASONS["not_fully_focused"]
    _, _, quality, n = backscatter.aggregate_pair(p, q0, p, q1)

    with zipfile.ZipFile(OUT / "annotation/annotator_package.zip") as z:
        names = z.namelist()
        archive_mismatch = [name for name in names if hashlib.sha256(z.read(name)).hexdigest() != sha(OUT / "annotation" / name)]
    output_hashes = {o["path"]: o["sha256"] for o in manifest["outputs"]}
    raster_comparison = {}
    for prefix in ("rasters/delta_db_", "rasters/quality_"):
        paths = [p for p in output_hashes if p.startswith(prefix)]
        raster_comparison[prefix] = {"count": len(paths), "equal_to_old": sum(old_hashes.get(p) == output_hashes[p] for p in paths)}
    data = {
        "review_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "reviewed_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "published_run": study["run_id"], "published_code": manifest["code_commit"], "inputs": inputs, "outputs": outputs,
        "reproduction": {"run": args.run, "published": False, "identical_outputs": len(manifest["outputs"]) - len(different),
            "different_outputs": different, "study_different_fields_except_manifest": diff_paths(study, rerun),
            "report_equal_except_run_id": (OUT / "report/report.html").read_text(encoding="utf-8").replace(study["run_id"], "<RUN>") ==
                (rerun_dir / "report/report.html").read_text(encoding="utf-8").replace(args.run, "<RUN>")},
        "baseline": {"bad_acquisition_overlaps": bad_baselines, "flag_windows": len(ratios), "ratio_min": min(ratios),
            "ratio_median": float(np.median(ratios)), "ratio_max": max(ratios), "ci_low_above_one": significant},
        "rasters_vs_v1": raster_comparison,
        "annotation": {"units": len(frame["units"]), "by_lot": dict(Counter(u["lot"] for u in frame["units"])),
            "leaks": packet.leak_report(OUT / "annotation/annotator"), "archive_members": len(names), "archive_mismatch": archive_mismatch,
            "archive_non_annotator_paths": [n for n in names if not n.startswith("annotator/")],
            "duplicate_sites_per_lot": duplicated, "control_touching_calibration_including_margin": touching_calibration,
            "flagged_units": len(sampled_flag_counts), "flagged_cell_counts": dict(Counter(sampled_flag_counts)),
            "mixed_flagged_unflagged_units": mixed, "partly_observed_flagged_units": partial},
        "synthetic_probes": {"five_valid_three_flagged_accepted": fr["flagged_study"].tolist(),
            "same_public_id_after_changing_window_and_dates": old_id == changed_id,
            "native_common_samples": int(n.item()), "native_common_quality_nonzero": bool(quality.item())},
        "interpretation": "Hash/reproduction checks concern local declared data, not independent field validation. No annotations exist. Definition and packet-binding probes expose remaining issues before collection."
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"inputs": inputs, "outputs": outputs, "reproduction": data["reproduction"], "baseline": data["baseline"],
        "annotation_units": len(frame["units"]), "mixed_flagged": len(mixed), "partly_observed_flagged": len(partial),
        "touching_calibration": len(touching_calibration), "synthetic": data["synthetic_probes"]}, indent=2))


if __name__ == "__main__":
    main()

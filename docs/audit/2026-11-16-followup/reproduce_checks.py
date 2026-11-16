"""Read-only checks of the surface-study handoff; writes only the requested review JSON.

Run from the repository with its Python environment. This is an audit reproducer,
not a scientific validation and not an alternative processing pipeline.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
from itertools import combinations
import json
from pathlib import Path
import subprocess

import numpy as np
import rasterio

from nasa_in_mining.surface import backscatter as bs, references as refs

ROOT = Path(__file__).resolve().parents[3]
CASE = ROOT / "cases/benguerir-surface-study"
OUT = CASE / "output"


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def integrity(entries, root):
    failures = []
    for e in entries:
        p = root / e["path"]
        if not p.is_file() or sha(p) != e["sha256"]:
            failures.append(e["path"])
    return {"declared_files": len(entries), "failures": failures,
            "scope": "Declared files only; not a proof of manifest completeness or external scientific validity."}


def differences(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in sorted(a.keys() | b.keys()) if k != "manifest"
                for d in differences(a.get(k), b.get(k), path + "/" + k)]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in differences(x, y, path + "/" + str(i))]
    return [path] if a != b else []


def max_disjoint(ids, by_id):
    for n in range(len(ids), -1, -1):
        for subset in combinations(ids, n):
            acquisitions = [by_id[i][k] for i in subset for k in ("before_id", "after_id")]
            if len(set(acquisitions)) == 2 * n:
                return {"count": n, "example": list(subset)}


def synthetic_checks():
    # Same physical surface at both dates; only the unavailable native sample changes.
    p = np.array([[1., 1.], [1., 100.]], dtype="float32")
    b = np.zeros((2, 2), dtype="uint16")
    a = b.copy()
    b[1, 1] = bs.REASONS["not_fully_focused"]
    a[0, 0] = bs.REASONS["not_fully_focused"]
    pb, qb, _ = bs.aggregate_power(p, b)
    pa, qa, _ = bs.aggregate_power(p, a)
    delta = bs.delta_db(pb, pa, (qb == 0) & (qa == 0))

    # Synthetic annotations ONLY in memory: a third group has no evaluable radar unit.
    units, ann = [], []
    for stratum in ("flagged_study", "unflagged_study"):
        for i in range(30):
            uid = f"synthetic_{stratum}_{i}"
            units.append(dict(unit_id=uid, stratum=stratum, group=f"group{i % 2}",
                              window_id=f"w{i % 2}", inclusion_probability=1., stratum_frame_size=15))
            ann.append(dict(unit_id=uid, label="change_visible" if i % 2 else "no_change_visible",
                            source="human", blind_to_radar=True))
    units.append(dict(unit_id="synthetic_not_observable", stratum="not_observable", group="group2",
                      window_id="w2", inclusion_probability=1., stratum_frame_size=1))
    ann.append(dict(unit_id="synthetic_not_observable", label="no_change_visible", source="human", blind_to_radar=True))
    result = refs.evaluate(units, ann, reps=100, seed=7)
    reference = refs.to_reference_evidence(result, {"reviewer_independent": "false"}, units, "synthetic_audit_only")
    return {
        "unequal_native_support": {"surface_unchanged": True, "before_mean": float(pb.item()),
            "after_mean": float(pa.item()), "reported_delta_db": float(delta.item()),
            "reported_quality_before": int(qb.item()), "reported_quality_after": int(qa.item()),
            "common_native_samples": 2, "required_native_samples": 3,
            "expected_with_common_support": "insufficient_subpixel_coverage"},
        "unevaluable_group_counted": {"synthetic_only": True, "evaluable_groups": 2,
            "reported_groups": result["n_groups"], "reported_status": result["status"]},
        "string_false_reviewer_independent": {"input": "false", "reported_boolean": reference.reviewer_independent
            if reference else None},
    }


def native_support(study):
    """Count affected HH cells in the published common quality mask, and actual dB impact.

    This diagnostic recomputes only a pair's mean on common native samples; it does not
    recompute baselines, flags, noise masks or scientific conclusions.
    """
    acquisitions = {a["acquisition_id"]: a for a in study["acquisitions"]}

    def load(aid):
        folder = ROOT / "data/GCOV" / acquisitions[aid]["granule_id"]
        prov = read(folder / "provenance.json")
        def raster(name):
            with rasterio.open(folder / name) as src:
                return src.read(1)
        power = raster("HHHH.tif")
        description = prov["layers"]["inputDataExceptionMask.tif"].get("description", "")
        reasons = bs.sample_reasons(power, raster("mask.tif"), raster("inputDataExceptionMask.tif"),
                                    256 if "validity mask bits" in description else None)
        return power, (reasons & bs.SAMPLE_BITS) == 0

    rows = []
    for w in study["windows"]:
        if w["status"] != "computed":
            continue
        p0, ok0 = load(w["before_id"])
        p1, ok1 = load(w["after_id"])
        common = ok0 & ok1
        n = bs.block_reduce(common.astype("int32"), 2)
        different = bs.block_reduce((ok0 != ok1).astype("int32"), 2) > 0
        with rasterio.open(OUT / "rasters" / f"quality_HH_{w['window_id']}.tif") as src:
            published_ok = src.read(1) == 0
        affected = published_ok & different
        enough = affected & (n >= 3)
        sums = [bs.block_reduce(np.where(common, p, 0.).astype("float64"), 2) for p in (p0, p1)]
        power = [bs.aggregate_power(p, np.where(ok, 0, bs.REASONS["not_fully_focused"]).astype("uint16"))[0]
                 for p, ok in ((p0, ok0), (p1, ok1))]
        old = bs.delta_db(power[0], power[1], enough)
        new = bs.delta_db(sums[0], sums[1], enough)  # equal common count cancels in ratio
        diff = np.abs(old[enough] - new[enough])
        rows.append({"window_id": w["window_id"], "published_valid_hh_cells": int(published_ok.sum()),
                     "different_native_support_cells": int(affected.sum()),
                     "would_fail_common_coverage": int((affected & (n < 3)).sum()),
                     "max_abs_delta_difference_db_where_common_enough": float(diff.max()) if diff.size else None,
                     "delta_difference_gt_0_1_db_cells": int((diff > 0.1).sum())})
    return {"scope": "HH, complete exported analysis rectangle (mine AND surroundings), per-window cells; not unique ground area. No baseline/flag recomputation.",
            "windows": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rerun", required=True, help="Existing no-publish run ID")
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    study = read(OUT / "study.json")
    manifest = study["manifest"]
    protocol = read(CASE / "protocol.json")
    by_id = {w["window_id"]: w for w in study["windows"]}
    sampling = read(OUT / "annotation/sampling_frame.json")
    blind = read(OUT / "annotation/units_for_annotators.geojson")
    controls = [u for u in sampling["units"] if u["stratum"].endswith("_control")]
    k = sampling["unit_cells"]
    block = int(protocol["flagging"]["calibration_block_m"] / protocol["observable"]["primary"]["analysis_spacing_m"])
    calibration = []
    for u in controls:
        r, c = u["block_row"] * k, u["block_col"] * k
        cell_flags = [((rr // block + cc // block) % 2 == 0) for rr in range(r, r+k) for cc in range(c, c+k)]
        calibration.append((any(cell_flags), all(cell_flags)))
    baseline = []
    for w in study["windows"]:
        hh = next(p for p in w["pols"] if p["pol"] == "HH")
        b = hh.get("baseline")
        if b and b["status"] == "ok":
            baseline.append({"window_id": w["window_id"], "direction": w["direction"], "declared_pairs": b["n_pairs"],
                             "mutually_disjoint": max_disjoint(b["pair_ids"], by_id)})
    rerun_dir = CASE / "runs" / args.rerun
    rerun = read(rerun_dir / "study.json")
    identical, different = [], []
    for o in manifest["outputs"]:
        (identical if sha(OUT / o["path"]) == sha(rerun_dir / o["path"]) else different).append(o["path"])
    normalize = lambda s: {k: v for k, v in s.items() if k not in ("manifest", "run_id")}
    report_same = (OUT / "report/report.html").read_text(encoding="utf-8").replace(study["run_id"], "<RUN>") == (
        rerun_dir / "report/report.html").read_text(encoding="utf-8").replace(args.rerun, "<RUN>")
    data = {
        "reviewed_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "branch": git("branch", "--show-current"), "head": git("rev-parse", "HEAD"),
        "baseline_commit": "22c6ed951463bdb965a7557d57c19f88ec90c545", "published_run": study["run_id"],
        "v2_published_changes_since_baseline": git("diff", "--name-only", "22c6ed9..HEAD", "--", "cases/benguerir/output").splitlines(),
        "inputs": integrity(manifest["inputs"], ROOT), "outputs": integrity(manifest["outputs"], OUT),
        "reproduction": {"run": args.rerun, "published": False, "identical_declared_outputs": len(identical),
            "different_declared_outputs": different, "report_identical_after_normalizing_run_id": report_same,
            "study_identical_except_manifest_and_run_id": normalize(study) == normalize(rerun),
            "study_different_fields_outside_manifest": differences(study, rerun)},
        "boundary_state": study["boundary"]["state"], "reference_status": study["references"]["status"],
        "annotation": {"units": len(sampling["units"]), "ids_revealing_stratum": sum(
            any(s in f["id"] for s in refs.STRATA) for f in blind["features"]), "control_units": len(controls),
            "control_units_touching_calibration": sum(x[0] for x in calibration),
            "control_units_entirely_in_calibration": sum(x[1] for x in calibration),
            "optical_modes": dict(Counter(u["optical_mode"] for u in sampling["units"])),
            "optical_groups": dict(Counter(u["group"] for u in sampling["units"])),
            "units_on_development_windows": sum(by_id[u["window_id"]]["development_window"] for u in sampling["units"])},
        "baselines": baseline, "synthetic_checks": synthetic_checks(), "native_support": native_support(study),
        "chronology": {"declared_protocol_freeze": protocol["frozen_utc"], "published_created_utc": manifest["created_utc"],
            "first_protocol_commit": git("log", "--reverse", "--format=%H %cI", "--", "cases/benguerir-surface-study/protocol.json").splitlines()[0],
            "note": "Declared freeze is later than published output; earlier Git commit is evidence of prior protocol text, not proof of no prior local analysis."},
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.out), "reproduction": data["reproduction"],
                      "annotation": {k: v for k, v in data["annotation"].items() if k != "optical_groups"},
                      "synthetic_checks": data["synthetic_checks"],
                      "native_support_affected_window_cells": sum(w["different_native_support_cells"] for w in data["native_support"]["windows"])}, indent=2))


if __name__ == "__main__":
    main()

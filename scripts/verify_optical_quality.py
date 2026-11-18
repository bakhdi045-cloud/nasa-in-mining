"""Offline verification of the optical inventory: no network, no token.

For every measured product: the stored QA crop exists and has the recorded SHA-256; the study / control fractions, the diagnostic bit
fractions and the status recomputed from the crop alone equal the recorded values; the pairs, the acquisition statuses and the three bounds
are recomputed from the product statuses and equal the recorded result. Exit code 0 only if everything matches.

Run: python scripts/verify_optical_quality.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nasa_in_mining.surface import optical_quality as oq  # noqa: E402

D = ROOT / "cases" / "benguerir-surface-study" / "optical_inventory"
TOL = 1e-9


def main() -> int:
    inv = json.loads((D / "inventory.json").read_text(encoding="utf-8"))
    zones = json.loads((ROOT / "cases" / "benguerir-surface-study" / "zones.geojson").read_text(encoding="utf-8"))
    problems, n = [], 0
    for pid, r in inv["products_measured"].items():
        if "chip" not in r:
            if r["status"] in (oq.ACCEPTED, oq.REJ_QUALITY, oq.REJ_COVERAGE):
                problems.append(f"{pid}: a measured status without a stored crop")
            continue
        n += 1
        chip = D / r["chip"]
        if not chip.is_file():
            problems.append(f"{pid}: crop missing")
            continue
        if hashlib.sha256(chip.read_bytes()).hexdigest() != r["chip_sha256"]:
            problems.append(f"{pid}: crop SHA-256 differs from the record")
        fr = oq.fractions_from_chip(chip, r["policy"], zones)
        status, _ = oq.classify(fr["study"], fr["control"])
        for key, val in (("clear_study", fr["study"]["clear"]), ("clear_control", fr["control"]["clear"]), ("valid_study", fr["study"]["valid"]), ("valid_control", fr["control"]["valid"])):
            if val is None or abs(val - r[key]) > TOL:
                problems.append(f"{pid}: {key} recomputed {val} != recorded {r[key]}")
        if status != r["status"]:
            problems.append(f"{pid}: status recomputed {status} != recorded {r['status']}")
        if oq.bits_from_chip(chip, r["policy"], zones) != r["bit_fractions"]:
            problems.append(f"{pid}: bit fractions differ")
    # acquisitions, pairs and bounds from the recorded product statuses
    by_w = {}
    for p in inv["pairs"]:
        sb, sa = list(p["before_product_statuses"].values()), list(p["after_product_statuses"].values())
        if oq.acquisition_status(sb) != p["before_status"] or oq.acquisition_status(sa) != p["after_status"]:
            problems.append(f"pair {p['window_id']} {p['before_acquisition']}/{p['after_acquisition']}: acquisition status differs")
        if oq.pair_class(p["before_status"], p["after_status"]) != p["class"]:
            problems.append(f"pair {p['window_id']}: class differs")
        if not p["development"]:
            by_w.setdefault(p["window_id"], []).append({"acq": (p["before_acquisition"], p["after_acquisition"]), "class": p["class"]})
    got = oq.bounds(by_w, set(inv["development_acquisitions"]))
    for k, v in got.items():
        if v["max_independent_groups"] != inv["result"]["bounds"][k]["max_independent_groups"]:
            problems.append(f"bound {k}: recomputed {v['max_independent_groups']} != recorded {inv['result']['bounds'][k]['max_independent_groups']}")
    print(f"crops checked: {n}; products: {len(inv['products_measured'])}; pairs: {len(inv['pairs'])}; bounds recomputed: "
          + ", ".join(f"{k}={v['max_independent_groups']}" for k, v in got.items()))
    for p in problems:
        print("PROBLEM:", p)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())

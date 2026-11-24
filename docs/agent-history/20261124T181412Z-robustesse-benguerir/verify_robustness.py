"""Offline check of the robustness deliverables (no network): manifests, protocol hashes, historical outputs, key figures.

Run from the repository root: python docs/agent-history/20261124T181412Z-robustesse-benguerir/verify_robustness.py
"""
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
CASE = ROOT / "cases/benguerir-opera-robustness"
problems = []


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_manifest(folder: Path, outputs_rel_to: Path):
    m = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    bad = [o["path"] for o in m["outputs"] if not (outputs_rel_to / o["path"]).is_file() or sha(outputs_rel_to / o["path"]) != o["sha256"]]
    for c in m.get("code", []):
        if sha(ROOT / c["path"]) != c["sha256"]:
            bad.append("code changed since the run: " + c["path"])
    print(f"{folder.relative_to(ROOT)}: run {m['run_id']}, code {m.get('code_commit', '')[:7]} dirty={m.get('code_dirty')}, outputs {len(m['outputs'])}, problems {len(bad)}")
    problems.extend(f"{folder.name}: {b}" for b in bad)
    return m


check_manifest(CASE / "output", CASE / "output")
for sub in ("pluie", "optique", "t045"):
    if (CASE / sub / "manifest.json").exists():
        check_manifest(CASE / sub, CASE / sub)
    else:
        problems.append(f"{sub}: no manifest")
# protocols
for f, expect in (("protocol.json", "107828bd55aa53020d7c24e2ec84ccb04432b235ebfda1a16fd373acdc7faefe"),):
    if sha(CASE / f) != expect:
        problems.append(f"protocol {f} changed")
# historical outputs untouched
for case in ("benguerir-opera-history", "benguerir-public-pilot"):
    out = ROOT / "cases" / case / "output"
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    bad = [o["path"] for o in m["outputs"] if sha(out / o["path"]) != o["sha256"]]
    print(f"historical {case} {m['run_id']}: {len(m['outputs']) - len(bad)}/{len(m['outputs'])} outputs identical")
    problems.extend(f"{case}: {b}" for b in bad)
# key figures quoted in the report
rows = list(csv.DictReader(open(CASE / "output/robustness.csv", encoding="utf-8")))
key = {(r["year"], r["polarization"]): r for r in rows if r["threshold_db"] == "2.0" and r["comparison"] == "témoins appariés"}
for (y, p), (d, lo, hi) in {("2024", "VV"): (0.73, 0.01, 1.42), ("2024", "VH"): (1.41, 0.76, 2.07)}.items():
    r = key[(y, p)]
    got = tuple(round(float(r[k]), 2) for k in ("difference_pp", "ci95_low_pp_1km", "ci95_high_pp_1km"))
    print(f"{y} {p} matched difference {got}")
    if got != (d, lo, hi):
        problems.append(f"{y} {p}: {got} != {(d, lo, hi)}")
hist = list(csv.DictReader(open(ROOT / "cases/benguerir-opera-history/output/statistics.csv", encoding="utf-8")))
for r in rows:
    if r["comparison"] == "témoin historique filtré":
        h = next(x for x in hist if x["year"] == r["year"] and x["polarization"] == r["polarization"] and float(x["threshold_db"]) == float(r["threshold_db"]) and x["region"] == "control_screened")
        if abs(float(h["persistent_fraction"]) * 100 - float(r["control_pct"])) > 1e-9:
            problems.append(f"historical control row differs {r['year']} {r['polarization']} {r['threshold_db']}")
print("historical control rows re-derived from statistics.csv: checked")
for p in problems:
    print("PROBLEM:", p)
print("OK" if not problems else f"{len(problems)} problem(s)")
sys.exit(1 if problems else 0)

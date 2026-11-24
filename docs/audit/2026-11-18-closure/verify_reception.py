"""Read-only reception checks; writes only this folder's evidence.json.

Does not download images, rerun the study, or manufacture annotations.
Optical pixel fractions are checked separately by scripts/verify_optical_quality.py.
"""
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

from nasa_in_mining.surface.contract import SurfaceStudy
from nasa_in_mining.surface.packet import verify_packet
from nasa_in_mining.surface.study import verify_run

ROOT = Path(__file__).resolve().parents[3]
CASE = ROOT / "cases/benguerir-surface-study"
OUT = CASE / "output"
INV = CASE / "optical_inventory"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def files(entries, base):
    return {"count": len(entries), "bad": [e["path"] for e in entries
            if not (base / e["path"]).is_file() or sha(base / e["path"]) != e["sha256"]]}


def independent_max(options):
    """Enumerate skip/choose alternatives without calling the production optimizer."""
    windows = sorted(options)
    def visit(i, used):
        if i == len(windows):
            return 0
        best = visit(i + 1, used)
        for acqs in options[windows[i]]:
            if not (acqs & used):
                best = max(best, 1 + visit(i + 1, used | acqs))
        return best
    return visit(0, set())


study = read(OUT / "study.json")
manifest = study["manifest"]
old = read(ROOT / "docs/agent-history/20261118T034500Z-technical-closure/baseline/study_20261118T020728Z.json")
old_hash = {e["path"]: e["sha256"] for e in old["manifest"]["outputs"]}
map_files = [e for e in manifest["outputs"] if e["path"].startswith(("rasters/", "layers/"))]
radar_files = [e for e in map_files if not e["path"].startswith("layers/s2rgb_")]
frozen = CASE / "packets" / study["references"]["packet_id"]
packet_errors = verify_packet(read(frozen / "PACKET_MANIFEST.json"), read(frozen / "ANALYST_MANIFEST.json"), frozen / "annotator_package.zip")
inv = read(INV / "inventory.json")
with (INV / "inventory.csv").open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
problems, catalogue = [], {}
for name, q in inv["queries"].items():
    raw = gzip.decompress((INV / q["response"]["file"]).read_bytes())
    items = json.loads(raw)
    good = hashlib.sha256(raw).hexdigest() == q["response"]["sha256_uncompressed"]
    catalogue[name] = {"items": len(items), "hash_ok": good, "reported_complete": q["complete"]}
    if not good or len(items) != q["n_unique"]:
        problems.append(f"catalogue {name}")
for r in rows:
    t0, t1, ts = [datetime.fromisoformat(r[k].replace("Z", "+00:00")) for k in ("radar_t0", "radar_t1", "scene_utc")]
    gap = ((t0 - ts) if r["role"] == "before" else (ts - t1)).total_seconds() / 86400
    if (0 <= gap <= inv["strict_days"]) != (r["within_strict"] == "True"):
        problems.append(f"UTC bracket {r['product_id']}")
    q = inv["products_measured"].get(r["product_id"])
    if q and q["status"] != r["quality_status"]:
        problems.append(f"CSV status {r['product_id']}")
    if r["development"] == "False" and r["within_strict"] == "True" and not q:
        problems.append(f"unmeasured strict reserve product {r['product_id']}")
for pair in inv["pairs"]:
    for side in ("before", "after"):
        expected = {r["product_id"]: r["quality_status"] for r in rows if r["window_id"] == pair["window_id"]
                    and r["within_strict"] == "True" and r["role"] == side and r["physical_acquisition"] == pair[f"{side}_acquisition"]}
        if expected != pair[f"{side}_product_statuses"]:
            problems.append(f"pair product links {pair['window_id']} {side}")
excluded = set(inv["development_acquisitions"])
bounds = {}
for name, accepted in (("catalogue_availability", {"rejected", "possible", "confirmed"}),
                       ("possible_with_unknowns", {"possible", "confirmed"}), ("confirmed", {"confirmed"})):
    options = {}
    for p in inv["pairs"]:
        acqs = {p["before_acquisition"], p["after_acquisition"]}
        if not p["development"] and p["class"] in accepted and not acqs & excluded:
            options.setdefault(p["window_id"], []).append(acqs)
    bounds[name] = independent_max(options)
    if bounds[name] != inv["result"]["bounds"][name]["max_independent_groups"]:
        problems.append(f"bound {name}")
repro_dir = CASE / "runs/20261118T035801Z"
repro = read(repro_dir / "study.json")
repro_diffs = [e["path"] for e in manifest["outputs"] if sha(OUT / e["path"]) != sha(repro_dir / e["path"])]
html_same = (OUT / "report/report.html").read_text(encoding="utf-8").replace(study["run_id"], "<RUN>") == (repro_dir / "report/report.html").read_text(encoding="utf-8").replace(repro["run_id"], "<RUN>")
data = {
    "review_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "reviewed_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
    "run_id": study["run_id"], "code_commit": manifest["code_commit"], "config_sha256": manifest["config_sha256"],
    "study_protocol": study["protocol"], "inventory_protocol_sha256": sha(CASE / "protocol_v1.3.1.json"),
    "inputs": files(manifest["inputs"], ROOT), "outputs": files(manifest["outputs"], OUT),
    "verify_run_errors": verify_run(OUT, SurfaceStudy.model_validate(study)),
    "maps": {"all_count": len(map_files), "radar_count": len(radar_files), "rgb_count": len(map_files) - len(radar_files),
             "changed": [e["path"] for e in map_files if old_hash.get(e["path"]) != e["sha256"]]},
    "changed_study_top_level_keys": sorted(k for k in old.keys() | study.keys() if old.get(k) != study.get(k)),
    "packet": {"id": study["references"]["packet_id"], "errors": packet_errors, "annotations": study["references"]["n_annotated"], "status": study["references"]["status"]},
    "inventory": {"products": len(inv["products_measured"]), "statuses": dict(Counter(p["status"] for p in inv["products_measured"].values())),
                  "catalogues": catalogue, "crosslink_errors": problems, "independent_bounds": bounds},
    "stored_reproduction": {"run_id": repro["run_id"], "new_run_executed": False,
                            "matching_outputs": len(manifest["outputs"]) - len(repro_diffs), "different": repro_diffs,
                            "html_equal_except_run_id": html_same},
    "limits": ["Stored local files and catalogue snapshots; no fresh network retrieval.",
               "Stored reproduction compared, not a new scientific run.",
               "Neither hashes nor passing software tests constitute independent scientific validation."]
}
Path(__file__).with_name("evidence.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: data[k] for k in ("run_id", "inputs", "outputs", "maps", "changed_study_top_level_keys", "packet", "inventory", "stored_reproduction")}, indent=2))
assert not problems and not packet_errors and not data["verify_run_errors"]
assert not data["inputs"]["bad"] and not data["outputs"]["bad"] and not data["maps"]["changed"]
assert repro_diffs == ["report/report.html"] and html_same

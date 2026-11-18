"""Read-only review of declared files and flagged annotation units.

Writes only evidence.json beside this script. Does not rerun/publish the study.
Code 255 in categorical flags means not observable even when nodata is None.
"""
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
import rasterio
from nasa_in_mining.surface.packet import verify_packet

ROOT = Path(__file__).resolve().parents[3]
CASE = ROOT / "cases/benguerir-surface-study"
OUT = CASE / "output"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def hashes(entries, root):
    return {"count": len(entries), "mismatches": [e["path"] for e in entries
            if not (root / e["path"]).is_file() or sha(root / e["path"]) != e["sha256"]]}


study = read(OUT / "study.json")
manifest = study["manifest"]
old = read(ROOT / "docs/agent-history/20261118T012650Z-independent-reference-readiness/baseline/study_20261116T151130Z.json")
old_hashes = {e["path"]: e["sha256"] for e in old["manifest"]["outputs"]}
radar = [e for e in manifest["outputs"] if e["path"].startswith("rasters/") or
         (e["path"].startswith("layers/") and not e["path"].startswith("layers/s2rgb_"))]
frame = read(OUT / "annotation/analyst/sampling_frame.json")
flagged = [u for u in frame["units"] if u["stratum"].startswith("flagged")]
cache, mismatch, mixed, partial, partial_by_lot = {}, [], [], [], Counter()
for u in flagged:
    wid = u["window_id"]
    if wid not in cache:
        with rasterio.open(OUT / "rasters" / f"flags_HH_{wid}.tif") as src:
            cache[wid] = src.read(1)
    r0, c0 = u["block_row"] * 3, u["block_col"] * 3
    codes = cache[wid][r0:r0 + 3, c0:c0 + 3]
    valid = codes != 255
    for side in ("optical_before_item", "optical_after_item"):
        with rasterio.open(ROOT / "data/S2" / u[side] / "scl.tif") as src:
            scl = src.read(1, window=((r0, r0 + 3), (c0, c0 + 3)))
        valid &= np.isin(scl, [4, 5, 6])
    nv = int(valid.sum())
    nf = int((np.isin(codes, [1, 2]) & valid).sum())
    if (nv, nf) != (u["n_valid"], u["n_flagged"]):
        mismatch.append({"unit": u["public_id"], "computed": [nv, nf], "declared": [u["n_valid"], u["n_flagged"]]})
    if nf < nv:
        mixed.append(u["public_id"])
    if nv < 9:
        partial.append(u["public_id"])
        partial_by_lot[u["lot"]] += 1
public = read(OUT / "annotation/annotator/PACKET_MANIFEST.json")
frozen = CASE / "packets" / public["packet_id"]
frozen_errors = verify_packet(read(frozen / "PACKET_MANIFEST.json"), read(frozen / "ANALYST_MANIFEST.json"), frozen / "annotator_package.zip")
inv = read(CASE / "optical_inventory/inventory.json")
with (CASE / "optical_inventory/inventory.csv").open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
quality = {}
for source in sorted({r["source"] for r in rows}):
    subset = [r for r in rows if r["source"] == source]
    quality[source] = {"rows": len(subset), "quality_status": dict(Counter(r["quality_status"] for r in subset)),
                       "unique_products": len({r["product_id"] for r in subset})}
data = {
    "review_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "reviewed_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
    "published_run": study["run_id"], "published_code_commit": manifest["code_commit"],
    "protocol_sha256": study["protocol"]["sha256"], "config_sha256": manifest["config_sha256"],
    "inputs": hashes(manifest["inputs"], ROOT), "outputs": hashes(manifest["outputs"], OUT),
    "radar_vs_previous": {"previous_run": old["run_id"], "checked": len(radar),
                          "mismatches": [e["path"] for e in radar if old_hashes.get(e["path"]) != e["sha256"]]},
    "flag_windows": sum(any(p["pol"] == "HH" and p["baseline"]["status"] == "ok" for p in w["pols"]) for w in study["windows"]),
    "packet": {"id": public["packet_id"], "units": len(frame["units"]), "frozen_errors": frozen_errors,
               "flagged_units": len(flagged), "mixed": len(mixed), "partly_observed": len(partial),
               "partly_observed_by_lot": dict(partial_by_lot), "raster_count_mismatches": mismatch},
    "inventory": {"rows_by_source": quality, "reported_group_results": inv["result"],
                  "hls_l30_quality": inv["hls_l30_fmask_quality"]},
    "limits": ["Checks hashes of declared files, not completeness or scientific validity.",
               "No fresh scientific run, annotation, human review or transmission.",
               "Inventory figures are reproduced from stored tables, not a new satellite download.",
               "Prior audit script incorrectly used nodata=None instead of semantic category 255."]
}
Path(__file__).with_name("evidence.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: data[k] for k in ("inputs", "outputs", "radar_vs_previous", "flag_windows", "packet")}, indent=2))
assert not data["inputs"]["mismatches"] and not data["outputs"]["mismatches"]
assert not frozen_errors and not mismatch and not data["radar_vs_previous"]["mismatches"]

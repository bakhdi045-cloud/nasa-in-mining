"""Compare the 2021–2025 portion of the extended release with the frozen release."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

output = Path(sys.argv[1])
prefix = "cases/benguerir-opera-history/output/optique/"
revision = "ee47940b46b9de060e2e7ec84cb36024fc885164"

def previous(name):
    return subprocess.check_output(["git", "show", f"{revision}:{prefix}{name}"])

old = json.loads(previous("manifest.json"))
new = json.loads((output / "manifest.json").read_bytes())
files = [name for name in old["outputs"] if name.endswith((".png", ".tif"))]
for name in files:
    assert old["outputs"][name] == hashlib.sha256((output/name).read_bytes()).hexdigest(), name
assert all(new["crops"][k] == v for k, v in old["crops"].items())
old_scenes = json.loads(previous("scenes.json"))
assert old_scenes == [r for r in json.loads((output/"scenes.json").read_bytes()) if r["year"] >= 2021]
old_table = list(csv.DictReader(previous("surfaces.csv").decode("utf-8").splitlines()))
with (output/"surfaces.csv").open(encoding="utf-8", newline="") as f:
    new_table = list(csv.DictReader(f))
assert [r for r in new_table if int(r["pair"][:4]) >= 2021] == old_table
print("Comparaison historique :", len(files), "cartes identiques,", len(old_scenes), "scènes et empreintes conservées,", len(old_table), "lignes de mesures identiques.")

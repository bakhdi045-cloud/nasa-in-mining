"""Verify the release without reading any pixels of the evaluation reserve."""
import csv
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ATLAS = ROOT / "cases/benguerir-opera-history/output"
OUT = ATLAS / "portfolio"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_hash(path, wanted):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == wanted, path


class Links(HTMLParser):
    def handle_starttag(self, tag, attrs):
        url = dict(attrs).get("href" if tag == "a" else "src" if tag == "img" else "")
        if url:
            assert (OUT / url.split("#")[0]).is_file(), url


def main():
    manifest = load(OUT / "manifest.json")
    for name, wanted in manifest["inputs"].items():
        check_hash(ROOT / name, wanted)
    for name, wanted in manifest["outputs"].items():
        check_hash(OUT / name, wanted)
    Links().feed((OUT / "index.html").read_text(encoding="utf-8"))
    historical = load(ATLAS / "manifest.json")
    for row in historical["outputs"]:
        check_hash(ATLAS / row["path"], row["sha256"])
    dates = set(load(ATLAS / "summary.json")["dates"])
    reserve = {r["date_utc"] for r in load(OUT / "reserve.json")}
    assert len(reserve) == 8 and len(dates) == 46 and reserve.isdisjoint(dates)
    layers = list((ATLAS / "rasters").glob("*.tif"))
    assert len(layers) == 37
    with (OUT / "optique.csv").open(encoding="utf-8") as f:
        optics = list(csv.DictReader(f))
    assert len({r["id"] for r in load(OUT / "scenes.json")}) == 12
    for year in range(2020, 2026):
        rows = [r for r in optics if r["annee"] == str(year)]
        assert {r["groupe_vv"] for r in rows} == {"persistantes", "autres"}
        assert sum(int(r["cellules"]) for r in rows) == 43938
        assert all(0 < int(r["observables"]) <= int(r["cellules"]) for r in rows)
    print(manifest["run_id"], len(manifest["inputs"]), "inputs,", len(manifest["outputs"]), "outputs,",
          len(historical["outputs"]), "historical outputs, 37 maps, 8 disjoint dates, 12 optical scenes, links OK")


if __name__ == "__main__":
    main()

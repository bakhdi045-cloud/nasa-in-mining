"""Verify catalogue counts, series membership, and bytewise offline reproduction."""

from collections import Counter
import csv
from datetime import date
import gzip
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def main(reproduction):
    tables = HERE / "tables"
    summary = json.loads((tables / "summary.json").read_text(encoding="utf-8"))
    catalogue_ids = set()
    for source in summary["inputs"]:
        raw = gzip.decompress((HERE / source["path"]).read_bytes())
        assert hashlib.sha256(raw).hexdigest() == source["sha256_uncompressed"]
        records = json.loads(raw)
        ids = {r["meta"]["concept-id"] for r in records["items"]}
        assert len(ids) == source["cmr_hits"]
        assert not catalogue_ids.intersection(ids)
        catalogue_ids.update(ids)
    granules = load_csv(tables / "granules.csv")
    assert len(granules) == len(catalogue_ids) == summary["metadata_granules"]
    assert {r["cmr_id"] for r in granules} == catalogue_ids
    passes = load_csv(tables / "acquisitions.csv")
    assert len(passes) == summary["pass_groups"]
    assert len({(r["platform"], r["absolute_orbit"], r["date_utc"]) for r in passes}) == summary["unique_physical_passes"]
    assert sum(int(r["catalogue_granules_in_group"]) for r in passes) == len(granules)
    assert sum(r["eligible_for_season_screen"] == "True" for r in passes) == summary["eligible_pass_groups"]
    for row in passes:
        ids = row["cmr_ids"].split("|")
        assert set(ids).issubset(catalogue_ids) and len(set(ids)) == int(row["burst_count"])
        for region in ("study", "control", "control_screened"):
            assert 0 <= float(row[f"coverage_{region}_pct"]) <= 100
    counts = Counter(r["date_utc"][:4] for r in load_csv(tables / "priority_summers.csv"))
    recommended = load_csv(tables / "priority_summers.csv")
    for row in recommended:
        assert row in passes
        assert row["season"] == "JJA" and row["eligible_for_season_screen"] == "True"
        assert row["platform"] == "Sentinel-1A" and row["relative_orbit"] == "T154"
        assert row["sas_version"] == "1.0.2" and row["isce3_version"] == "0.15.0" and row["s1reader_version"] == "0.2.4"
    for year, count in counts.items():
        days = sorted(date.fromisoformat(r["date_utc"]) for r in recommended if r["date_utc"][:4] == year)
        assert len(set(days)) == count
        assert {d.month for d in days} == {6, 7, 8}
        assert all((b - a).days == 12 for a, b in zip(days, days[1:]))
    assert counts == {"2020": 7, "2021": 8, "2022": 7, "2023": 8, "2024": 8, "2025": 8}
    first = sorted(p.name for p in tables.iterdir())
    assert first == sorted(p.name for p in reproduction.iterdir())
    for file in first:
        assert (tables / file).read_bytes() == (reproduction / file).read_bytes(), file
    pilot = ROOT / "cases/benguerir-public-pilot/output"
    prior = json.loads((pilot / "manifest.json").read_text(encoding="utf-8"))
    for item in prior["outputs"]:
        assert hashlib.sha256((pilot / item["path"]).read_bytes()).hexdigest() == item["sha256"]
    print(json.dumps({"metadata_verified": len(granules), "pass_rows_checked": len(passes),
                      "summer_candidates_verified": sum(counts.values()), "dates_per_summer": dict(counts),
                      "identical_inventory_files": first, "pilot_outputs_verified": len(prior["outputs"])}, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))

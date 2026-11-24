"""Offline checks of saved research evidence; does not rerun a scientific study."""
import ast
import gzip
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    for script in HERE.glob("*.py"):
        ast.parse(script.read_text(encoding="utf-8"), filename=script.name)
    catalogue = json.loads((HERE / "catalogue_checks.json").read_text(encoding="utf-8"))
    okay = [q for q in catalogue["queries"] if q["status"] == "ok"]
    failures = [q["name"] for q in catalogue["queries"] if q["status"] != "ok"]
    assert len(okay) == 9 and failures == ["opera_2018"]
    for q in okay:
        raw = gzip.decompress((HERE / q["response"]["path"]).read_bytes())
        assert hashlib.sha256(raw).hexdigest() == q["response"]["sha256_uncompressed"], q["name"]
        payload = json.loads(raw)
        if "hits" in q:
            unique = {item["id"]: item for item in payload}
            assert len(unique) == q["hits"] == q["unique_granules"]
            assert len({item["time_start"][:10] for item in unique.values()}) == q["unique_sensing_dates"]
        else:
            assert len(payload["features"]) == q["returned_sample"] == 3
        # These probes have no credentials; reject accidental signed access URLs in evidence.
        assert not re.search(rb"X-Amz-Signature=|[?&]sig=|Bearer [A-Za-z0-9._-]{16,}", raw, re.I), q["name"]
    mining = json.loads((HERE / "mining_polygons_check.json").read_text(encoding="utf-8"))
    cached = ROOT / ".cache/public-research/global_mining_polygons_v2.gpkg"
    cache_checked = cached.is_file()
    if cache_checked:
        assert digest(cached) == mining["sha256"]
        assert cached.stat().st_size == mining["bytes"]
    assert mining["status"] == "downloaded_and_intersection_checked"
    assert mining["polygons_intersecting_bbox"] == 3
    assert abs(mining["control_overlap_published_mining_km2"] / mining["control_area_km2"]
               - mining["fraction_control_overlapping_published_polygons"]) < 1e-12
    # Verify the published artifacts still match their original manifest and archived run.
    output = ROOT / "cases/benguerir-surface-study/output"
    study = json.loads((output / "study.json").read_text(encoding="utf-8"))
    manifest = study["manifest"]
    assert manifest["run_id"] == "20261118T035545Z"
    archive = output.parent / "runs" / manifest["run_id"]
    assert digest(output / "study.json") == digest(archive / "study.json")
    for item in manifest["outputs"]:
        assert digest(output / item["path"]) == item["sha256"], item["path"]
    # Only new research links are checked; a verbatim historical snapshot keeps its original paths.
    for name in ("REPORT.md", "SOURCES.md", "PLAN_ETUDE.md", "PROMPT_AGENT.md"):
        for target in re.findall(r"\]\(([^)]+)\)", (HERE / name).read_text(encoding="utf-8")):
            if "://" not in target and not target.startswith("#"):
                assert (HERE / target.split("#")[0]).exists(), (name, target)
    print(json.dumps({"status": "passed", "saved_catalogue_responses_verified": len(okay),
                      "unresolved_catalogue_queries": failures, "mining_download_sha256_verified": cache_checked,
                      "published_run": manifest["run_id"], "code_commit": manifest["code_commit"],
                      "published_outputs_verified": len(manifest["outputs"]),
                      "published_study_equal_to_archive": True,
                      "scope": "integrity and consistency checks only, not scientific validation"}, indent=2))


if __name__ == "__main__":
    main()

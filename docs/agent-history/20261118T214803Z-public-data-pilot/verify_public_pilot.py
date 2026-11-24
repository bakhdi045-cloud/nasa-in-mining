"""Verify saved public pilot results against the published files and a second offline run."""
import json
from pathlib import Path
import re
import sys

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from nasa_in_mining.mining.export import sha256  # noqa: E402

CASE = ROOT / "cases/benguerir-public-pilot"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(repro_id):
    published = CASE / "output"
    reproduction = CASE / "runs" / repro_id
    first, second = [read(folder / "manifest.json") for folder in (published, reproduction)]
    files = []
    for folder, manifest in zip((published, reproduction), (first, second), strict=True):
        files.append({r["path"]: r["sha256"] for r in manifest["outputs"]})
        for row in manifest["outputs"]:
            assert sha256(folder / row["path"]) == row["sha256"], row["path"]
        for row in manifest["inputs"] + manifest["code"]:
            assert sha256(ROOT / row["path"]) == row["sha256"], row["path"]
        assert not re.search(r"X-Amz-Signature=|[?&]sig=|Bearer [A-Za-z0-9._-]{16,}",
                             (folder / "manifest.json").read_text(encoding="utf-8"), re.I)
    # The first run was published verbatim from its archival run.
    assert sha256(CASE / "runs" / first["run_id"] / "manifest.json") == sha256(published / "manifest.json")
    assert files[0].keys() == files[1].keys()
    differences = [name for name in files[0] if files[0][name] != files[1][name]]
    assert differences == ["summary.json"], differences
    results = []
    for folder in (published, reproduction):
        result = read(folder / "summary.json")
        result.pop("run_id")
        results.append(result)
    assert results[0] == results[1]
    result = results[0]
    assert len(result["dates"]) == 14
    assert all(r["accepted"] for r in result["coverage"])
    assert result["optical"]["status"] == result["rain"]["status"] == "computed"
    # Independently count persistence from the exported rasters by polygon and check both signed transitions.
    zones = {f["id"]: shape(f["geometry"]) for f in read(published / "zones.geojson")["features"]}
    project = Transformer.from_crs(4326, 32629, always_xy=True).transform
    stats_checked = 0
    for pol in ("VV", "VH"):
        with rasterio.open(published / f"rasters/{pol}_time_series.tif") as seq:
            end = seq.read([seq.count - 2, seq.count - 1, seq.count])
            with rasterio.open(published / f"rasters/{pol}_persistence.tif") as states:
                state = states.read(1)
            finite = np.isfinite(end).all(axis=0)
            assert np.array_equal(np.isfinite(state), finite)
            assert np.array_equal(state[finite] > 0, end[:, finite].min(axis=0) >= 2.0)
            assert np.array_equal(state[finite] < 0, end[:, finite].max(axis=0) <= -2.0)
            for row in (row for row in result["threshold_sensitivity"] if row["pol"] == pol):
                polygon = transform(project, zones[row["region"]])
                mask = geometry_mask([polygon], seq.shape, seq.transform, invert=True) & finite
                threshold = row["threshold_db"]
                count = int((np.any(np.stack([end.min(axis=0) >= threshold, end.max(axis=0) <= -threshold]), axis=0) & mask).sum())
                assert int(mask.sum()) == row["observed_cells"]
                assert abs(count / int(mask.sum()) - row["persistent_fraction"]) < 1e-12
                stats_checked += 1
    historical = ROOT / "cases/benguerir-surface-study/output"
    historical_study = read(historical / "study.json")
    assert historical_study["run_id"] == "20261118T035545Z"
    for entry in historical_study["manifest"]["outputs"]:
        assert sha256(historical / entry["path"]) == entry["sha256"], entry["path"]
    print(json.dumps({"published_run": first["run_id"], "reproduction": second["run_id"],
                      "input_hashes_verified": len(first["inputs"]), "outputs_verified_per_run": len(files[0]),
                      "bit_identical_outputs": len(files[0]) - len(differences), "output_difference": differences,
                      "summary_identical_excluding_run_id": True, "persistence_stats_recounted": stats_checked,
                      "historical_outputs_verified": len(historical_study["manifest"]["outputs"])}, indent=2))


if __name__ == "__main__":
    verify(sys.argv[1])

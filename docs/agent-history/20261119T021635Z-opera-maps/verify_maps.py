"""Recount map statistics and spot-check source pixels independently of the mapping code."""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from pyproj import Transformer
import rasterio
from rasterio.features import geometry_mask
from shapely.geometry import shape
from shapely.ops import transform

ROOT = Path(__file__).resolve().parents[2].parent
CASE = ROOT / "cases/benguerir-opera-history"
OUTPUT = CASE / "output"
DOWNLOAD = ROOT / "docs/agent-history/20261119T011856Z-opera-download/download_manifest.json"


def data(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    with rasterio.open(path) as dataset:
        return dataset.read(1)


def same_run(repro_id):
    archive = CASE / "runs" / repro_id
    manifests = [data(folder / "manifest.json") for folder in (OUTPUT, archive)]
    records = []
    for folder, manifest in zip((OUTPUT, archive), manifests, strict=True):
        result = {f["path"]: f["sha256"] for f in manifest["outputs"]}
        assert len(result) == 81
        for name, value in result.items():
            assert sha(folder / name) == value
        for f in manifest["code"] + manifest["inputs"]:
            assert sha(ROOT / f["path"]) == f["sha256"]
        records.append(result)
    assert records[0].keys() == records[1].keys()
    changes = [name for name in records[0] if records[0][name] != records[1][name]]
    assert changes == ["index.html", "summary.json"], changes
    for name in changes:
        text = [(folder / name).read_text(encoding="utf-8").replace(manifest["run_id"], "<run-id>")
                for folder, manifest in zip((OUTPUT, archive), manifests, strict=True)]
        assert text[0] == text[1], name
    assert manifests[0]["inputs"] == manifests[1]["inputs"]
    return len(records[0]) - len(changes)


def compare_maps(summary):
    with rasterio.open(OUTPUT / "rasters/common_support.tif") as src:
        support = src.read(1) == 1
        affine, grid = src.transform, src.shape
    project = Transformer.from_crs(4326, 32629, always_xy=True).transform
    regions = {f["id"]: geometry_mask([transform(project, shape(f["geometry"]))], grid, affine, invert=True)
               for f in data(OUTPUT / "zones.geojson")["features"]}
    assert len(summary["layers"]) == 37
    for layer in summary["layers"]:
        with rasterio.open(OUTPUT / layer["tif"]) as ds:
            assert ds.crs.to_epsg() == 32629 and ds.transform == affine and ds.shape == grid
            if layer["kind"] not in ("quality", "support"):
                assert np.array_equal(np.isfinite(ds.read(1)), support)
        with Image.open(OUTPUT / layer["png"]) as im:
            assert im.size == (grid[1], grid[0])
            im.verify()
    rows_checked = 0
    for pol in ("VV", "VH"):
        series = []
        for year in range(2020, 2026):
            state = read(OUTPUT / f"rasters/{year}_{pol}_persistence.tif")
            delta = read(OUTPUT / f"rasters/{year}_{pol}_delta.tif")
            assert set(np.unique(state[support])) <= {-1, 0, 1}
            series.append(state)
            for row in (r for r in summary["statistics"] if
                        r["year"] == year and r["polarization"] == pol and r["threshold_db"] == 2.0):
                mask = regions[row["region"]] & support
                assert row["valid_cells"] == int(mask.sum())
                assert row["up_cells"] == int((state[mask] == 1).sum())
                assert row["down_cells"] == int((state[mask] == -1).sum())
                assert row["median_delta_db"] == float(np.median(delta[mask]))
                rows_checked += 1
        for label, sign in (("up", 1), ("down", -1)):
            actual = read(OUTPUT / f"rasters/{pol}_recurrence_{label}.tif")
            assert np.array_equal(actual[support], (np.stack(series) == sign).sum(axis=0)[support])
    return affine, regions, support, rows_checked


def spot_check(summary, affine, regions, support):
    # Use three distinct parts of each zone, over the full time series.
    picks = []
    for region in regions.values():
        cells = np.argwhere(region & support)
        picks.extend(tuple(cells[i]) for i in (len(cells) // 4, len(cells) // 2, 3 * len(cells) // 4))
    points = [affine * (c + 0.5, r + 0.5) for r, c in picks]
    dates = summary["dates"]
    manifest = data(DOWNLOAD)
    rasters = {}
    for item in manifest["files"]:
        path = ROOT / manifest["cache"] / item["path"]
        burst = item["granule_id"].split("_")[3]
        with rasterio.open(path) as dataset:
            values = [np.ma.asarray(z, dtype="float64").filled(np.nan)[0] for z in dataset.sample(points, masked=True)]
        rasters[burst, item["date"], item["layer"]] = np.array(values)
    for i, cell in enumerate(picks):
        def source(burst, layer):
            return np.array([rasters[burst, day, layer][i] for day in dates])
        for burst in sorted({key[0] for key in rasters}):
            vv, vh = source(burst, "VV"), source(burst, "VH")
            if np.all(source(burst, "mask") == 0) and np.all(np.isfinite(vv) & np.isfinite(vh) & (vv > 0) & (vh > 0)):
                break
        else:
            raise AssertionError(f"Source cannot reproduce a supported pixel: {cell}")
        for pol, values in (("VV", vv), ("VH", vh)):
            for yr, local in summary["summers"].items():
                ref = np.median([values[dates.index(day)] for day in local["early"]])
                terminal = np.array([values[dates.index(day)] for day in local["late"]])
                deltas = 10 * np.log10(terminal / ref)
                expected = 10 * np.log10(np.median(terminal) / ref)
                state = int(np.all(deltas >= 2)) - int(np.all(deltas <= -2))
                assert abs(read(OUTPUT / f"rasters/{yr}_{pol}_delta.tif")[cell] - expected) <= 1e-4
                assert read(OUTPUT / f"rasters/{yr}_{pol}_persistence.tif")[cell] == state
    return len(picks) * len(summary["summers"]) * 2


def main(repro_id):
    identical = same_run(repro_id)
    summary = data(OUTPUT / "summary.json")
    affine, regions, support, stats_checked = compare_maps(summary)
    checked = spot_check(summary, affine, regions, support)
    prior = {}
    for folder in ("benguerir-public-pilot", "benguerir-surface-study"):
        case = ROOT / "cases" / folder / "output"
        manifest = data(case / "manifest.json") if (case / "manifest.json").exists() else data(case / "study.json")["manifest"]
        for item in manifest["outputs"]:
            assert sha(case / item["path"]) == item["sha256"]
        prior[folder] = len(manifest["outputs"])
    print(json.dumps({"outputs_per_run": 81, "bit_identical_outputs": identical, "run_id_only": ["index.html", "summary.json"],
                      "verified_maps": 37, "regional_stats_recounted": stats_checked,
                      "source_cell_year_polarization_comparisons": checked, "previous_outputs": prior}, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])

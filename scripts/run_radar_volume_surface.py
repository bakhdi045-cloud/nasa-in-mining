"""Extract consecutive-summer radar change areas on the OPERA atlas support."""
import json
from pathlib import Path

import numpy as np
import rasterio

import run_opera_history as atlas


def run():
    config = atlas.read_json(atlas.CASE / "protocol.json")
    years = config["period"]
    pixel = config["pixel_spacing_m"]
    _, _, dims, affine, zones = atlas.domain(pixel, config["grid_epsg"])
    cube, support, _, dates, inputs = atlas.load_stack(config, dims, affine, zones["study"] | zones["control"])
    composites = {}
    for year in years:
        monthly = []
        for month in config["season_months"]:
            indices = [i for i, date in enumerate(dates) if date.startswith(f"{year}-{month:02d}-")]
            if not indices:
                raise ValueError(f"No radar acquisition in {year}-{month}")
            monthly.append(np.median(cube[indices], axis=0))
        composites[year] = np.median(monthly, axis=0)

    # Check the underlying composites against both independent published endpoint files.
    endpoint = atlas.db_ratio(composites[years[-1]], composites[years[0]])
    for band, pol in enumerate(atlas.POLARIZATIONS):
        path = atlas.CASE / "output/rasters" / f"{years[-1]}_{years[0]}_{pol}_delta.tif"
        with rasterio.open(path) as ds:
            published = ds.read(1, masked=True)
            np.testing.assert_array_equal(~np.ma.getmaskarray(published), support)
            np.testing.assert_array_equal(published.data[support], endpoint[band, support])

    rows = []
    for start, end in zip(years, years[1:]):
        change = atlas.db_ratio(composites[end], composites[start])
        for threshold in config["sensitivity_thresholds_db"]:
            selected = np.all(change >= threshold, axis=0) | np.all(change <= -threshold, axis=0)
            counts = {}
            for name in ("study", "control_screened"):
                valid = support & zones[name]
                counts[name] = {"valid": int(valid.sum()), "changed": int((selected & valid).sum())}
            mine, control = counts.values()
            background = control["changed"] / control["valid"] * mine["valid"]
            rows.append(dict(start=start, end=end, threshold=threshold, **counts,
                             excess_ha=max(0, mine["changed"] - background) * pixel**2 / 10000))
    result = dict(atlas_run=atlas.read_json(atlas.CASE / "output/manifest.json")["run_id"],
                  input_count=len(inputs), dates=dates, pixel_m=pixel,
                  main_threshold=config["main_threshold_db"], rows=rows)
    target = atlas.ROOT / "web/src/volumes/radar-surfaces.json"
    target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{len(rows)} interval/threshold results, {len(inputs)} verified inputs, two endpoint rasters matched")


if __name__ == "__main__":
    run()

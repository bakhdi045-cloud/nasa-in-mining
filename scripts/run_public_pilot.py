"""Compute a reproducible historical Benguerir pilot from verified public-data crops."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess

import numpy as np
from pyproj import Transformer
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import reproject, Resampling
from shapely.geometry import box, mapping
from shapely.ops import transform, unary_union
from shapely.wkb import loads

from fetch_public_pilot import CACHE, CASE, CATALOGUE, EPSG, OLD, PIXEL, PROTOCOL, ROOT, grid, read_json, select
from nasa_in_mining.access.sentinel2 import BANDS, SCL_CLEAR
from nasa_in_mining.mining import export

REGION_NAMES = ("study", "control", "control_screened")
MINING = ROOT / ".cache/public-research/global_mining_polygons_v2.gpkg"
MINING_SHA = "6936e2743a21ba952b4de3e4b6f77099a0aa4479f7e2639d9d1b0787876a3ea1"
COLORS = {-1: (45, 117, 207, 255), 0: (204, 209, 211, 195), 1: (223, 96, 37, 255)}


def verified(path, expected):
    if export.sha256(path) != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": expected}


def region_masks(zones, dims, affine, buffer_m, inputs, output):
    inputs.append(verified(MINING, MINING_SHA))
    forward = Transformer.from_crs(4326, EPSG, always_xy=True).transform
    inverse = Transformer.from_crs(EPSG, 4326, always_xy=True).transform
    local = box(*unary_union([zones["study"], zones["control"]]).buffer(buffer_m).bounds)
    # Clip to a bounding box generous enough to preserve the buffer around both study regions.
    bounds = transform(inverse, local.buffer(1000)).envelope
    headers = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
    with sqlite3.connect(MINING.as_uri() + "?mode=ro", uri=True) as conn:
        table, column, srs = conn.execute("SELECT table_name, column_name, srs_id FROM gpkg_geometry_columns").fetchone()
        if srs != 4326 or not table.isidentifier() or not column.isidentifier():
            raise ValueError("Unexpected GeoPackage schema")
        nearby = []
        for (blob,) in conn.execute(f'SELECT "{column}" FROM "{table}"'):
            geom = loads(blob[8 + headers[(blob[3] >> 1) & 7]:])
            if geom.intersects(bounds):
                nearby.append(geom.intersection(bounds))
    mining = transform(forward, unary_union(nearby))
    screened = zones["control"].difference(mining.buffer(buffer_m))
    masks = {}
    for key, geom in zip(REGION_NAMES, (zones["study"], zones["control"], screened), strict=True):
        masks[key] = geometry_mask([geom], dims, affine, invert=True)
        if not masks[key].any():
            raise ValueError(f"Empty region: {key}")
    features = read_json(OLD / "zones.geojson")["features"]
    features.extend([
        {"type": "Feature", "id": "mining_2019", "geometry": mapping(transform(inverse, mining)),
         "properties": {"role": "mining_2019", "source": "Maus et al., 2022, DOI 10.1594/PANGAEA.942325",
                        "license": "CC BY-SA 4.0", "attribution": "Clipped adaptation, imagery mainly 2019"}},
        {"type": "Feature", "id": "control_screened", "geometry": mapping(transform(inverse, screened)),
         "properties": {"role": "control_screened", "buffer_m": buffer_m, "license": "CC BY-SA 4.0",
                        "source": "Control geometry minus buffered Maus et al. (2022) polygons"}},
    ])
    export.write_json(output / "zones.geojson", {"type": "FeatureCollection", "features": features})
    return masks, {"intersection_km2": float(zones["control"].intersection(mining).area / 1e6),
                   "excluded_km2": float((zones["control"].area - screened.area) / 1e6)}


def radar_cube(protocol, selected, bounds, dims, affine, masks, inputs):
    pols = protocol["polarizations"]
    data, valid_dates, coverage = [], [], []
    for row in selected:
        burst_arrays = []
        for burst in row["bursts"]:
            bands = {}
            for layer, url in burst["assets"].items():
                path = CACHE / "radar" / f"{burst['granule_id']}_{layer}.tif"
                provenance = read_json(path.with_suffix(".json"))
                if provenance["url"] != url or provenance["bounds"] != list(bounds):
                    raise ValueError(f"Crop provenance differs: {path.name}")
                file = verified(path, provenance["sha256"])
                inputs.append({**file, **provenance})
                with rasterio.open(path) as source:
                    if source.crs.to_epsg() != EPSG or source.transform != affine or source.shape != dims:
                        raise ValueError(f"Crop grid differs: {path.name}")
                    bands[layer] = source.read(1)
            values = np.stack([bands[pol] for pol in pols])
            valid = (bands["mask"] == 0) & np.all(np.isfinite(values) & (values > 0), axis=0)
            burst_arrays.append(np.where(valid[None], values, np.nan))
        merged_valid = np.any(np.isfinite(np.array(burst_arrays)[:, 0]), axis=0)
        fractions = {key: float(merged_valid[mask].mean()) for key, mask in masks.items()}
        accepted = min(fractions.values()) >= protocol["minimum_daily_coverage"]
        coverage.append({"date": row["date"], "coverage": fractions, "accepted": accepted,
                         "acquisitions_utc": [b["time_utc"] for b in row["bursts"]]})
        if accepted:
            data.append(burst_arrays)
            valid_dates.append(row["date"])
    if len(data) < protocol["minimum_dates"]:
        raise ValueError(f"{len(data)} dates pass radar quality screening")
    stack = np.asarray(data, dtype=np.float32)
    stable = np.isfinite(stack[:, :, 0]).all(axis=0)
    use_first = stable.argmax(axis=0)
    combined = np.full((len(data), len(pols), *dims), np.nan, dtype=np.float32)
    for i in range(stable.shape[0]):
        use = stable[i] & (use_first == i)
        combined[:, :, use] = stack[:, i, :, use].transpose(1, 2, 0)
    return combined, valid_dates, coverage


def persist(delta, n, threshold):
    terminal = delta[-n:]
    finite = np.isfinite(terminal).all(axis=0)
    return np.where(finite, np.all(terminal >= threshold, axis=0).astype(np.int8)
                    - np.all(terminal <= -threshold, axis=0).astype(np.int8), np.nan)


def local_optical(protocol, dates, dims, affine, regions, persistence, inputs, output):
    context_file = CACHE / "context.json"
    if not context_file.exists():
        return {"status": "unavailable", "scenes": []}, None
    inputs.append(verified(context_file, export.sha256(context_file)))
    context = read_json(context_file)
    anchors = [dates[protocol["baseline_count"] - 1], dates[-1]]
    scenes = [next((row for row in context["optical_scenes"] if row.get("radar_date") == anchor
                    and row["anchor"] == name and row["status"] == "selected"), None)
              for anchor, name in zip(anchors, ("baseline", "terminal"), strict=True)]
    if any(row is None for row in scenes):
        return {"status": "unavailable_at_retained_dates", "scenes": [v for v in scenes if v]}, None
    indices = []
    for row in scenes:
        folder = CACHE / row["folder"]
        for key in ("stack.tif", "scl.tif"):
            inputs.append(verified(folder / key, row["provenance"]["files"][key]))
        with rasterio.open(folder / "stack.tif") as source, rasterio.open(folder / "scl.tif") as mask:
            if mask.crs != source.crs or mask.transform != source.transform or mask.shape != source.shape:
                raise ValueError("Optical mask and reflectance use different grids")
            red, nir = source.read([list(BANDS).index(key) + 1 for key in ("red", "nir")])
            valid = np.isin(mask.read(1), SCL_CLEAR) & np.isfinite(red) & np.isfinite(nir) & (red >= 0) & (nir >= 0) & (red + nir > 0)
            ndvi = np.divide(nir - red, nir + red, out=np.zeros_like(red), where=valid)
            indices.append((ndvi, valid, source.transform, source.crs))
    first, last = indices
    if first[2:] != last[2:] or first[0].shape != last[0].shape:
        raise ValueError("Optical scenes have different grids")
    valid = first[1] & last[1]
    fraction = np.full(dims, np.nan, dtype=np.float32)
    delta = np.full_like(fraction, np.nan)
    options = {"src_transform": first[2], "src_crs": first[3], "dst_transform": affine,
               "dst_crs": f"EPSG:{EPSG}", "dst_nodata": np.nan, "resampling": Resampling.average}
    reproject(valid.astype(np.float32), fraction, **options)
    reproject(np.where(valid, last[0] - first[0], np.nan), delta, src_nodata=np.nan, **options)
    delta[(fraction < 0.999) | ~np.isfinite(fraction) | ~np.isfinite(persistence)] = np.nan
    report = []
    for key, region in regions.items():
        for category, target in (("persistent_vv", persistence != 0), ("other_vv", persistence == 0)):
            observed = delta[region & target & np.isfinite(delta)]
            report.append({"region": key, "category": category, "pixels": int(observed.size),
                           "median_ndvi_change": float(np.median(observed)) if observed.size else None})
    scenes = [{k: row[k] for k in ("scene", "date_utc", "radar_date", "distance_days", "clear_fraction")} for row in scenes]
    export.write_geotiff(output / "rasters/ndvi_delta.tif", delta, affine, EPSG)
    return {"status": "computed", "scenes": scenes, "summary": report}, delta


def rain_for(dates, days, inputs):
    source = CACHE / "rain.json"
    if not source.is_file():
        return {"status": "unavailable"}, dict.fromkeys(dates)
    inputs.append(verified(source, export.sha256(source)))
    saved = read_json(source)
    response = saved["response"]
    units = response["parameters"]["IMERG_PRECTOT"]["units"]
    if units.lower().replace(" ", "") not in ("mm/day", "mm/d"):
        raise ValueError(f"Unexpected precipitation units: {units}")
    values = response["properties"]["parameter"]["IMERG_PRECTOT"]
    results = {}
    for day in dates:
        parts = [values.get((date.fromisoformat(day) - timedelta(days=d)).strftime("%Y%m%d"))
                 for d in range(1, days + 1)]
        results[day] = round(sum(parts), 3) if all(v is not None and v >= 0 for v in parts) else None
    return {"status": "computed", "days": days, "units": units, "request": saved["request"],
            "source": response.get("header", {})}, results


def run(output, run_id):
    protocol = read_json(PROTOCOL)
    zones, projected, bounds, dims, affine = grid()
    selected = select(protocol, zones)
    sources = [PROTOCOL, CATALOGUE, OLD / "zones.geojson", OLD / "output/study.json"]
    inputs = [verified(path, export.sha256(path)) for path in sources]
    regions, exclusion = region_masks(projected, dims, affine, protocol["mining_buffer_m"], inputs, output)
    cube, dates, coverage = radar_cube(protocol, selected, bounds, dims, affine, regions, inputs)
    n, terminal = protocol["baseline_count"], protocol["terminal_count"]
    gaps = [(date.fromisoformat(b) - date.fromisoformat(a)).days for a, b in zip(dates[-terminal:-1], dates[-terminal + 1:])]
    if any(gap > protocol["maximum_terminal_gap_days"] for gap in gaps):
        raise ValueError(f"Terminal radar acquisitions too far apart: {gaps}")
    reference = np.median(cube[:n], axis=0)
    domain = regions["study"] | regions["control"]
    delta = np.where(domain, 10 * np.log10(cube / reference), np.nan)
    support = np.isfinite(delta[0, 0])
    layers, stats, time_series = [], [], []
    threshold = protocol["threshold_db"]

    def layer(id_, array, kind, pol=None, day=None):
        png = output / "layers" / f"{id_}.png"
        if kind == "persistence":
            display = export.png_categorical(png, array, affine, EPSG, COLORS)
        else:
            lo, hi, cmap = (-0.3, 0.3, "BrBG") if kind == "ndvi" else (
                (0, 1, "viridis") if kind == "support" else (-5, 5, "RdBu_r"))
            display = export.png_continuous(png, array, affine, EPSG, cmap, lo, hi)
        layers.append({"id": id_, "url": png.relative_to(output).as_posix(), "kind": kind,
                       "pol": pol, "date": day, **display})

    export.write_geotiff(output / "rasters/common_support.tif", np.where(domain, support.astype(np.float32), np.nan), affine, EPSG)
    layer("common_support", np.where(domain, support.astype(np.float32), np.nan), "support")
    rainfall, preceding = rain_for(dates, protocol["rain_days"], inputs)
    optical = None
    for i, pol in enumerate(protocol["polarizations"]):
        fixed = persist(delta[:, i], terminal, threshold)
        export.write_geotiff(output / f"rasters/{pol}_persistence.tif", fixed.astype(np.float32), affine, EPSG)
        export.write_geotiff(output / f"rasters/{pol}_time_series.tif", delta[:, i], affine, EPSG,
                             tags={"dates": ",".join(dates), "units": "dB", "reference": ",".join(dates[:n])})
        layer(f"{pol}_persistence", fixed, "persistence", pol)
        for bound in sorted([threshold, *protocol["sensitivity_thresholds_db"]]):
            state = fixed if bound == threshold else persist(delta[:, i], terminal, bound)
            for key, region in regions.items():
                valid = region & support
                total = int(valid.sum())
                flagged = int(np.count_nonzero(valid & (state != 0)))
                stats.append({"pol": pol, "threshold_db": bound, "region": key, "grid_cells": int(region.sum()),
                              "observed_cells": total, "observed_fraction": total / int(region.sum()),
                              "persistent_fraction": flagged / total if total else None,
                              "persistent_km2": flagged * PIXEL**2 / 1e6})
        for j, day in enumerate(dates):
            layer(f"{pol}_{day}", delta[j, i], "delta", pol, day)
            medians = {}
            for key, region in regions.items():
                measured = delta[j, i][region & support]
                medians[key] = float(np.median(measured)) if measured.size else None
            time_series.append({"pol": pol, "date": day, "phase": "reference" if j < n else "evaluation",
                                "rain_mm": preceding[day], "median_db": medians})
        if pol == "VV":
            optical, ndvi = local_optical(protocol, dates, dims, affine, regions, fixed, inputs, output)
            if ndvi is not None:
                layer("ndvi_delta", ndvi, "ndvi")
    export.write_csv(output / "statistics.csv", stats)
    export.write_csv(output / "time_series.csv", [{**{k: v for k, v in row.items() if k != "median_db"},
                                                   **row["median_db"]} for row in time_series])
    old = read_json(OLD / "output/study.json")
    # Stable computation outputs other than summary metadata and manifest are reproducible across run IDs.
    summary = {"schema_version": 1, "id": CASE.name, "run_id": run_id, "site": "Benguerir", "data_nature": "real",
               "dates": dates, "reference_dates": dates[:n], "terminal_dates": dates[-terminal:],
               "coverage": coverage, "threshold_db": threshold, "buffer_m": protocol["mining_buffer_m"],
               "threshold_sensitivity": stats, "series": time_series, "layers": layers,
               "centroid": list(zones["study"].centroid.coords[0]), "exclusion": exclusion,
               "optical": optical, "rain": rainfall,
               "nisar_context": {"run_id": old["run_id"], "status": "no_temporal_overlap",
                                 "first": min(w["before_date"] for w in old["windows"]),
                                 "last": max(w["after_date"] for w in old["windows"])},
               "radar": {k: protocol[k] for k in ("collection", "track", "platform", "product_version", "bursts", "polarizations")}}
    export.write_json(output / "summary.json", summary)
    export.write_json(output / "protocol.json", protocol)
    files = [{"path": p.relative_to(output).as_posix(), "sha256": export.sha256(p)}
             for p in sorted(output.rglob("*")) if p.is_file()]
    source_files = [Path(__file__), Path(__file__).with_name("fetch_public_pilot.py")]
    code_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    export.write_json(output / "manifest.json", {"run_id": run_id, "code_base_commit": code_commit,
                      "code_uncommitted": True, "code": [verified(p, export.sha256(p)) for p in source_files],
                      "protocol_sha256": export.sha256(PROTOCOL), "inputs": inputs, "outputs": files})
    for item in files:
        if export.sha256(output / item["path"]) != item["sha256"]:
            raise ValueError(f"Output hash changed: {item['path']}")
    print(json.dumps({"run_id": run_id, "dates": len(dates), "optical": optical["status"], "rain": rainfall["status"],
                      "inputs": len(inputs), "verified_outputs": len(files)}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Initially publish this pilot to the app")
    args = parser.parse_args()
    published = CASE / "output"
    if args.publish and published.exists():
        parser.error("The pilot already has a published result; calculate a separate run without --publish")
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    pending = CASE / "runs" / f"{run_id}.pending"
    pending.mkdir(parents=True)
    run(pending, run_id)
    destination = pending.with_name(run_id)
    pending.rename(destination)
    if args.publish:
        staging = CASE / f"output.{run_id}"
        shutil.copytree(destination, staging)
        staging.rename(published)


if __name__ == "__main__":
    main()

"""Map the six T154 summers on a single verified native-grid pixel support."""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import date, datetime, timezone
from html import escape
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

from matplotlib import colormaps
import numpy as np
from PIL import Image, ImageDraw
from pyproj import Transformer
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.windows import Window
from shapely.geometry import shape
from shapely.ops import transform, unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nasa_in_mining.mining import export  # noqa: E402

CASE = ROOT / "cases/benguerir-opera-history"
DOWNLOAD = ROOT / "docs/agent-history/20261119T011856Z-opera-download/download_manifest.json"
CACHE = ROOT / ".cache/opera-history-t154"
ZONES = ROOT / "cases/benguerir-public-pilot/output/zones.geojson"
POLARIZATIONS = ("VV", "VH")
REGIONS = ("study", "control", "control_screened")
ZONE_COLORS = {"study": "#202b37", "control": "#9d8106", "control_screened": "#00876b"}
PERSISTENCE_COLORS = {-1: "#2366b2", 0: "#e7eaed", 1: "#c2352b"}
SUPPORT_COLORS = {0: "#5f6470", 1: "#4fa46c"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def metadata(path):
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": export.sha256(path)}


def domain(spacing, epsg):
    features = {f["id"]: f for f in read_json(ZONES)["features"]}
    project = Transformer.from_crs(4326, epsg, always_xy=True).transform
    regions = {key: transform(project, shape(features[key]["geometry"])) for key in REGIONS}
    west, south, east, north = unary_union(list(regions.values())).bounds
    w, s, e, n = [rounder(v / spacing) * spacing for v, rounder in zip(
        (west, south, east, north), (math.floor, math.floor, math.ceil, math.ceil), strict=True)]
    dims, affine = ((n - s) // spacing, (e - w) // spacing), from_origin(w, n, spacing, spacing)
    masks = {k: geometry_mask([g], out_shape=dims, transform=affine, invert=True) for k, g in regions.items()}
    return features, regions, dims, affine, masks


def read_patch(path, dims, affine, epsg, spacing, fill):
    with rasterio.open(path) as ds:
        if ds.crs.to_epsg() != epsg or tuple(ds.transform)[:2] != (spacing, 0) or tuple(ds.transform)[3:5] != (0, -spacing):
            raise ValueError(f"Unexpected native grid: {path.name}")
        col, row = ~ds.transform * (affine.c, affine.f)
        c, r = round(col), round(row)
        if abs(col - c) > 1e-6 or abs(row - r) > 1e-6:
            raise ValueError(f"Source grid is not aligned: {path.name}")
        left, top = max(0, c), max(0, r)
        right, bottom = min(c + dims[1], ds.width), min(r + dims[0], ds.height)
        out = np.full(dims, fill, dtype=ds.dtypes[0])
        if left < right and top < bottom:
            out[top - r:bottom - r, left - c:right - c] = ds.read(
                1, window=Window(left, top, right - left, bottom - top), masked=True).filled(fill)
        return out


def load_stack(config, dims, affine, observed_domain):
    manifest = read_json(DOWNLOAD)
    if not manifest["status"] == "complete" or len(manifest["files"]) != 276:
        raise ValueError("Expected the verified historical download")
    entries, inputs = {}, []
    for item in manifest["files"]:
        granule = item["granule_id"]
        burst, day, layer = granule.split("_")[3], item["date"], item["layer"]
        path = CACHE / item["path"]
        key = (day, burst, layer)
        record = metadata(path)
        if key in entries or record["sha256"] != item["sha256"]:
            raise ValueError(f"Invalid source identity or hash: {path.name}")
        entries[key] = path
        inputs.append(record)
    dates = sorted({entry[0] for entry in entries})
    bursts = config["bursts"]
    if len(dates) != 46 or set(entries) != {(d, b, layer) for d in dates for b in bursts for layer in (*POLARIZATIONS, "mask")}:
        raise ValueError("The downloaded suite is incomplete")
    stack = np.full((len(dates), len(bursts), len(POLARIZATIONS), *dims), np.nan, dtype=np.float32)
    epsg, pixel = config["grid_epsg"], config["pixel_spacing_m"]
    for i, day in enumerate(dates):
        for j, burst in enumerate(bursts):
            mask = read_patch(entries[day, burst, "mask"], dims, affine, epsg, pixel, 255)
            values = np.stack([read_patch(entries[day, burst, pol], dims, affine, epsg, pixel, np.nan)
                               for pol in POLARIZATIONS])
            good = observed_domain & (mask == config["mask_code"]) & np.all(np.isfinite(values) & (values > 0), axis=0)
            stack[i, j] = np.where(good, values, np.nan)
    per_burst = np.isfinite(stack[:, :, 0])
    day_valid = per_burst.any(axis=1)
    stable = per_burst.all(axis=0)
    support = np.any(stable, axis=0)
    # Never switch burst between acquisition dates, including within overlap pixels.
    owner = np.argmax(stable, axis=0)
    sample = np.full((len(dates), len(POLARIZATIONS), *dims), np.nan, dtype=np.float32)
    for j in range(len(bursts)):
        use = support & (owner == j)
        sample[:, :, use] = stack[:, j][:, :, use]
    return sample, support, day_valid, dates, inputs


def db_ratio(later, earlier):
    return 10 * (np.log10(later) - np.log10(earlier))


def persistent(terminal_db, threshold, support):
    count_up = np.all(terminal_db >= threshold, axis=0)
    count_down = np.all(terminal_db <= -threshold, axis=0)
    return np.where(support, count_up.astype("int8") - count_down.astype("int8"), np.nan).astype("float32")


def outlines(regions, shape_yx, affine):
    y, x = shape_yx
    image = Image.new("RGBA", (x, y))
    draw = ImageDraw.Draw(image)
    inv = ~affine
    for key in ("control", "control_screened", "study"):
        geom = regions[key]
        polygons = [geom] if geom.geom_type == "Polygon" else geom.geoms
        for poly in polygons:
            rings = [poly.exterior, *poly.interiors]
            for ring in rings:
                points = [inv * (x, y) for x, y in ring.coords]
                draw.line(points, fill=ZONE_COLORS[key], width=2)
    return image


def display_png(path, values, border, colors=None, scale=None):
    valid = np.isfinite(values)
    if colors is not None:
        rgba = np.zeros((*values.shape, 4), np.uint8)
        from PIL import ImageColor
        for k, color in colors.items():
            rgba[values == k] = (*ImageColor.getrgb(color), 255)
    else:
        name, lo, hi = scale
        normalized = np.clip((np.nan_to_num(values, nan=lo) - lo) / (hi - lo), 0, 1)
        rgba = colormaps[name](normalized, bytes=True)
        rgba[..., 3] = np.where(valid, 255, 0)
    image = Image.fromarray(rgba)
    image.alpha_composite(border)
    image.save(path, optimize=True)


def html_atlas(output, layers, years, results, run_id):
    template = (CASE / "atlas_template.html").read_text(encoding="utf-8")
    payload = json.dumps({"layers": layers, "years": years, "results": results}, ensure_ascii=False).replace("<", "\\u003c")
    html = template.replace("__ATLAS_DATA__", payload).replace("__RUN_ID__", escape(run_id), 1)
    (output / "index.html").write_text(html, encoding="utf-8", newline="\n")


def run(output, config, run_id):
    epsg, pixel = config["grid_epsg"], config["pixel_spacing_m"]
    features, polygons, dims, affine, zones = domain(pixel, epsg)
    analysis_zone = zones["study"] | zones["control"]
    cube, support, day_valid, dates, inputs = load_stack(config, dims, affine, analysis_zone)
    for key in REGIONS:
        if not (zones[key] & support).any():
            raise ValueError(f"No common sample in {key}")
    export.write_json(output / "zones.geojson", {"type": "FeatureCollection", "features": [features[k] for k in REGIONS]})
    shutil.copyfile(CASE / "protocol.json", output / "protocol.json")
    (output / "maps").mkdir()
    border = outlines(polygons, dims, affine)
    layers, stats, summers, monthly, states = [], [], {}, {}, defaultdict(list)
    support_fraction = {key: float(support[mask].mean()) for key, mask in zones.items()}
    n = config["endpoint_date_count"]
    threshold = config["main_threshold_db"]

    def save(identifier, values, kind, title, legend, pol=None, year=None, scale=None, colors=None, units=None):
        png = f"maps/{identifier}.png"
        tif = f"rasters/{identifier}.tif"
        export.write_geotiff(output / tif, values.astype("float32"), affine, epsg,
                             tags={"units": units, "description": title, "cell_spacing_m": pixel, "protocol": config["version"]})
        display_png(output / png, values, border, colors, scale)
        layers.append({"id": identifier, "kind": kind, "title": title, "png": png, "tif": tif,
                       "polarization": pol, "year": year, "legend": legend})

    db_legend = {"label": "Variation en dB", "colors": [colormaps["RdBu_r"](v, bytes=True)[:3] for v in (0.0, 0.5, 1.0)],
                 "ticks": ["−5", "0", "+5"]}
    # Convert numpy RGB values for strict JSON serialization.
    db_legend["colors"] = ["#%02x%02x%02x" % tuple(map(int, c)) for c in db_legend["colors"]]
    support_legend = {"label": "Support commun", "classes": [[c, l] for c, l in zip(
        SUPPORT_COLORS.values(), ("Hors support commun", "Valide sur 46 dates"), strict=True)]}
    save("common_support", np.where(analysis_zone, support, np.nan), "support", "Support commun des 46 acquisitions",
         support_legend, colors=SUPPORT_COLORS, units="binary")
    for year in config["period"]:
        ix = [i for i, day in enumerate(dates) if day[:4] == str(year)]
        selected = [dates[i] for i in ix]
        summer = cube[ix]
        stamp = [date.fromisoformat(day) for day in selected]
        if len(ix) < 2 * n or {d.month for d in stamp} != set(config["season_months"]):
            raise ValueError(f"Incomplete date set for {year}")
        if any((b - a).days != config["terminal_spacing_days"] for a, b in zip(stamp, stamp[1:])):
            raise ValueError(f"Uneven cadence for {year}")
        summers[str(year)] = {"dates": selected, "early": selected[:n], "late": selected[-n:], "role": config["roles"][str(year)]}
        counts = day_valid[ix].sum(axis=0)
        count_legend = {"label": "Dates valides sur " + str(len(ix)), "colors": ["#440154", "#21918c", "#fde725"],
                        "ticks": ["0", "", str(len(ix))]}
        save(f"{year}_quality", np.where(analysis_zone, counts, np.nan), "quality",
             f"Été {year} · Nombre de dates valides", count_legend, year=year, scale=("viridis", 0, len(ix)), units="count")
        early, late = np.median(summer[:n], axis=0), np.median(summer[-n:], axis=0)
        month = [np.median(summer[[i for i, d in enumerate(stamp) if d.month == m]], axis=0)
                 for m in config["season_months"]]
        monthly[year] = np.median(np.stack(month), axis=0)
        for j, pol in enumerate(POLARIZATIONS):
            change = db_ratio(late[j], early[j])
            terminal_db = db_ratio(summer[-n:, j], early[j])
            state = persistent(terminal_db, threshold, support)
            states[pol].append(state)
            save(f"{year}_{pol}_delta", change, "delta", f"Été {year} · Variation {pol}", db_legend,
                 pol, year, scale=("RdBu_r", -5, 5), units="dB")
            cat_legend = {"label": f"Variation de même signe aux trois dates terminales (≥ {threshold:g} dB)",
                          "classes": [[color, text] for color, text in zip(PERSISTENCE_COLORS.values(),
                                       ("Baisse persistante", "Autre évolution observée", "Hausse persistante"), strict=True)]}
            save(f"{year}_{pol}_persistence", state, "persistence", f"Été {year} · Persistance {pol}", cat_legend,
                 pol, year, colors=PERSISTENCE_COLORS, units="signed_class")
            for t in config["sensitivity_thresholds_db"]:
                classified = state if t == threshold else persistent(terminal_db, t, support)
                for key, region in zones.items():
                    good = region & support
                    valid = int(good.sum())
                    up = int((good & (classified == 1)).sum())
                    down = int((good & (classified == -1)).sum())
                    stats.append({"year": year, "polarization": pol, "threshold_db": t, "region": key,
                                  "valid_cells": valid, "median_delta_db": float(np.median(change[good])),
                                  "up_cells": up, "down_cells": down, "persistent_fraction": (up + down) / valid,
                                  "persistent_km2": (up + down) * pixel**2 / 1e6})
    begin, end = config["period"][0], config["period"][-1]
    whole_period = db_ratio(monthly[end], monthly[begin])
    maximum = len(config["period"])
    recurrence_legend = {"label": f"Nombre d’étés au seuil de {threshold:g} dB", "colors": ["#440154", "#21918c", "#fde725"],
                         "ticks": ["0", "", str(maximum)]}
    interannual = []
    for j, pol in enumerate(POLARIZATIONS):
        save(f"{end}_{begin}_{pol}_delta", whole_period[j], "interannual",
             f"Écart {end} − {begin} · {pol}", db_legend, pol, scale=("RdBu_r", -5, 5), units="dB")
        for key, region in zones.items():
            interannual.append({"polarization": pol, "region": key, "median_delta_db": float(np.median(whole_period[j][region & support]))})
        for name, sign, label in (("up", 1, "hausses"), ("down", -1, "baisses")):
            recurrence = np.count_nonzero(np.array(states[pol]) == sign, axis=0)
            save(f"{pol}_recurrence_{name}", np.where(support, recurrence, np.nan), "recurrence",
                 f"Récurrence des {label} · {pol}", recurrence_legend, pol, scale=("viridis", 0, maximum), units="count")
    coverage = [{"date": day, **{key: float(day_valid[i][region].mean()) for key, region in zones.items()}}
                for i, day in enumerate(dates)]
    export.write_csv(output / "statistics.csv", stats)
    export.write_csv(output / "coverage.csv", coverage)
    export.write_csv(output / "interannual.csv", interannual)
    export.write_json(output / "summary.json", {"run_id": run_id, "data_nature": "real", "dates": dates, "summers": summers,
                      "common_support_fraction": support_fraction, "statistics": stats, "interannual": interannual, "layers": layers})
    main_rows = [r for r in stats if r["threshold_db"] == threshold]
    html_atlas(output, layers, summers, main_rows, run_id)
    outputs = [{"path": p.relative_to(output).as_posix(), "sha256": export.sha256(p)}
               for p in sorted(output.rglob("*")) if p.is_file()]
    code = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    export.write_json(output / "manifest.json", {"run_id": run_id, "code_base_commit": code, "code_uncommitted": True,
                      "code": [metadata(Path(__file__)), metadata(ROOT / "src/nasa_in_mining/mining/export.py")],
                      "protocol_sha256": export.sha256(CASE / "protocol.json"),
                      "inputs": [metadata(p) for p in (DOWNLOAD, ZONES, CASE / "atlas_template.html", CASE / "protocol.json")] + inputs,
                      "outputs": outputs})
    print(json.dumps({"run": run_id, "dates": len(dates), "maps": len(layers), "outputs": len(outputs), "support": support_fraction}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    published = CASE / "output"
    if args.publish and published.exists():
        parser.error("A published atlas already exists")
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = CASE / "runs" / f"{run_id}.pending"
    folder.mkdir(parents=True)
    run(folder, read_json(CASE / "protocol.json"), run_id)
    final = folder.with_suffix("")
    folder.rename(final)
    if args.publish:
        staging = CASE / ("output." + run_id)
        shutil.copytree(final, staging)
        staging.rename(published)


if __name__ == "__main__":
    main()

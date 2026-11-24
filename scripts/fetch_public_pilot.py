"""Cache authentic OPERA crops and public optical/precipitation context for the pilot."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import gzip
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.windows import Window
import requests
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform, unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nasa_in_mining.access import sentinel2  # noqa: E402
from nasa_in_mining.access.remote import session  # noqa: E402
from nasa_in_mining.mining.export import sha256, write_geotiff, write_json  # noqa: E402

CASE = ROOT / "cases/benguerir-public-pilot"
OLD = ROOT / "cases/benguerir-surface-study"
CACHE = ROOT / ".cache/public-pilot"
CATALOGUE = ROOT / "docs/research/2026-11-18-public-data/catalogue_responses/opera_2025.json.gz"
PROTOCOL = CASE / "protocol.json"
PATTERN = re.compile(r"OPERA_L2_RTC-S1_(T\d+-\d+-IW\d)_(\d{8}T\d{6}Z)_(\d{8}T\d{6}Z)_(S1[A-D])_30_v([\d.]+)")
EPSG = 32629
PIXEL = 30
POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
MAX_ASSET_BYTES = 12 * 1024 * 1024


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def grid():
    zones = {f["id"]: shape(f["geometry"]) for f in read_json(OLD / "zones.geojson")["features"]}
    project = Transformer.from_crs(4326, EPSG, always_xy=True).transform
    projected = {key: transform(project, geom) for key, geom in zones.items()}
    aoi = unary_union([projected["study"], projected["control"]])
    x0, y0, x1, y1 = aoi.bounds
    bounds = tuple(rounder(v / PIXEL) * PIXEL for v, rounder in zip(
        (x0, y0, x1, y1), (math.floor, math.floor, math.ceil, math.ceil)))
    rows, cols = (bounds[3] - bounds[1]) // PIXEL, (bounds[2] - bounds[0]) // PIXEL
    affine = from_origin(bounds[0], bounds[3], PIXEL, PIXEL)
    return zones, projected, bounds, (rows, cols), affine


def select(protocol, zones):
    aoi = zones["study"].union(zones["control"])
    date_bursts = {}
    for item in json.loads(gzip.decompress(CATALOGUE.read_bytes())):
        match = PATTERN.fullmatch(item["title"])
        if not match:
            continue
        burst, stamp, generated, platform, version = match.groups()
        day = f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}"
        if (burst not in protocol["bursts"] or not burst.startswith(protocol["track"] + "-")
                or platform != protocol["platform"] or version != protocol["product_version"]
                or not protocol["period"][0] <= day <= protocol["period"][1]
                or generated[:8] > protocol["latest_product_generation_day"].replace("-", "")):
            continue
        assets = {}
        for asset in [*protocol["polarizations"], "mask"]:
            for link in item["links"]:
                url = urlsplit(link["href"])
                if (url.scheme == "https" and url.netloc == "cumulus.asf.earthdatacloud.nasa.gov"
                        and not url.query and not url.fragment and url.path.endswith(f"/{item['title']}_{asset}.tif")):
                    assets[asset] = link["href"]
                    break
        if len(assets) != len(protocol["polarizations"]) + 1:
            continue
        previous = date_bursts.setdefault(day, {}).get(burst)
        if not previous or generated > previous["generation_utc"]:
            polygons = []
            for poly in item["polygons"]:
                rings = []
                for ring in poly:
                    coords = list(map(float, ring.split()))
                    rings.append(list(zip(coords[1::2], coords[::2])))
                polygons.append(shape({"type": "Polygon", "coordinates": rings}))
            date_bursts[day][burst] = {
                "burst": burst, "granule_id": item["title"], "cmr_id": item["id"],
                "time_utc": item["time_start"], "generation_utc": generated, "assets": assets,
                "footprint": unary_union(polygons),
            }
    output = []
    for day, by_burst in sorted(date_bursts.items()):
        if set(by_burst) != set(protocol["bursts"]):
            continue
        records = [by_burst[burst] for burst in protocol["bursts"]]
        footprint = unary_union([record.pop("footprint") for record in records])
        coverage = footprint.intersection(aoi).area / aoi.area
        if coverage >= 0.99:
            output.append({"date": day, "footprint_coverage": coverage, "bursts": records})
    if len(output) < protocol["minimum_dates"]:
        raise RuntimeError(f"Only {len(output)} dates satisfy catalogue selection")
    return output


def crop(url, path, bounds, dims, affine, mask, offline):
    if path.is_file() and path.with_suffix(".json").is_file():
        record = read_json(path.with_suffix(".json"))
        if record["url"] == url and record["sha256"] == sha256(path) and record["bounds"] == list(bounds):
            return record
    if offline:
        raise FileNotFoundError(f"Missing verified crop {path.name}")
    fill = 255 if mask else np.nan
    array = np.full(dims, fill, dtype=np.uint8 if mask else np.float32)
    # The Python GDAL opener could not reuse the Earthdata range stream reliably on Windows.
    # Fetch the small single-layer burst TIFF with a strict per-file cap; retain only the crop.
    body = bytearray()
    with session(auth=True) as client, client.get(url, stream=True, timeout=(12, 45)) as response:
        response.raise_for_status()
        if response.status_code != 200 or int(response.headers.get("Content-Length", "0")) > MAX_ASSET_BYTES:
            raise ValueError("Unexpected source response or asset size")
        for chunk in response.iter_content(128 * 1024):
            body.extend(chunk)
            if len(body) > MAX_ASSET_BYTES:
                raise ValueError("RTC asset exceeds the download cap")
    with rasterio.MemoryFile(bytes(body)) as mem, mem.open() as ds:
        if ds.crs.to_epsg() != EPSG or ds.transform.a != PIXEL or ds.transform.e != -PIXEL or ds.transform.b or ds.transform.d:
            raise ValueError("Unexpected RTC native grid")
        col, row = ~ds.transform * (bounds[0], bounds[3])
        c, r = round(col), round(row)
        if abs(col - c) > 1e-6 or abs(row - r) > 1e-6:
            raise ValueError("RTC source does not align with the pilot's 30 m grid")
        left, right = max(c, 0), min(c + dims[1], ds.width)
        top, bottom = max(r, 0), min(r + dims[0], ds.height)
        if right > left and bottom > top:
            source = ds.read(1, window=Window(left, top, right - left, bottom - top), masked=True)
            array[top - r:bottom - r, left - c:right - c] = source.filled(fill)
    write_geotiff(path, array, affine, EPSG, nodata=fill)
    record = {"url": url, "bounds": list(bounds), "sha256": sha256(path), "bytes_transferred": len(body),
              "source_bytes": len(body), "bytes_crop": path.stat().st_size}
    write_json(path.with_suffix(".json"), record)
    return record


def fetch_radar(args):
    protocol = read_json(PROTOCOL)
    zones, _, bounds, dims, affine = grid()
    selected = select(protocol, zones)
    CACHE.mkdir(parents=True, exist_ok=True)
    write_json(CACHE / "selection.json", {"protocol_sha256": sha256(PROTOCOL), "catalogue_sha256": sha256(CATALOGUE),
                                        "bounds_utm": bounds, "shape": dims, "dates": selected})
    days = selected[:1] if args.probe else selected
    work = [(burst, key, url) for day in days for burst in day["bursts"] for key, url in burst["assets"].items()]

    def worker(task):
        burst, key, url = task
        title = burst["granule_id"]
        path = CACHE / "radar" / f"{title}_{key}.tif"
        try:
            saved = crop(url, path, bounds, dims, affine, key == "mask", args.offline)
            return {"title": title, "layer": key, "status": "ok", **saved}
        except Exception as exc:
            # Transport/GDAL exceptions may include temporary signed URLs. Log only the class.
            return {"title": title, "layer": key, "status": "error", "error_type": type(exc).__name__}

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = []
        for result in pool.map(worker, work):
            results.append(result)
            print(json.dumps({k: v for k, v in result.items() if k not in ("url", "bounds")}), flush=True)
    print(f"Verified {sum(r['status'] == 'ok' for r in results)}/{len(results)} crops across {len(days)} dates")
    return any(r["status"] != "ok" for r in results)


def fetch_context():
    protocol = read_json(PROTOCOL)
    zones, projected, bounds, dims, affine = grid()
    center = zones["study"].centroid
    aoi = zones["study"].union(zones["control"])
    dates = select(protocol, zones)
    start, stop = [date.fromisoformat(dates[i]["date"]) for i in (0, -1)]
    params = {"parameters": "IMERG_PRECTOT", "community": "AG", "latitude": round(center.y, 4),
              "longitude": round(center.x, 4), "time-standard": "UTC", "format": "JSON",
              "start": (start - timedelta(days=protocol["rain_days"])).strftime("%Y%m%d"), "end": stop.strftime("%Y%m%d")}
    context = {}
    try:
        response = requests.get(POWER_URL, params=params, timeout=(10, 40))
        response.raise_for_status()
        rain = response.json()
        values = rain["properties"]["parameter"]["IMERG_PRECTOT"]
        if not any(v >= 0 for v in values.values()):
            raise ValueError("No measured precipitation")
        write_json(CACHE / "rain.json", {"endpoint": POWER_URL, "request": params, "response": rain})
        context.update(rain_status="ok", daily_values=len(values))
    except Exception as exc:
        context.update(rain_status="error", rain_error_type=type(exc).__name__)
    # Search across eligible fallback anchors, should radar coverage reject some endpoint dates.
    radius = timedelta(days=protocol["optical_max_distance_days"])
    context_rows = []
    keep_masks = {name: geometry_mask([projected[name]], dims, affine, invert=True) for name in ("study", "control")}
    for name, candidates in (("baseline", dates[protocol["baseline_count"] - 1:protocol["baseline_count"] + 1]),
                             ("terminal", dates[-2:])):
        days = [date.fromisoformat(d["date"]) for d in candidates]
        try:
            items, _ = sentinel2.search(aoi.bounds, f"{min(days) - radius}T00:00:00Z",
                                         f"{max(days) + radius}T23:59:59Z")
        except Exception as exc:
            context_rows.append({"anchor": name, "status": "catalogue_error", "error_type": type(exc).__name__})
            continue
        for day in days:
            ordered = sorted(items, key=lambda i: (abs((date.fromisoformat(i["properties"]["datetime"][:10]) - day).days), i["id"]))
            for item in ordered:
                item_day = date.fromisoformat(item["properties"]["datetime"][:10])
                delta = abs((item_day - day).days)
                if delta > radius.days:
                    break
                footprint = shape(item["geometry"])
                row = {"anchor": name, "radar_date": str(day), "scene": item["id"], "date_utc": item["properties"]["datetime"],
                       "distance_days": delta}
                if footprint.intersection(aoi).area / aoi.area < 0.99:
                    context_rows.append({**row, "status": "footprint"})
                    continue
                try:
                    # Optical input resolution 20 m. Snap on its own 20 m grid before sampling later.
                    optical_bounds = tuple(rounder(v / 20) * 20 for v, rounder in zip(
                        bounds, (math.floor, math.floor, math.ceil, math.ceil)))
                    metadata = sentinel2.read_item(item, optical_bounds, EPSG, CACHE / "optical", res=20)
                    folder = CACHE / "optical" / item["id"]
                    scl_file = next(folder.glob("*scl*.tif"))
                    with rasterio.open(scl_file) as ds:
                        scl = ds.read(1)
                        clear = np.isin(scl, sentinel2.SCL_CLEAR)
                        fractions = {}
                        for key in keep_masks:
                            region = geometry_mask([projected[key]], scl.shape, ds.transform, invert=True)
                            fractions[key] = float(np.mean(clear[region]))
                    status = "selected" if min(fractions.values()) >= protocol["optical_min_coverage"] else "low_clear_fraction"
                    context_rows.append({**row, "status": status, "clear_fraction": fractions,
                                         "folder": folder.relative_to(CACHE).as_posix(), "provenance": metadata})
                    if status == "selected":
                        break
                except Exception as exc:
                    context_rows.append({**row, "status": "read_error", "error_type": type(exc).__name__})
    context["optical_scenes"] = context_rows
    write_json(CACHE / "context.json", context)
    print(json.dumps({k: v for k, v in context.items() if k != "optical_scenes"}))
    for row in context_rows:
        print(json.dumps({k: v for k, v in row.items() if k != "provenance"}), flush=True)
    return context["rain_status"] != "ok" or not all(
        any(r["anchor"] == a and r["status"] == "selected" for r in context_rows) for a in ("baseline", "terminal"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["radar", "context"])
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=6)
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    return fetch_radar(args) if args.task == "radar" else fetch_context()


if __name__ == "__main__":
    raise SystemExit(main())

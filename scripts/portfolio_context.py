"""Seasonal optical and daily rain context for the desktop portfolio, with offline replay."""
import argparse
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import rasterio
import requests
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from rasterio.windows import Window

from nasa_in_mining.access import sentinel2

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "cases/benguerir-opera-history"
ATLAS = CASE / "output"
CACHE = ROOT / ".cache/portfolio-benguerir"
OUT = ATLAS / "portfolio"
POWER = "https://power.larc.nasa.gov/api/temporal/daily/point"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")


def save_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def cached_response(path, offline, request):
    if path.exists():
        return read_json(path)
    if offline:
        raise FileNotFoundError(path)
    response = request()
    response.raise_for_status()
    value = response.json()
    save_json(path, value)
    return value


def rainfall(days, offline):
    start = min(days) - timedelta(days=7)
    params = dict(parameters="IMERG_PRECTOT", community="AG", latitude=32.2583,
                  longitude=-7.8236, format="JSON", start=start.strftime("%Y%m%d"),
                  end=max(days).strftime("%Y%m%d"))
    params["time-standard"] = "UTC"
    path = CACHE / f"power-{start.year}.json"
    value = cached_response(path, offline, lambda: requests.get(POWER, params=params, timeout=45))
    if value["parameters"]["IMERG_PRECTOT"]["units"].lower() != "mm/day":
        raise ValueError("Unité de précipitation inattendue")
    daily = value["properties"]["parameter"]["IMERG_PRECTOT"]
    rows = []
    for day in days:
        row = {"date": str(day)}
        for count in (3, 7):
            vals = [daily.get((day - timedelta(days=i)).strftime("%Y%m%d")) for i in range(1, count+1)]
            valid = [v for v in vals if v is not None and v >= 0]
            row[f"jours_valides_{count}"] = len(valid)
            row[f"pluie_{count}j_mm"] = round(sum(valid), 3) if len(valid) == count else None
        rows.append(row)
    return rows


def scene(anchor, offline):
    path = CACHE / f"catalogue-{anchor}.json"
    if path.exists():
        return read_json(path)
    if offline:
        raise FileNotFoundError(path)
    pinned = OUT / "scenes.json"
    if pinned.is_file():
        selected = next((s for s in read_json(pinned) if s["anchor"] == str(anchor)), None)
        if selected:
            response = requests.get("https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a/items/" + selected["id"], timeout=45)
            response.raise_for_status()
            item = response.json()
            if item["id"] != selected["id"] or any(item["assets"][k]["href"] != u for k,u in selected["assets"].items()):
                raise ValueError("Les sources de la scène publiée ont changé")
            save_json(path, item)
            return item
    start, end = anchor - timedelta(days=5), anchor + timedelta(days=5)
    items, _ = sentinel2.search((-7.83, 32.25, -7.82, 32.26), f"{start}T00:00:00Z",
                                f"{end}T23:59:59Z", tile="29SPR")
    items.sort(key=lambda i: (abs((date.fromisoformat(i["properties"]["datetime"][:10])-anchor).days),
                              i["properties"]["eo:cloud_cover"], i["id"]))
    item = items[0] if items else None
    save_json(path, item)
    return item


def ndvi(item, radar, offline):
    """Read the native optical samples underneath the 30 m radar cell centres."""
    props = item["properties"]
    if float(props["s2:processing_baseline"]) >= 4 and not props.get("earthsearch:boa_offset_applied"):
        raise ValueError("Décalage radiométrique à vérifier pour " + item["id"])
    path = CACHE / (item["id"] + "-ndvi.npz")
    key = list(radar.transform) + list(radar.shape)
    if path.exists():
        with np.load(path) as cached:
            if np.array_equal(cached["grid"], key):
                return cached["ndvi"]
    if offline:
        raise FileNotFoundError(path)
    x = radar.transform.c + (np.arange(radar.width) + 0.5) * radar.transform.a
    y = radar.transform.f + (np.arange(radar.height) + 0.5) * radar.transform.e
    bands = {}
    with rasterio.Env(**sentinel2.GDAL_ENV, GDAL_HTTP_CONNECTTIMEOUT="10", GDAL_HTTP_TIMEOUT="45"):
        for name in ("scl", "red", "nir"):
            with rasterio.open(item["assets"][name]["href"]) as ds:
                if ds.crs != radar.crs or ds.transform.b or ds.transform.d:
                    raise ValueError("Grille optique incompatible")
                col = np.floor((x-ds.transform.c)/ds.transform.a).astype(int)
                row = np.floor((y-ds.transform.f)/ds.transform.e).astype(int)
                window = Window(col.min(), row.min(), col.max()-col.min()+1, row.max()-row.min()+1)
                data = ds.read(1, window=window, boundless=True, fill_value=0)
                bands[name] = data[np.ix_(row-row.min(), col-col.min())].astype("float32")
    r, n = bands["red"], bands["nir"]
    valid = np.isin(bands["scl"], sentinel2.SCL_CLEAR) & (r > 0) & (n > 0)
    result = np.divide(n-r, n+r, where=valid, out=np.full(r.shape, np.nan, np.float32))
    np.savez_compressed(path, ndvi=result, grid=key)
    return result


def optical(days, offline):
    year = days[0].year
    anchors = [days[1], days[-2]]
    items = [scene(anchor, offline) for anchor in anchors]
    geom = next(f["geometry"] for f in read_json(ATLAS / "zones.geojson")["features"] if f["id"] == "study")
    with rasterio.open(ATLAS / "rasters" / f"{year}_VV_persistence.tif") as radar:
        region = geometry_mask([transform_geom("EPSG:4326", radar.crs, geom)], radar.shape, radar.transform, invert=True)
        state = radar.read(1, masked=True).filled(np.nan)
        delta = np.full(radar.shape, np.nan)
        if all(items):
            early, late = [ndvi(i, radar, offline) for i in items]
            delta = abs(late-early)
    rows = []
    for flag, condition in (("persistantes", abs(state) == 1), ("autres", state == 0)):
        group = region & condition
        observed = delta[group & np.isfinite(delta)]
        rows.append(dict(annee=year, groupe_vv=flag, cellules=int(group.sum()), observables=len(observed),
                         mediane_abs_delta_ndvi=float(np.median(observed)) if len(observed) else None,
                         ancre_debut=str(anchors[0]), scene_debut=items[0]["id"] if items[0] else "",
                         ancre_fin=str(anchors[1]), scene_fin=items[1]["id"] if items[1] else ""))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["optique", "pluie"])
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    dates = [date.fromisoformat(d) for d in read_json(ATLAS / "summary.json")["dates"]]
    groups = [[d for d in dates if d.year == year] for year in sorted({d.year for d in dates})]
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    compute = optical if args.source == "optique" else rainfall
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = [row for result in pool.map(lambda g: compute(g, args.offline), groups) for row in result]
    save_csv(OUT / f"{args.source}.csv", rows)
    print(args.source, len(rows), hashlib.sha256((OUT / f"{args.source}.csv").read_bytes()).hexdigest())


if __name__ == "__main__":
    main()

"""Select and cache the native Sentinel-2 windows used by the optical atlas."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import bounds
from rasterio.warp import transform_geom
from rasterio.windows import from_bounds
from nasa_in_mining.access import sentinel2

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "cases/benguerir-optique"
CACHE = ROOT / ".cache/benguerir-optique"
HISTORY = ROOT / "cases/benguerir-opera-history/output"
BANDS = ("blue", "green", "red", "nir", "swir16", "swir22", "scl")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def geometry():
    features = load(HISTORY / "zones.geojson")["features"]
    zones = {f["id"]: transform_geom(4326, 32629, f["geometry"]) for f in features
             if f["id"] in ("study", "control_screened")}
    boxes = [bounds(g) for g in zones.values()]
    extent = tuple(fn(b[i] for b in boxes) for i, fn in enumerate((min,min,max,max)))
    return zones, tuple(fn(v/20)*20 for v,fn in zip(extent,(math.floor,math.floor,math.ceil,math.ceil)))


def select(protocol):
    rows = []
    for year in protocol["years"]:
        items, _ = sentinel2.search((-7.83,32.25,-7.82,32.26),f"{year}-06-01T00:00:00Z",
                                    f"{year}-08-31T23:59:59Z",tile=protocol["tile"])
        for suffix in [*protocol["anchors"],protocol["check_anchor"]]:
            anchor = date.fromisoformat(f"{year}-{suffix}")
            candidates = []
            for item in items:
                props = item["properties"]
                day = date.fromisoformat(props["datetime"][:10])
                baseline = float(props["s2:processing_baseline"])
                offset = props.get("earthsearch:boa_offset_applied")
                if (props["platform"] == protocol["platform"] and abs((day-anchor).days) <= protocol["radius_days"]
                        and (baseline < 4 or offset is True)):
                    candidates.append((props["eo:cloud_cover"],abs((day-anchor).days),-baseline,item["id"],item))
            if not candidates:
                raise ValueError(f"Aucune acquisition admissible pour {anchor}")
            cloud, _, _, _, item = min(candidates, key=lambda c:c[:4])
            props = item["properties"]
            rows.append(dict(year=year, anchor=str(anchor),role="verification" if suffix==protocol["check_anchor"] else "composite",
                             id=item["id"],date=props["datetime"][:10],cloud_pct=cloud,baseline=props["s2:processing_baseline"],
                             offset_applied=props.get("earthsearch:boa_offset_applied"),
                             urls={k:item["assets"][k]["href"] for k in BANDS}))
    if len({r["date"] for r in rows}) != len(rows):
        raise ValueError("Les acquisitions de vérification doivent être distinctes")
    return rows


def collect(row, extent, offline):
    path = CACHE / (row["id"]+".npz")
    key = {"scene":row["id"], "urls":row["urls"], "extent":list(extent)}
    record = path.with_suffix(".json")
    if record.exists() and path.exists():
        meta = load(record)
        if meta["key"] == key and meta["sha256"] == sha(path):
            return meta["sha256"]
    if offline:
        raise ValueError("Recadrage manquant ou modifié : "+row["id"])
    arrays = {}
    with rasterio.Env(**sentinel2.GDAL_ENV, GDAL_HTTP_CONNECTTIMEOUT="15", GDAL_HTTP_TIMEOUT="60"):
        for name in BANDS:
            res = 10 if name in ("red","green","blue","nir") else 20
            with rasterio.open(row["urls"][name]) as ds:
                window = from_bounds(*extent, ds.transform)
                offsets = np.array([window.col_off, window.row_off, window.width, window.height])
                if ds.crs.to_epsg()!=32629 or ds.res!=(res,res) or not np.allclose(offsets, offsets.round(), rtol=0, atol=1e-6):
                    raise ValueError("Grille native incompatible pour "+name)
                data = ds.read(1, window=window.round_offsets().round_lengths(), masked=True, boundless=True)
                arrays[name] = data.filled(0)
    tmp = path.with_suffix(".partial.npz")
    np.savez_compressed(tmp, **arrays)
    tmp.replace(path)
    fingerprint = sha(path)
    save(record, {"key":key, "sha256":fingerprint})
    return fingerprint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline",action="store_true")
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    protocol = load(CASE/"protocole.json")
    selection_path = CASE/"scenes.json"
    rows = load(selection_path) if selection_path.exists() else []
    missing = [year for year in protocol["years"] if not any(r["year"] == year for r in rows)]
    if missing:
        if args.offline:
            raise ValueError(f"Sélection absente pour {missing}")
        rows.extend(select({**protocol, "years": missing}))
        rows.sort(key=lambda row: row["year"])
        pending = selection_path.with_suffix(".pending.json")
        save(pending, rows)
        pending.replace(selection_path)
    _, extent = geometry()
    with ThreadPoolExecutor(max_workers=3) as pool:
        for row, fingerprint in zip(rows, pool.map(lambda r:collect(r,extent,args.offline),rows)):
            print(row["id"], row["role"], fingerprint[:12], flush=True)


if __name__ == "__main__":
    main()

"""Recount areas and check optical spectra at deterministic native sample locations."""
import csv
import hashlib
import json
from pathlib import Path
import warnings

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "cases/benguerir-opera-history/output"
OUT = BASE / "optique"

def load(p):
    return json.loads(p.read_text(encoding="utf-8"))

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

manifest = load(OUT/"manifest.json")
for key, folder in (("inputs",ROOT),("outputs",OUT)):
    for name, expected in manifest[key].items():
        assert digest(folder/name) == expected, name

with rasterio.open(OUT/"distance-2021-2025.tif") as ds:
    affine, shape = ds.transform, ds.shape
    assert ds.crs.to_epsg()==32629 and ds.res==(20,20)
zones = {f["id"]:geometry_mask([transform_geom(4326,32629,f["geometry"])],shape,affine,invert=True)
         for f in load(BASE/"zones.geojson")["features"] if f["id"] in ("study","control_screened")}
with (OUT/"surfaces.csv").open(encoding="utf-8") as f:
    table = list(csv.DictReader(f))
assert len(table)==30
rng = np.random.default_rng(6603)
idx = np.concatenate([rng.choice(np.flatnonzero(mask),size=256,replace=False) for mask in zones.values()])
r,c = np.unravel_index(idx,shape)
spectra, checks = {}, {}
for scene in load(OUT/"scenes.json"):
    path = ROOT/".cache/benguerir-optique"/(scene["id"]+".npz")
    assert digest(path)==manifest["crops"][scene["id"]]
    with np.load(path) as raw:
        vals = []
        for name in ("red","nir","swir16","swir22"):
            source = raw[name]
            if name in ("red","nir"):
                patch = np.stack([source[r*2+i,c*2+j] for i in range(2) for j in range(2)]).astype(float)
                band = patch.mean(axis=0)
                band[patch.min(axis=0)==0] = np.nan
            else:
                band = source[r,c].astype(float)
                band[band==0] = np.nan
            vals.append(band)
        arr = np.stack(vals)/10000
        arr[:,~np.isin(raw["scl"][r,c],(4,5,6)) | ~np.all(np.isfinite(arr),axis=0)] = np.nan
    if scene["role"] == "verification":
        checks[scene["year"]] = arr
    else:
        spectra.setdefault(scene["year"],[]).append(arr)
annual = {}
for year, arr in spectra.items():
    available = np.isfinite(np.array(arr)[:,0]).sum(axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        image = np.nanmedian(arr,axis=0)
    image[:,available<2]=np.nan
    with rasterio.open(OUT/f"observations-{year}.tif") as ds:
        assert np.array_equal(ds.read(1)[r,c],available)
    annual[year]=image
for pair in sorted({row["pair"] for row in table}):
    a,b=map(int,pair.split("-"))
    delta=annual[b]-annual[a]
    sample_distance=np.sqrt(np.sum(delta**2,axis=0)/4)
    with rasterio.open(OUT/f"distance-{pair}.tif") as ds:
        layer=ds.read(1)
        np.testing.assert_allclose(layer[r,c],sample_distance,atol=2e-7,equal_nan=True)
    for row in [row for row in table if row["pair"]==pair]:
        mask=zones[row["zone"]]
        count=int((np.isfinite(layer)&mask).sum())
        flags=int(((layer>=float(row["threshold"]))&mask).sum())
        assert count==int(row["common_cells"]) and flags==int(row["changed_cells"])
        assert np.isclose(float(row["changed_ha"]),flags*.04)
        assert 0<=int(row["repeated_cells"])<=int(row["checkable_changed_cells"])<=flags
print(manifest["run_id"], len(manifest["outputs"]), "outputs; 20 source crops; 30 area rows; 2560 pixel-pair distances checked")

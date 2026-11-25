"""Independent recount of classes and interpolation of 512 native ASTER pixel pairs."""
import hashlib
import json
from pathlib import Path
import numpy as np
import rasterio

root = Path(__file__).resolve().parents[3]
base = root/"cases/benguerir-opera-history/output"
inventory = json.loads((base/"relief-inventaire.json").read_text(encoding="utf-8"))
assert len(inventory)==11
for entry in inventory:
    path=root/".cache/aster-benguerir"/entry["source"]
    assert hashlib.sha256(path.read_bytes()).hexdigest()==entry["sha256"]
for directory in ["relief","relief-paire"]:
    out=base/directory
    summary=json.loads((out/"resume.json").read_text(encoding="utf-8"))
    assert summary["volume_m3"] is None
    for name,fingerprint in summary["products"].items():
        assert hashlib.sha256((out/name).read_bytes()).hexdigest()==fingerprint
    if directory=="relief":
        with rasterio.open(out/"qualite.tif") as ds:
            assert set(np.unique(ds.read(1)))=={0,1}
        continue
    with rasterio.open(out/"classes.tif") as ds:
        classes=ds.read(1)
        assert ds.crs.to_epsg()==32629 and ds.res==(30,30)
    with rasterio.open(out/"difference.tif") as ds:
        delta=ds.read(1,masked=True)
        tr=ds.transform
    valid=~np.ma.getmaskarray(delta)
    assert not np.any(valid!=(classes>1))
    q=summary["pairs"]["lod_m"]
    assert np.array_equal(classes[valid],np.where(delta[valid]<-q,4,np.where(delta[valid]>q,5,2)))
    for key,area in summary["classes_ha"].items():
        assert np.isclose(area,(classes==int(key)).sum()*.09)
    rr,cc=np.unravel_index(np.random.default_rng(2074).choice(np.flatnonzero(valid),512,replace=False),classes.shape)
    values=[]
    for concept,fit in zip(summary["concepts"],summary["registration"]):
        selected=next(r for r in inventory if r["concept"]==concept)
        with rasterio.open(root/".cache/aster-benguerir"/selected["source"]) as ds:
            x,y=tr*(cc+.5-fit["dx"],rr+.5-fit["dy"])
            c,r=(~ds.transform)*(x,y)
            c,r=c-.5,r-.5
            ci,ri=np.floor(c).astype(int),np.floor(r).astype(int)
            fx,fy=c-ci,r-ri
            a=ds.read(1)
            bilinear=(1-fy)*((1-fx)*a[ri,ci]+fx*a[ri,ci+1])+fy*((1-fx)*a[ri+1,ci]+fx*a[ri+1,ci+1])
            values.append(bilinear-fit["offset_m"])
    np.testing.assert_allclose(values[1]-values[0]-summary["pairs"]["fit_bias_m"],delta[rr,cc],atol=.002,rtol=0)
print("11 sources, 7 produits cartographiques, classes et surfaces, 512 différences natives contrôlées.")

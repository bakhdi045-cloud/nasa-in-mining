"""Inventory the native elevation support of every 2018 and 2025 NASA record."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.mask import mask
from rasterio.warp import transform_geom
from scipy.ndimage import binary_erosion
from scipy.stats import spearmanr

import run_aster_benguerir as relief
from fetch_aster_benguerir import SCENES

def screen():
    cfg = relief.read_json(relief.PROTOCOL)
    catalogue = relief.ROOT / "docs/agent-history/20261125T102746Z-geologie-volumes/catalogue.json"
    records = json.loads(catalogue.read_text(encoding="utf-8-sig"))["records"]
    features = {f["id"]:transform_geom("EPSG:4326",relief.CRS,f["geometry"]) for f in relief.read_json(relief.HISTORY/"zones.geojson")["features"]}
    reference = relief.INPUTS/"copernicus_dem_glo30_crop.tif"
    wc = relief.INPUTS/"worldcover2020_v100_crop.tif"
    optical = relief.HISTORY/"optique/distance-2018-2025.tif"
    fits = []
    for r in records:
        if not r["acquired"].startswith(("2018","2025")):
            continue
        label = next((k for k,id_ in SCENES.items() if id_ == r["id"]),r["id"])
        meta = relief.read_json(relief.CACHE/(label+".json"))
        path = relief.CACHE/(r["product"]+".tif")
        expected = next(a["Checksum"] for a in meta["DataGranule"]["ArchiveAndDistributionInformation"] if a["Name"] == path.name)
        assert hashlib.new(expected["Algorithm"].lower().replace("-",""),path.read_bytes()).hexdigest().lower()==expected["Value"].lower()
        attrs = {a["Name"]:a["Values"][0] for a in meta["AdditionalAttributes"]}
        bg = float(attrs["BackgroundValue"])
        with rasterio.open(path) as ds:
            assert ds.crs.to_string()==relief.CRS and ds.res==(30,30)
            raw, _ = mask(ds,[features["study"]],crop=True,filled=False)
            vals = raw.compressed()
            # Denominator includes mine cells outside a partial raster.
            from rasterio.features import geometry_mask, bounds
            from rasterio.windows import from_bounds, Window
            bxs = [bounds(features[k]) for k in ("study","control_screened")]
            box = [op(b[i] for b in bxs) for i,op in enumerate((min,min,max,max))]
            win = from_bounds(*box,ds.transform)
            x,y = int(np.floor(win.col_off))-5,int(np.floor(win.row_off))-5
            w,h=int(np.ceil(win.col_off+win.width))-x+5,int(np.ceil(win.row_off+win.height))-y+5
            t = ds.window_transform(Window(x,y,w,h))
        shape = h,w
        mine,control=[geometry_mask([features[k]],shape,t,invert=True) for k in ("study","control_screened")]
        cov = float(np.count_nonzero(np.isfinite(vals) & (vals!=bg))/mine.sum())
        z=relief.read_grid(path,shape,t,background=bg)
        ref=relief.read_grid(reference,shape,t)
        stable=control & np.isin(relief.read_grid(wc,shape,t,categorical=True),cfg["stable_worldcover"])
        stable &= relief.read_grid(optical,shape,t)<cfg["optical_stable_max"]
        rr,cc=np.indices(shape)
        bx=np.floor((t.c+(cc+.5)*t.a)/cfg["block_m"]).astype(int)
        by=np.floor((t.f+(rr+.5)*t.e)/cfg["block_m"]).astype(int)
        fit=stable & ((bx+2*by)%3==0) & np.isfinite(ref)
        radius=cfg["shift_radius_cells"]
        fit &= binary_erosion(np.isfinite(z),structure=np.ones((2*radius+1,2*radius+1),bool))
        info=dict(concept=r["id"], date=r["acquired"][:10], source=path.name,sha256=relief.sha(path),
                  footprint_pct=r["approximate_footprint_pct"],native_coverage=cov,fit_cells=int(fit.sum()))
        if fit.sum()>=30:
            aligned,f=relief.fit_scene(z,ref,fit,fit,radius)
            correlation=float(spearmanr(aligned[fit],ref[fit]).statistic)
            info.update(fit_rank=correlation if np.isfinite(correlation) else None,boundary=f["boundary"],
                        fit_error_m=f["fit_median_absolute_error_m"], dx=f["dx"],dy=f["dy"])
        info["candidate"]=bool(cov>=cfg["min_common_fraction"] and info.get("fit_rank") is not None and
                               info["fit_rank"]>=cfg["min_control_correlation"] and not info["boundary"])
        fits.append(info)
    return fits

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output",required=True,type=Path)
    out=ap.parse_args().output
    out.write_text(json.dumps(screen(),indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")

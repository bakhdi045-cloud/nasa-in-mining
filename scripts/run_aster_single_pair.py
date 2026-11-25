"""Map the single candidate pair selected by the endpoint inventory; no replicated volume."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from scipy.ndimage import binary_erosion
import run_aster_benguerir as a

def main(out, inventory):
    cfg=a.read_json(a.PROTOCOL)
    candidates=[r for r in a.read_json(inventory) if r["candidate"]]
    if len(candidates)!=2 or [r["date"] for r in candidates]!=["2018-02-20","2025-03-16"]:
        raise ValueError("La paire issue de l’inventaire a changé")
    src=a.HISTORY/"relief/qualite.tif"
    with rasterio.open(src) as ds:
        shape,t=ds.shape,ds.transform
    zones=a.read_json(a.HISTORY/"zones.geojson")["features"]
    masks={f["id"]:geometry_mask([transform_geom("EPSG:4326",a.CRS,f["geometry"])],shape,t,invert=True) for f in zones}
    mine=masks["study"]
    dem=a.INPUTS/"copernicus_dem_glo30_crop.tif"
    cover=a.INPUTS/"worldcover2020_v100_crop.tif"
    optical=a.HISTORY/"optique/distance-2018-2025.tif"
    ref=a.read_grid(dem,shape,t)
    stable=masks["control_screened"] & ~mine & np.isfinite(ref)
    stable &= np.isin(a.read_grid(cover,shape,t,categorical=True),cfg["stable_worldcover"])
    stable &= a.read_grid(optical,shape,t)<cfg["optical_stable_max"]
    radius=cfg["shift_radius_cells"]
    surfaces=[]
    for r in candidates:
        path=a.CACHE/r["source"]
        if a.sha(path)!=r["sha256"]: raise ValueError("Empreinte ASTER modifiée")
        z=a.read_grid(path,shape,t,background=-9999)
        stable &= binary_erosion(np.isfinite(z),structure=np.ones((2*radius+1,2*radius+1)))
        surfaces.append(z)
    rr,cc=np.indices(shape)
    bx=np.floor((t.c+(cc+.5)*t.a)/cfg["block_m"]).astype(int)
    by=np.floor((t.f+(rr+.5)*t.e)/cfg["block_m"]).astype(int)
    blocks=bx+100000*by
    ids,counts=np.unique(blocks[stable],return_counts=True)
    stable &= np.isin(blocks,ids[counts>=cfg["min_control_pixels_per_block"]])
    groups=[stable & ((bx+2*by)%3==i) for i in range(3)]
    fitted=[a.fit_scene(z,ref,groups[0],groups[2],radius) for z in surfaces]
    dz,stats=a.pair_stats(fitted[0][0],fitted[1][0],groups,blocks,cfg)
    valid=mine & np.isfinite(dz)
    threshold=stats["lod_m"]
    status=np.select([~mine,~valid,dz < -threshold,dz > threshold],[0,1,4,5],default=2).astype("uint8")
    out.mkdir(parents=True,exist_ok=True)
    a.geotiff(out/"difference.tif",np.where(valid,dz,-9999).astype("float32"),t,-9999,"Différence relative exploratoire (m)")
    a.geotiff(out/"classes.tif",status,t,0,"1 absent, 2 sous le seuil, 4 baisse apparente, 5 hausse apparente")
    # Crop the preview to the mine; GeoTIFFs retain the common analysis grid.
    r,c=np.nonzero(mine)
    Image.fromarray(np.array(a.COLORS,np.uint8)[status[r.min():r.max()+1,c.min():c.max()+1]]).save(out/"carte.png")
    summary=dict(status="exploratory_single_pair",volume_m3=None,dates=[r["date"] for r in candidates],
                 concepts=[r["concept"] for r in candidates],registration=[f[1] for f in fitted],
                 block_counts=[len(np.unique(blocks[g])) for g in groups],pairs=stats,
                 study_ha=round(mine.sum()*.09,2),observable_ha=round(valid.sum()*.09,2),
                 classes_ha={str(i):round((status==i).sum()*.09,2) for i in (1,2,4,5)},
                 inputs={p.name:a.sha(p) for p in (inventory,src,a.PROTOCOL,Path(__file__),Path(a.__file__),dem,cover,optical,a.HISTORY/"zones.geojson")},
                 products={n:a.sha(out/n) for n in ("difference.tif","classes.tif","carte.png")})
    import hashlib
    summary["run_id"]="ASTER-PAIR-"+hashlib.sha256(json.dumps(summary,sort_keys=True,allow_nan=False).encode()).hexdigest()[:16]
    (out/"resume.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
    print(summary["run_id"],summary["classes_ha"],stats)
if __name__=="__main__":
    import shutil
    from uuid import uuid4
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=a.HISTORY/"relief-paire")
    parser.add_argument("--inventory",type=Path,default=a.HISTORY/"relief-inventaire.json")
    args=parser.parse_args()
    target=args.output.resolve()
    stage=target.with_name(".aster-paire-"+uuid4().hex)
    try:
        main(stage,args.inventory)
        if not target.exists(): stage.rename(target)
        elif {p.name:a.sha(p) for p in stage.iterdir()}!={p.name:a.sha(p) for p in target.iterdir()}:
            raise ValueError("Comparaison différente, utiliser --output")
    finally:
        if stage.exists(): shutil.rmtree(stage)

"""Build the summer optical study from checksummed native Sentinel-2 crops."""
import argparse
import json
from pathlib import Path
import shutil
from uuid import uuid4
import warnings

import numpy as np
from PIL import Image, ImageDraw
from rasterio.features import geometry_mask
from rasterio.transform import from_origin

import fetch_optical_atlas as source
from nasa_in_mining.mining.export import write_csv, write_geotiff

OUT = source.HISTORY / "optique"
COLORS = np.array([[231,234,231,255],[186,75,20,255],[112,123,130,255],[0,0,0,0]], np.uint8)


def masked_median(stack):
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="All-NaN slice encountered")
        return np.nanmedian(stack, axis=0)


def read_scene(row, config):
    path = source.CACHE / (row["id"]+".npz")
    with np.load(path, allow_pickle=False) as raw:
        clear = np.isin(raw["scl"], config["valid_scl"])
        h, w = clear.shape
        spectra = []
        for name in config["bands"]:
            data = raw[name]
            if data.shape == (2*h, 2*w):
                fine = data.reshape(h,2,w,2)
                clear &= np.min(fine, axis=(1,3)) > 0
                data = fine.mean(axis=(1,3),dtype="float32")
            clear &= data > 0
            spectra.append(data.astype("float32")/10000)
        spectrum = np.stack(spectra)
        spectrum[:,~clear] = np.nan
        if row["role"] == "verification":
            return spectrum, None
        rgb = np.stack([raw[n] for n in ("red","green","blue")]).astype("float32")
        fine_clear = np.repeat(np.repeat(np.isin(raw["scl"],config["valid_scl"]),2,0),2,1)
        rgb[:,~(fine_clear & np.all(rgb>0,axis=0))] = np.nan
    return spectrum, rgb


def annual(rows, config, out, transform):
    summer, channels = [], []
    for row in rows:
        data, rgb = read_scene(row, config)
        if row["role"] == "verification":
            independent = data
        else:
            summer.append(data)
            channels.append(rgb)
    n = np.isfinite(np.stack([a[0] for a in summer])).sum(0).astype("uint8")
    year = rows[0]["year"]
    write_geotiff(out/f"observations-{year}.tif", n, transform, 32629)
    composite = masked_median(summer)
    composite[:, n<config["min_clear_dates"]] = np.nan
    # Count on the native RGB grid, using all three colour bands jointly.
    rgb_count = sum(np.isfinite(rgb[0]).astype("uint8") for rgb in channels)
    image = np.full((*rgb_count.shape,4),255,np.uint8)
    for j in range(3):
        channel = masked_median([rgb[j] for rgb in channels])
        # Identical display stretch for all dates; science uses linear reflectance.
        normal = np.clip(np.nan_to_num(channel)/4000,0,1)
        image[:,:,j] = np.round(255*np.sqrt(normal)).astype("uint8")
    image[:,:,3] = (rgb_count>=config["min_clear_dates"])*255
    Image.fromarray(image).save(out/f"ete-{year}.png")
    return composite, independent


def outline(zones, transform, shape, out):
    img = Image.new("RGBA",(shape[1]*2,shape[0]*2))
    draw = ImageDraw.Draw(img)
    for zone,color in (("control_screened","#88d1e2"),("study","#efc34f")):
        g = zones[zone]
        polygons = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for polygon in polygons:
            for ring in polygon:
                pix = [(round(2*(x-transform.c)/20), round(2*(transform.f-y)/20)) for x,y in ring]
                draw.line(pix,fill=color,width=3)
    img.save(out/"contours.png")


def compare(a,b,annual_data,regions,config,transform,out):
    diff = annual_data[b][0] - annual_data[a][0]
    check_diff = annual_data[b][1] - annual_data[a][1]
    def rms(d):
        return np.sqrt(np.mean(d*d,axis=0))
    distance, check = rms(diff), rms(check_diff)
    common = np.isfinite(distance)
    checked = common & np.isfinite(check)
    same_direction = np.sum(diff*check_diff,axis=0)>0
    domain = np.logical_or.reduce(list(regions.values()))
    pair = f"{a}-{b}"
    write_geotiff(out/f"distance-{pair}.tif",np.where(domain,distance,np.nan),transform,32629,
                  tags={"quantity":"RMS difference in surface reflectance","bands":",".join(config["bands"])})
    flag = distance >= config["main_threshold"]
    classes = np.select([~domain,~common,flag],[3,2,1],default=0).astype("uint8")
    Image.fromarray(COLORS[classes]).save(out/f"changement-{pair}.png")
    Image.fromarray(COLORS[np.select([~domain,~common],[3,2],default=0)]).save(out/f"support-{pair}.png")
    rows = []
    for threshold in config["thresholds"]:
        flagged = distance >= threshold
        repeat = checked & (check>=threshold) & same_direction & flagged
        for zone, mask in regions.items():
            visible = int((mask & common).sum())
            changed = int((mask & flagged).sum())
            rows.append(dict(pair=pair,zone=zone,threshold=threshold,region_cells=int(mask.sum()),
                             common_cells=visible,changed_cells=changed,common_ha=round(visible*.04,2),
                             changed_ha=round(changed*.04,2),changed_pct=100*changed/visible if visible else None,
                             checkable_changed_cells=int((checked & flagged & mask).sum()),
                             repeated_cells=int((repeat & mask).sum())))
    return rows


def build(out):
    config = source.load(source.CASE/"protocole.json")
    scenes = source.load(source.CASE/"scenes.json")
    zones, extent = source.geometry()
    transform = from_origin(extent[0],extent[3],20,20)
    shape = ((extent[3]-extent[1])//20,(extent[2]-extent[0])//20)
    masks = {k:geometry_mask([g],shape,transform,invert=True) for k,g in zones.items()}
    if (masks["study"] & masks["control_screened"]).any():
        raise ValueError("Chevauchement entre emprise et témoin")
    sources = {row["id"]: source.collect(row,extent,offline=True) for row in scenes}
    data = {}
    years = config["years"]
    for year in years:
        rows = [r for r in scenes if r["year"] == year]
        if sorted(r["role"] for r in rows)!=["composite"]*3+["verification"] or len({r["date"] for r in rows})!=4:
            raise ValueError("Sélection annuelle incomplète")
        data[year] = annual(rows,config,out,transform)
    outline(zones,transform,shape,out)
    stats = []
    pairs = [(years[0], years[-1]), *map(tuple, config.get("additional_pairs", [])), *zip(years, years[1:])]
    for a,b in dict.fromkeys(pairs):
        stats.extend(compare(a,b,data,masks,config,transform,out))
    write_csv(out/"surfaces.csv",stats)
    summary = {"years":years,"threshold":config["main_threshold"],"dates":scenes,
               "primary":[r for r in stats if r["threshold"]==config["main_threshold"]],
               "grid":{"crs":"EPSG:32629","bounds":extent,"shape":shape,"resolution":20}}
    source.save(out/"resume.json",summary)
    shutil.copyfile(source.CASE/"protocole.json",out/"protocole.json")
    shutil.copyfile(source.CASE/"scenes.json",out/"scenes.json")
    template = source.CASE/"comparateur.html"
    (out/"index.html").write_text(template.read_text(encoding="utf-8").replace("__STUDY_JSON__",json.dumps(summary,ensure_ascii=False).replace("<","\\u003c")),encoding="utf-8",newline="\n")
    files = {p.name:source.sha(p) for p in sorted(out.iterdir())}
    inputs = {p.relative_to(source.ROOT).as_posix():source.sha(p) for p in
              [source.CASE/"protocole.json",source.CASE/"scenes.json",source.HISTORY/"zones.geojson",
               Path(__file__).resolve(),Path(source.__file__),template]}
    import hashlib
    run_id = "S2-" + hashlib.sha256(json.dumps([inputs,sources,files],sort_keys=True).encode()).hexdigest()[:16]
    source.save(out/"manifest.json",dict(run_id=run_id,inputs=inputs,crops=sources,outputs=files))
    print(run_id,len(files),"sorties",flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUT)
    target = parser.parse_args().output.resolve()
    stage = target.with_name(".optique-"+uuid4().hex+".pending")
    stage.mkdir(parents=True)
    try:
        build(stage)
        if target.exists():
            if {p.name:source.sha(p) for p in target.iterdir()} != {p.name:source.sha(p) for p in stage.iterdir()}:
                raise ValueError("Sortie existante différente. Comparer dans un répertoire distinct avec --output.")
        else:
            stage.rename(target)
    finally:
        if stage.exists():
            for artifact in stage.iterdir():
                artifact.unlink()
            stage.rmdir()


if __name__=="__main__":
    main()

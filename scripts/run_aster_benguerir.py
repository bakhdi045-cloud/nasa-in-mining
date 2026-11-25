"""Compare four relative ASTER DEMs on the published Benguerir research boundary."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
import rasterio
from rasterio.features import geometry_mask, bounds
from rasterio.windows import Window, from_bounds
from rasterio.warp import reproject, Resampling, transform_geom
from scipy.ndimage import binary_erosion, shift
from scipy.stats import spearmanr

from fetch_aster_benguerir import ROOT, CACHE, SCENES

HISTORY = ROOT / "cases/benguerir-opera-history/output"
INPUTS = ROOT / "cases/benguerir-opera-robustness/inputs"
PROTOCOL = ROOT / "cases/benguerir-aster/protocole.json"
CRS = "EPSG:32629"
COLORS = [(0,0,0,0), (100,112,122,255), (230,233,228,255), (175,146,194,255),
          (177,79,24,255), (18,120,141,255)]

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_grid(path, shape, transform, *, background=None, categorical=False):
    with rasterio.open(path) as ds:
        arr = ds.read(1, masked=True).astype("float32").filled(np.nan)
        if background is not None:
            valid = binary_erosion(np.isfinite(arr) & (arr != background), iterations=1)
            arr[~valid] = np.nan
        out = np.full(shape, np.nan, dtype="float32")
        reproject(arr, out, src_transform=ds.transform, src_crs=ds.crs, src_nodata=np.nan,
                  dst_transform=transform, dst_crs=CRS, dst_nodata=np.nan,
                  resampling=Resampling.nearest if categorical else Resampling.bilinear)
    return out

def geotiff(path, data, transform, nodata, description):
    with rasterio.open(path, "w", driver="GTiff", height=data.shape[0], width=data.shape[1],
                       count=1, dtype=data.dtype, crs=CRS, transform=transform,
                       compress="deflate", nodata=nodata) as ds:
        ds.write(data, 1)
        ds.set_band_description(1, description)

def fit_scene(source, reference, calibration, evaluation, radius):
    common = calibration & np.isfinite(reference) & binary_erosion(np.isfinite(source),
                     structure=np.ones((2*radius+1, 2*radius+1), bool))
    rr, cc = np.nonzero(common)
    if len(rr) < 30:
        raise ValueError("Support de calage insuffisant")
    candidates = []
    for dy in range(-radius, radius+1):
        for dx in range(-radius, radius+1):
            error = source[rr-dy,cc-dx] - reference[rr,cc]
            bias = float(np.median(error))
            candidates.append((float(np.median(np.abs(error-bias))), dy*dy+dx*dx, dy, dx, bias))
    score, _, dy, dx, bias = min(candidates)
    moved = shift(source, (dy,dx), order=0, mode="constant", cval=np.nan, prefilter=False)-bias
    valid = evaluation & np.isfinite(reference) & np.isfinite(moved)
    corr = float(spearmanr(reference[valid],moved[valid]).statistic) if valid.sum() > 2 else np.nan
    return moved, dict(dy=dy, dx=dx, offset_m=bias, fit_median_absolute_error_m=score,
                       test_rank_correlation=corr if np.isfinite(corr) else None, fit_cells=len(rr),
                       boundary=bool(max(abs(dx),abs(dy)) == radius))

def pair_stats(a, b, groups, blocks, cfg):
    diff = b-a
    bias = float(np.nanmedian(diff[groups[0]]))
    diff -= bias
    tune = diff[groups[1] & np.isfinite(diff)]
    hold = groups[2] & np.isfinite(diff)
    if not len(tune) or not hold.any():
        raise ValueError("Témoin insuffisant pour mesurer l’erreur verticale")
    lod = float(np.quantile(np.abs(tune),cfg["lod_quantile"]))
    residuals = [float(np.median(diff[hold & (blocks == block)])) for block in np.unique(blocks[hold])]
    return diff, dict(fit_bias_m=bias, lod_m=lod, test_cells=int(hold.sum()), test_bias_m=float(np.median(diff[hold])),
                      test_fraction_above=float(np.mean(np.abs(diff[hold]) > lod)),
                      test_block_median_abs_q95_m=float(np.quantile(np.abs(residuals),0.95)))

def build(out):
    cfg = read_json(PROTOCOL)
    zones_file = HISTORY / "zones.geojson"
    features = {f["id"]:transform_geom("EPSG:4326",CRS,f["geometry"]) for f in read_json(zones_file)["features"]}
    boxes = [bounds(features[k]) for k in ("study","control_screened")]
    box = [op(b[i] for b in boxes) for i,op in enumerate((min,min,max,max))]
    metadata = {k:read_json(CACHE/f"{k}.json") for k in SCENES}
    paths = {k:CACHE/(m["GranuleUR"] if m["GranuleUR"].endswith(".tif") else m["GranuleUR"]+".tif") for k,m in metadata.items()}
    with rasterio.open(paths["2018"]) as ds:
        if ds.crs.to_string()!=CRS or ds.res!=(cfg["cell_m"],cfg["cell_m"]):
            raise ValueError("Grille ASTER inattendue")
        w = from_bounds(*box,ds.transform)
        left,top = np.floor([w.col_off,w.row_off]).astype(int)-6
        right,bottom = np.ceil([w.col_off+w.width,w.row_off+w.height]).astype(int)+6
        transform = ds.window_transform(Window(left,top,right-left,bottom-top))
        shape = (bottom-top,right-left)
    study, control = [geometry_mask([features[k]],shape,transform,invert=True) for k in ("study","control_screened")]
    dem = INPUTS/"copernicus_dem_glo30_crop.tif"
    wc = INPUTS/"worldcover2020_v100_crop.tif"
    optical = HISTORY/"optique/distance-2018-2025.tif"
    ref = read_grid(dem,shape,transform)
    stable = control & ~study & np.isin(read_grid(wc,shape,transform,categorical=True),cfg["stable_worldcover"])
    stable &= read_grid(optical,shape,transform) < cfg["optical_stable_max"]
    row,col = np.indices(shape)
    bx = np.floor((transform.c+(col+.5)*transform.a)/cfg["block_m"]).astype(int)
    by = np.floor((transform.f+(row+.5)*transform.e)/cfg["block_m"]).astype(int)
    blocks = bx + 100000*by
    scenes, sources = {}, {}
    for key,path in paths.items():
        meta = metadata[key]
        attrs = {x["Name"]:x["Values"][0] for x in meta["AdditionalAttributes"]}
        if attrs["DEMType"] != "Relative" or attrs["OutputCellSpacing"] != "30m":
            raise ValueError("Type ou support ASTER incompatible")
        archive = next(a for a in meta["DataGranule"]["ArchiveAndDistributionInformation"] if a["Name"]==path.name)
        checksum = archive["Checksum"]
        if hashlib.new(checksum["Algorithm"].lower().replace("-",""), path.read_bytes()).hexdigest().lower()!=checksum["Value"].lower():
            raise ValueError("Source ASTER modifiée")
        scenes[key] = read_grid(path,shape,transform,background=float(attrs["BackgroundValue"]))
        sources[key] = dict(concept=SCENES[key],name=path.name,sha256=sha(path),dem_type=attrs["DEMType"],
                            acquired=meta["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"] if "RangeDateTime" in meta["TemporalExtent"] else meta["TemporalExtent"]["SingleDateTime"])
    radius = cfg["shift_radius_cells"]
    stable &= np.isfinite(ref)
    for arr in scenes.values():
        stable &= binary_erosion(np.isfinite(arr), structure=np.ones((2*radius+1,2*radius+1)))
    ids, n = np.unique(blocks[stable],return_counts=True)
    stable &= np.isin(blocks, ids[n>=cfg["min_control_pixels_per_block"]])
    groups = [stable & ((bx+2*by)%3==i) for i in range(3)]
    group_sizes = [len(np.unique(blocks[g])) for g in groups]
    aligned, fits = {}, {}
    for key,arr in scenes.items():
        aligned[key],fits[key] = fit_scene(arr,ref,groups[0],groups[2],radius)
    differences, tests = {}, {}
    for kind in ("main","check"):
        a,b = cfg[kind]
        differences[kind],tests[kind] = pair_stats(aligned[a],aligned[b],groups,blocks,cfg)
    main, check = differences["main"], differences["check"]
    observable = study & np.isfinite(main) & np.isfinite(check)
    t,u = tests["main"]["lod_m"],tests["check"]["lod_m"]
    negative = observable & (main < -t) & (check < -u)
    positive = observable & (main > t) & (check > u)
    one = observable & ((np.abs(main)>t)|(np.abs(check)>u))
    status = np.select([~study,~observable,negative,positive,one],[0,1,4,5,3],default=2).astype("uint8")
    coverage = float(observable.sum()/study.sum())
    problems = []
    if min(group_sizes)<cfg["min_blocks_per_group"]: problems.append("Nombre de blocs témoins insuffisant")
    if coverage<cfg["min_common_fraction"]: problems.append("Couverture commune insuffisante")
    for k,fit in fits.items():
        if fit["boundary"]: problems.append(f"Calage horizontal en limite de recherche ({k})")
        if fit["test_rank_correlation"] is None or fit["test_rank_correlation"] < cfg["min_control_correlation"]:
            problems.append(f"Accord topographique insuffisant ({k})")
    for k,test in tests.items():
        if test["test_fraction_above"]>cfg["max_test_false_fraction"]:
            problems.append(f"Excès de faux signaux dans les témoins ({k})")
    ha = cfg["cell_m"]**2/10000
    volume = None
    if not problems:
        volume = {}
        for name,mask in (("cut",negative),("fill",positive)):
            volume[name] = {k:round(float(np.sum(np.abs(v[mask]),dtype=np.float64))*cfg["cell_m"]**2) for k,v in differences.items()}
    for k,v in differences.items():
        geotiff(out/f"difference-{k}.tif",np.where(study & np.isfinite(v),v,-9999).astype("float32"),transform,-9999,"Variation de surface relative en mètres")
    geotiff(out/"qualite.tif",status,transform,0,"1 absent, 2 sous les seuils, 3 discordant, 4 baisse concordante, 5 hausse concordante")
    Image.fromarray(np.array(COLORS,np.uint8)[status]).save(out/"carte.png")
    deps = [PROTOCOL,Path(__file__).resolve(), zones_file, dem, wc, optical]
    summary = dict(protocol=cfg["version"],sources=sources,inputs={p.relative_to(ROOT).as_posix():sha(p) for p in deps},
                   groups_blocks=group_sizes,groups_cells=[int(g.sum()) for g in groups],registration=fits,
                   pairs=tests,coverage=coverage,study_ha=round(study.sum()*ha,2),observable_ha=round(observable.sum()*ha,2),
                   classes_ha={str(i):round(np.sum(status==i)*ha,2) for i in range(1,6)},problems=problems,volume_m3=volume,
                   products={p.name:sha(p) for p in sorted(out.iterdir())})
    summary["run_id"]="ASTER-"+hashlib.sha256(json.dumps(summary,sort_keys=True,allow_nan=False).encode()).hexdigest()[:16]
    (out/"resume.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
    print(summary["run_id"],"volume_m3",volume,"motifs",problems)

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=HISTORY/"relief")
    target=parser.parse_args().output.resolve()
    target.parent.mkdir(parents=True,exist_ok=True)
    from uuid import uuid4
    import shutil
    stage=target.with_name(".aster-"+uuid4().hex)
    stage.mkdir()
    try:
        build(stage)
        if target.exists():
            if {p.name:sha(p) for p in target.iterdir()} != {p.name:sha(p) for p in stage.iterdir()}:
                raise ValueError("Publication différente : utiliser --output pour comparer les versions")
        else:
            stage.rename(target)
    finally:
        if stage.exists(): shutil.rmtree(stage)

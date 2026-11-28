"""Benguerir surface monitoring: yearly land-cover maps of the mine from Sentinel-2 summer composites by a random forest.

Protocol: cases/benguerir-suivi-surfaces/protocole.json (1.0.0) and amendement-1.0.1.json, fixed before labels and
computation; amendement-1.0.3.json adds the summers 2015–2017 (Planetary Computer scenes, scenes-anciennes.json, fetched by
scripts/fetch_suivi_etes_anciens.py) and the 2018 catalogue bridge, with the same model. Labels: cases/benguerir-suivi-surfaces/etiquettes.json (agent photo-interpretation, not reviewed by a person).
Inputs: the checksummed Sentinel-2 crops of the optical run (.cache/benguerir-optique) and its scene list.

Run from the repository root:  .venv/Scripts/python.exe scripts/run_suivi_surfaces.py [--publish]
Without --publish the result is written to a fresh folder under cases/benguerir-suivi-surfaces/runs/.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import ndimage
from shapely.geometry import mapping, shape
from shapely.ops import transform as reproject, unary_union
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nasa_in_mining.mining.export import write_geotiff  # noqa: E402

CASE = ROOT / "cases/benguerir-suivi-surfaces"
CACHE = ROOT / ".cache/benguerir-optique"
SCENES = ROOT / "cases/benguerir-optique/scenes.json"
OLD_SCENES = CASE / "scenes-anciennes.json"            # summers 2015–2017 and the 2018 bridge (amendment 1.0.3)
BRIDGE_MAX = 0.10                                      # publication criterion of the 2018 bridge (relative area difference)
OPTICAL_MANIFEST = ROOT / "cases/benguerir-opera-history/output/optique/manifest.json"
MAUS = ROOT / "cases/benguerir-opera-robustness/inputs/maus2022_mining_polygons_clip.geojson"
SEED = 20261128
CLASSES = {1: "Hors exploitation", 2: "Surface remaniée claire et lisse", 3: "Résidus (stériles en cordons et verses)", 4: "Installations et stocks"}
COLORS = {1: (0, 0, 0, 0), 2: (246, 236, 210, 235), 3: (196, 72, 42, 220), 4: (44, 92, 196, 220)}
FEATURES = ["bleu", "vert", "rouge", "pir", "swir16", "swir22", "ndvi", "swir_pir", "swir_ratio", "rouge_bleu", "brillance",
            "texture3", "texture9", "moyenne9", "gradient", "instabilite"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read_scene(scene_id: str):
    """Reflectance on the 10 m grid; SWIR repeated from 20 m; NaN where SCL is not 4, 5 or 6 or a band is empty."""
    with np.load(CACHE / f"{scene_id}.npz", allow_pickle=False) as raw:
        clear = np.repeat(np.repeat(np.isin(raw["scl"], (4, 5, 6)), 2, 0), 2, 1)
        bands = []
        for name in ("blue", "green", "red", "nir", "swir16", "swir22"):
            data = raw[name]
            if data.shape != clear.shape:
                data = np.repeat(np.repeat(data, 2, 0), 2, 1)
            clear &= data > 0
            bands.append(data.astype("float32") / 10000)
    stack = np.stack(bands)
    stack[:, ~clear] = np.nan
    return stack


def local_std(a, size):
    m = ndimage.uniform_filter(a, size)
    m2 = ndimage.uniform_filter(a * a, size)
    return np.sqrt(np.clip(m2 - m * m, 0, None))


def features_for_year(rows):
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="All-NaN slice encountered")
        warnings.filterwarnings("ignore", message="Degrees of freedom")
        scenes = [read_scene(r["id"]) for r in rows]
        stack = np.stack(scenes)                                  # date, band, row, col
        n = np.isfinite(stack[:, 0]).sum(0)
        comp = np.nanmedian(stack, axis=0)
        comp[:, n < 2] = np.nan
        bright_dates = np.nanmean(stack, axis=1)
        instab = np.nanstd(bright_dates, axis=0)
    b, g, r, nir, s1, s2 = comp
    eps = 1e-6
    bright = comp.mean(0)
    filled = np.where(np.isfinite(bright), bright, np.nanmedian(bright))
    feats = np.stack([
        b, g, r, nir, s1, s2,
        (nir - r) / (nir + r + eps), (s1 - nir) / (s1 + nir + eps), s2 / (s1 + eps), (r - b) / (r + b + eps), bright,
        local_std(filled, 3), local_std(filled, 9), ndimage.uniform_filter(filled, 9),
        np.hypot(ndimage.sobel(filled, 0), ndimage.sobel(filled, 1)), instab,
    ]).astype("float32")
    valid = np.all(np.isfinite(feats), axis=0)
    return feats, valid


def majority(classes, valid):
    votes = np.stack([ndimage.uniform_filter((classes == k).astype("float32"), 3) for k in CLASSES])
    out = (np.argmax(votes, 0) + 1).astype("uint8")
    out[~valid] = 0
    return out


def domain_mask(shape_, transform):
    data = json.loads(MAUS.read_text(encoding="utf-8"))
    to_utm = Transformer.from_crs(4326, 32629, always_xy=True).transform
    union = unary_union([reproject(to_utm, shape(f["geometry"])) for f in data["features"]]).buffer(1500)
    mask = ~geometry_mask([mapping(union)], out_shape=shape_, transform=transform)
    return mask, union


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--publish", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    protocol = json.loads((CASE / "protocole.json").read_text(encoding="utf-8"))
    labels = json.loads((CASE / "etiquettes.json").read_text(encoding="utf-8"))
    grid = protocol["grille"]
    x0, y0 = grid["emprise"][0], grid["emprise"][3]
    transform = from_origin(x0, y0, grid["pas_m"], grid["pas_m"])
    shape_ = tuple(grid["forme"])
    scenes = [{**s, "catalogue": "earth-search"} for s in json.loads(SCENES.read_text(encoding="utf-8")) if s["role"] == "composite"]
    old = json.loads(OLD_SCENES.read_text(encoding="utf-8"))
    bridge = [s for s in old if s["role"] == "raccord-2018"]
    scenes = sorted(scenes + [s for s in old if s["role"] == "composite"], key=lambda s: (s["year"], s["date"]))
    years = sorted({s["year"] for s in scenes})
    # inputs must be the checksummed crops of the optical run
    known = json.loads((CACHE / f"{scenes[0]['id']}.json").read_text(encoding="utf-8"))
    inputs = {}
    for s in scenes + bridge:
        meta = json.loads((CACHE / f"{s['id']}.json").read_text(encoding="utf-8"))
        digest = sha(CACHE / f"{s['id']}.npz")
        if digest != meta["sha256"]:
            raise SystemExit(f"cache altéré : {s['id']}")
        inputs[s["id"]] = digest
    assert known["key"]["extent"] == grid["emprise"], "emprise du cache différente du protocole"

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = CASE / ("output" if args.publish else f"runs/{run_id}")
    tmp = out.with_name(out.name + ".pending")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)

    print("composites et variables…", flush=True)
    feats, valid = {}, {}
    for y in years:
        feats[y], valid[y] = features_for_year([s for s in scenes if s["year"] == y])
        print(f"  {y} : {valid[y].mean():.4f} de pixels valides", flush=True)
    bridge_feats, bridge_valid = features_for_year(bridge)

    # two rectangles of the same year must not overlap: shared pixels would leak across validation folds
    rects = labels["rectangles"]
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            A, B = a["box"], b["box"]
            if a["annee"] == b["annee"] and A[0] < B[2] and B[0] < A[2] and A[1] < B[3] and B[1] < A[3]:
                raise SystemExit(f"rectangles qui se recouvrent : {a['id']} et {b['id']}")

    # training sample
    rng = np.random.default_rng(SEED)
    X, yv, groups = [], [], []
    for k, rect in enumerate(labels["rectangles"]):
        c0, r0, c1, r1 = rect["box"]
        f = feats[rect["annee"]][:, r0:r1, c0:c1].reshape(len(FEATURES), -1).T
        ok = np.all(np.isfinite(f), axis=1)
        f = f[ok]
        if len(f) > 1500:
            f = f[rng.choice(len(f), 1500, replace=False)]
        X.append(f); yv.append(np.full(len(f), rect["classe"])); groups.append(np.full(len(f), k))
    X, yv, groups = np.concatenate(X), np.concatenate(yv), np.concatenate(groups)
    print(f"échantillon : {len(yv)} pixels, {len(labels['rectangles'])} rectangles", flush=True)

    def model():
        return RandomForestClassifier(n_estimators=300, min_samples_leaf=2, class_weight="balanced", n_jobs=-1, random_state=SEED)

    # grouped cross-validation: a rectangle is never split between training and test
    pred = np.zeros_like(yv)
    for train, test in GroupKFold(n_splits=5).split(X, yv, groups):
        pred[test] = model().fit(X[train], yv[train]).predict(X[test])
    labels_order = sorted(CLASSES)
    cm = confusion_matrix(yv, pred, labels=labels_order)
    per_class = {}
    for i, k in enumerate(labels_order):
        tp = cm[i, i]; precision = tp / cm[:, i].sum() if cm[:, i].sum() else None; recall = tp / cm[i].sum() if cm[i].sum() else None
        f1 = 2 * precision * recall / (precision + recall) if precision and recall else None
        per_class[str(k)] = {"nom": CLASSES[k], "pixels": int(cm[i].sum()), "rectangles": int(len({int(g) for g in groups[yv == k]})),
                             "precision": precision, "rappel": recall, "f1": f1}
    validation = {"methode": "GroupKFold 5 plis, un rectangle = un groupe", "pixels": int(len(yv)),
                  "exactitude_globale": float(np.trace(cm) / cm.sum()), "par_classe": per_class,
                  "matrice_confusion": {"ordre": labels_order, "lignes_reference_colonnes_prediction": cm.tolist()},
                  "portee": "Cohérence avec les étiquettes de l'agent sur des secteurs non vus ; ce n'est pas une exactitude terrain."}
    print(f"validation croisée : exactitude {validation['exactitude_globale']:.3f}", flush=True)

    clf = model().fit(X, yv)
    importance = dict(sorted(zip(FEATURES, map(float, clf.feature_importances_)), key=lambda kv: -kv[1]))
    dom, dom_geom = domain_mask(shape_, transform)
    cell_ha = grid["pas_m"] ** 2 / 10_000
    rows, footprint = [], np.zeros(shape_, bool)
    previous = None

    def classify(f, ok):
        cls = np.zeros(shape_, "uint8")
        flat = f.reshape(len(FEATURES), -1).T
        idx = np.flatnonzero(ok.ravel())
        for chunk in np.array_split(idx, max(1, len(idx) // 400_000)):
            cls.ravel()[chunk] = clf.predict(flat[chunk])
        return majority(cls, ok)

    by_year, fonds = {}, {}
    for y in years:
        f, ok = feats[y], valid[y]
        cls = by_year[y] = classify(f, ok)
        if any(s["catalogue"] != "earth-search" for s in scenes if s["year"] == y):
            # natural colours of the added summers, with the stretch of the optical atlas (DN / 4000, square root)
            img = np.zeros((*shape_, 4), "uint8")
            for j, band in enumerate((2, 1, 0)):
                img[..., j] = np.round(255 * np.sqrt(np.clip(np.nan_to_num(f[band]) * 10000 / 4000, 0, 1))).astype("uint8")
            img[..., 3] = np.isfinite(f[0]) * 255
            fonds[str(y)] = f"fond-ete-{y}.png"
            Image.fromarray(img).save(tmp / fonds[str(y)], optimize=True)
        observed = ok & dom
        mined = observed & np.isin(cls, (2, 3))
        footprint |= mined
        new = None if previous is None else float(((footprint & ~previous) & observed).sum() * cell_ha)
        previous = footprint.copy()
        write_geotiff(tmp / f"classes-{y}.tif", cls, transform, 32629, nodata=0,
                      tags={"classes": json.dumps(CLASSES, ensure_ascii=False), "annee": y, "run_id": run_id})
        rgba = np.zeros((*shape_, 4), "uint8")
        for k, c in COLORS.items():
            rgba[cls == k] = c
        Image.fromarray(rgba).save(tmp / f"classes-{y}.png", optimize=True)
        row = {"annee": y, "domaine_observe_ha": float(observed.sum() * cell_ha)}
        for k in CLASSES:
            row[f"classe_{k}_ha"] = float(((cls == k) & observed).sum() * cell_ha)
        row["residus_ha"] = row["classe_3_ha"]
        row["remaniee_lisse_ha"] = row["classe_2_ha"]
        row["exploitee_cumulee_ha"] = float(footprint.sum() * cell_ha)
        row["nouvelle_exploitee_ha"] = new
        rows.append(row)
        print(f"  {y} : résidus {row['residus_ha']:.0f} ha, cumulée {row['exploitee_cumulee_ha']:.0f} ha", flush=True)
    # 2018 bridge: same dates and same model, scenes of the other catalogue (amendment 1.0.3)
    ref, alt = by_year[2018], classify(bridge_feats, bridge_valid)
    common = (ref > 0) & (alt > 0) & dom

    def area(c, ks):
        return float((np.isin(c, ks) & common).sum() * cell_ha)
    passage = [[float(((ref == a) & (alt == b) & common).sum() * cell_ha) for b in CLASSES] for a in CLASSES]
    raccord = {"scenes": [s["id"] for s in bridge], "pixels_communs_ha": float(common.sum() * cell_ha),
               "accord_pixels": float(((ref == alt) & common).sum() / common.sum()),
               "residus_ha": {"earth_search": area(ref, (3,)), "planetary_computer": area(alt, (3,))},
               "exploitee_annee_ha": {"earth_search": area(ref, (2, 3)), "planetary_computer": area(alt, (2, 3))},
               "passage_ha": {"ordre": sorted(CLASSES), "lignes_earth_search_colonnes_planetary_computer": passage}}
    for k in ("residus_ha", "exploitee_annee_ha"):
        v = raccord[k]
        v["ecart_relatif"] = (v["planetary_computer"] - v["earth_search"]) / v["earth_search"]
    raccord["critere"] = f"|écart relatif| ≤ {BRIDGE_MAX:.0%} pour les résidus et l'empreinte de l'année"
    raccord["satisfait"] = all(abs(raccord[k]["ecart_relatif"]) <= BRIDGE_MAX for k in ("residus_ha", "exploitee_annee_ha"))
    write_geotiff(tmp / "raccord-2018-classes.tif", alt, transform, 32629, nodata=0,
                  tags={"classes": json.dumps(CLASSES, ensure_ascii=False), "scenes": ",".join(raccord["scenes"]), "run_id": run_id})
    print(f"raccord 2018 : accord {raccord['accord_pixels']:.3f}, résidus {raccord['residus_ha']['ecart_relatif']:+.3%}, "
          f"empreinte {raccord['exploitee_annee_ha']['ecart_relatif']:+.3%}, critère {'satisfait' if raccord['satisfait'] else 'NON satisfait'}", flush=True)

    write_geotiff(tmp / "empreinte-cumulee.tif", footprint.astype("uint8"), transform, 32629, nodata=None,
                  tags={"definition": "classes 2 ou 3 au moins une année", "run_id": run_id})
    domain_png = np.zeros((*shape_, 4), "uint8"); domain_png[~dom] = (16, 23, 26, 110)
    Image.fromarray(domain_png).save(tmp / "hors-domaine.png", optimize=True)
    (tmp / "domaine.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"definition": "Maus et al. 2022 + 1 500 m, EPSG:32629"}, "geometry": mapping(dom_geom)}]}), encoding="utf-8")

    cols = list(rows[0])
    with (tmp / "surfaces.csv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(",".join(cols) + "\n")
        for r in rows:
            fh.write(",".join("" if r[c] is None else (f"{r[c]:.4f}" if isinstance(r[c], float) else str(r[c])) for c in cols) + "\n")
    code = [Path(__file__).resolve(), ROOT / "scripts/fetch_suivi_etes_anciens.py"]
    summary = {
        "run_id": run_id, "nature": "carte par apprentissage sur étiquettes de l'agent, non vérifiée par une personne",
        "protocole_sha256": sha(CASE / "protocole.json"), "amendement_sha256": sha(CASE / "amendement-1.0.1.json"),
        "amendements_sha256": {v: sha(CASE / f"amendement-{v}.json") for v in ("1.0.1", "1.0.3")},
        "etiquettes_version": labels["version"], "etiquettes_sha256": sha(CASE / "etiquettes.json"),
        "calcul_optique": json.loads(OPTICAL_MANIFEST.read_text(encoding="utf-8"))["run_id"],
        "annees": years, "classes": CLASSES,
        "scenes_par_annee": {str(y): [{"id": s["id"], "date": s["date"], "catalogue": s["catalogue"]} for s in scenes if s["year"] == y] for y in years},
        "fonds": fonds, "raccord_2018": raccord, "grille": grid, "domaine_ha": float(dom.sum() * cell_ha),
        "validation": validation, "importance_variables": importance, "surfaces": rows,
        "duree_s": round(time.time() - t0, 1),
    }
    (tmp / "resume.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    outputs = {p.name: sha(p) for p in sorted(tmp.iterdir()) if p.is_file()}
    dirty = bool(git("status", "--porcelain", "--", *[str(c.relative_to(ROOT)) for c in code],
                     "cases/benguerir-suivi-surfaces/protocole.json", "cases/benguerir-suivi-surfaces/amendement-1.0.1.json",
                     "cases/benguerir-suivi-surfaces/etiquettes.json", "cases/benguerir-suivi-surfaces/amendement-1.0.3.json",
                     "cases/benguerir-suivi-surfaces/scenes-anciennes.json"))
    manifest = {"run_id": run_id, "code_commit": git("rev-parse", "HEAD"), "code_dirty": dirty,
                "code": [{"path": str(c.relative_to(ROOT)).replace("\\", "/"), "sha256": sha(c)} for c in code],
                "inputs": {"scenes": inputs, "etiquettes.json": sha(CASE / "etiquettes.json"), "scenes-anciennes.json": sha(OLD_SCENES),
                           "maus2022": sha(MAUS)},
                "outputs": outputs}
    (tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    if args.publish and not raccord["satisfait"]:
        out = CASE / f"runs/{run_id}"                    # amendment 1.0.3: the added summers are not published
        print("critère du raccord 2018 non satisfait : calcul écrit dans runs/, rien n'est publié", flush=True)
    if out.exists():
        shutil.rmtree(out)
    tmp.rename(out)
    print(json.dumps({"run_id": run_id, "out": str(out.relative_to(ROOT)), "exactitude_cv": validation["exactitude_globale"],
                      "duree_s": summary["duree_s"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()

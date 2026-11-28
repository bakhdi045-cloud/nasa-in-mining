"""Benguerir surface monitoring: yearly land-cover maps of the mine from Sentinel-2 summer composites by a random forest.

Protocol: cases/benguerir-suivi-surfaces/protocole.json (1.0.0) and amendement-1.0.1.json, fixed before labels and
computation; amendement-1.0.3.json adds the summers 2015–2017 (Planetary Computer scenes, scenes-anciennes.json, fetched by
scripts/fetch_suivi_etes_anciens.py) and the 2018 catalogue bridge; amendement-1.0.4.json adds training samples on
2015–2017 and on the 2018 bridge composite, a two-summer confirmation of the cumulative footprint and publication criteria;
amendement-1.0.5.json harmonises the Planetary Computer reflectance on the Earth Search series (fitted on 2018, checked on 2019).
Labels: cases/benguerir-suivi-surfaces/etiquettes.json (agent photo-interpretation, not reviewed by a person).
Inputs: the checksummed Sentinel-2 crops of the optical run (.cache/benguerir-optique) and its scene list.

Run from the repository root:  .venv/Scripts/python.exe scripts/run_suivi_surfaces.py [--publish]
Without --publish the result is written to a fresh folder under cases/benguerir-suivi-surfaces/runs/.
Fallback of amendment 1.0.4 (only after a run whose criteria failed):  ... run_suivi_surfaces.py --publish --repli <run_id>
model of amendment 1.0.3 (labels etiquettes-agent-2.json, no bridge samples), two-summer rule, cumulative footprint from 2018.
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
from nasa_in_mining.mining.cumul import confirmed_opening, first_detection_last_summer  # noqa: E402
import rasterio  # noqa: E402

CASE = ROOT / "cases/benguerir-suivi-surfaces"
CACHE = ROOT / ".cache/benguerir-optique"
SCENES = ROOT / "cases/benguerir-optique/scenes.json"
OLD_SCENES = CASE / "scenes-anciennes.json"            # summers 2015–2017 and the 2018 bridge (amendment 1.0.3)
ZONES = CASE / "zones-controle-1.0.4.tif"              # control zones of amendment 1.0.4
# publication criteria of amendment 1.0.4
BRIDGE_MAX = {"residus_ha": 0.10, "exploitee_annee_ha": 0.05, "lisse_ha": 0.20}
ZONES_GATED, ZONES_MIN = (1, 4, 5, 6), 0.50
CV_MIN = 0.75
REPLI_START = 2018                                     # fallback: cumulative footprint from the first summer of the single-catalogue series
OPTICAL_MANIFEST = ROOT / "cases/benguerir-opera-history/output/optique/manifest.json"
MAUS = ROOT / "cases/benguerir-opera-robustness/inputs/maus2022_mining_polygons_clip.geojson"
SEED = 20261128
CLASSES = {1: "Hors exploitation", 2: "Surface remaniée claire et lisse", 3: "Résidus (stériles en cordons et verses)", 4: "Installations et stocks"}
COLORS = {1: (0, 0, 0, 0), 2: (246, 236, 210, 235), 3: (196, 72, 42, 220), 4: (44, 92, 196, 220)}
FEATURES = ["bleu", "vert", "rouge", "pir", "swir16", "swir22", "ndvi", "swir_pir", "swir_ratio", "rouge_bleu", "brillance",
            "texture3", "texture9", "moyenne9", "gradient", "instabilite"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


BANDS = ("blue", "green", "red", "nir", "swir16", "swir22")


def read_scene(scene_id: str, harm: dict | None = None):
    """Reflectance on the 10 m grid; SWIR repeated from 20 m; NaN where SCL is not 4, 5 or 6 or a band is empty.
    `harm` (amendment 1.0.5): per-band gain and offset applied to a scene of the other catalogue."""
    with np.load(CACHE / f"{scene_id}.npz", allow_pickle=False) as raw:
        clear = np.repeat(np.repeat(np.isin(raw["scl"], (4, 5, 6)), 2, 0), 2, 1)
        bands = []
        for name in BANDS:
            data = raw[name]
            if data.shape != clear.shape:
                data = np.repeat(np.repeat(data, 2, 0), 2, 1)
            clear &= data > 0
            refl = data.astype("float32") / 10000
            if harm is not None:
                refl = np.float32(harm[name]["gain"]) * refl + np.float32(harm[name]["decalage"])
            bands.append(refl)
    stack = np.stack(bands)
    stack[:, ~clear] = np.nan
    return stack


def local_std(a, size):
    m = ndimage.uniform_filter(a, size)
    m2 = ndimage.uniform_filter(a * a, size)
    return np.sqrt(np.clip(m2 - m * m, 0, None))


def fit_harmonisation(pairs):
    """Amendment 1.0.5: per band, least-squares line through the matched percentiles 1–99 of the reflectance of the other
    catalogue (x) and of the Earth Search series (y), on pixels clear in both versions of the same dates."""
    xs, ys = {b: [] for b in BANDS}, {b: [] for b in BANDS}
    for es_id, pc_id in pairs:
        with np.load(CACHE / f"{es_id}.npz", allow_pickle=False) as a, np.load(CACHE / f"{pc_id}.npz", allow_pickle=False) as b:
            clear20 = np.isin(a["scl"], (4, 5, 6)) & np.isin(b["scl"], (4, 5, 6))
            for name in BANDS:
                x, y = b[name], a[name]
                clear = clear20 if x.shape == clear20.shape else np.repeat(np.repeat(clear20, 2, 0), 2, 1)
                ok = clear & (x > 0) & (y > 0)
                xs[name].append(x[ok].astype("float32") / 10000)
                ys[name].append(y[ok].astype("float32") / 10000)
    q = np.arange(1, 100)
    out = {}
    for name in BANDS:
        px, py = np.percentile(np.concatenate(xs[name]), q), np.percentile(np.concatenate(ys[name]), q)
        gain, offset = np.polyfit(px, py, 1)
        out[name] = {"gain": float(gain), "decalage": float(offset), "pixels": int(sum(len(v) for v in xs[name])),
                     "residu_max_quantiles": float(np.max(np.abs(gain * px + offset - py)))}
    return out


def features_for_year(rows, harm=None):
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="All-NaN slice encountered")
        warnings.filterwarnings("ignore", message="Degrees of freedom")
        scenes = [read_scene(r["id"], harm if r.get("catalogue", "earth-search") != "earth-search" else None) for r in rows]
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
    ap.add_argument("--repli", metavar="RUN_ID", help="fallback of amendment 1.0.4 after the failed run RUN_ID")
    args = ap.parse_args()
    repli = None
    if args.repli:
        failed = json.loads((CASE / "runs" / args.repli / "resume.json").read_text(encoding="utf-8"))
        if failed.get("criteres", {}).get("tous") is not False:
            raise SystemExit("le repli n'est permis qu'après un calcul dont les critères de l'amendement 1.0.4 ont échoué")
        repli = {"apres_calcul": args.repli, "debut_cumul": REPLI_START, "etiquettes": "etiquettes-agent-2.json",
                 "definition": "Modèle de l'amendement 1.0.3 (étiquettes agent-2, sans copies du raccord) ; ouverture confirmée sur deux étés ; "
                               "empreinte cumulée à partir de 2018 ; étés 2015–2017 publiés comme cartes indicatives, hors cumul.",
                 "calcul_corrige": {"criteres": failed["criteres"],
                                    "raccord": {k: failed["raccord_2018"][k]["ecart_relatif"] for k in ("residus_ha", "exploitee_annee_ha", "lisse_ha")},
                                    "zones_controle": failed["zones_controle"]["part_miniere_premier_ete"],
                                    "validation_croisee": failed["validation"]["exactitude_globale"],
                                    "ouvertures_ha": {str(r["annee"]): r["nouvelle_exploitee_ha"] for r in failed["surfaces"]}}}
    LABELS = CASE / ("etiquettes-agent-2.json" if repli else "etiquettes.json")
    t0 = time.time()
    protocol = json.loads((CASE / "protocole.json").read_text(encoding="utf-8"))
    labels = json.loads(LABELS.read_text(encoding="utf-8"))
    grid = protocol["grille"]
    x0, y0 = grid["emprise"][0], grid["emprise"][3]
    transform = from_origin(x0, y0, grid["pas_m"], grid["pas_m"])
    shape_ = tuple(grid["forme"])
    scenes = [{**s, "catalogue": "earth-search"} for s in json.loads(SCENES.read_text(encoding="utf-8")) if s["role"] == "composite"]
    old = json.loads(OLD_SCENES.read_text(encoding="utf-8"))
    bridge = [s for s in old if s["role"] == "raccord-2018"]
    bridge19 = [s for s in old if s["role"] == "raccord-2019"]      # amendment 1.0.5: independent check of the harmonisation
    scenes = sorted(scenes + [s for s in old if s["role"] == "composite"], key=lambda s: (s["year"], s["date"]))
    years = sorted({s["year"] for s in scenes})
    # inputs must be the checksummed crops of the optical run
    known = json.loads((CACHE / f"{scenes[0]['id']}.json").read_text(encoding="utf-8"))
    inputs = {}
    for s in scenes + bridge + bridge19:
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

    harm = None
    if not repli:
        es18 = {s["date"]: s["id"] for s in scenes if s["year"] == 2018 and s["catalogue"] == "earth-search"}
        harm = fit_harmonisation([(es18[b["date"]], b["id"]) for b in bridge])
        print("harmonisation : " + ", ".join(f"{k} ×{v['gain']:.3f} {v['decalage']:+.4f}" for k, v in harm.items()), flush=True)
    print("composites et variables…", flush=True)
    feats, valid = {}, {}
    for y in years:
        feats[y], valid[y] = features_for_year([s for s in scenes if s["year"] == y], harm)
        print(f"  {y} : {valid[y].mean():.4f} de pixels valides", flush=True)
    bridge_feats, bridge_valid = features_for_year(bridge, harm)
    bridge19_feats, bridge19_valid = features_for_year(bridge19, harm)

    # two rectangles of the same year must not overlap: shared pixels would leak across validation folds
    rects = labels["rectangles"]
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            A, B = a["box"], b["box"]
            if a["annee"] == b["annee"] and A[0] < B[2] and B[0] < A[2] and A[1] < B[3] and B[1] < A[3]:
                raise SystemExit(f"rectangles qui se recouvrent : {a['id']} et {b['id']}")

    # training sample
    rng = np.random.default_rng(SEED)
    X, yv, groups, origin = [], [], [], []
    group_ids = {}
    ORIG = {"serie": 0, "ancien": 1, "raccord": 2}    # 2018–2025 rectangles, 2015–2017 rectangles, copies on the bridge composite

    def sample(stack, rect, kind):
        c0, r0, c1, r1 = rect["box"]
        f = stack[:, r0:r1, c0:c1].reshape(len(FEATURES), -1).T
        f = f[np.all(np.isfinite(f), axis=1)]
        if len(f) > 1500:
            f = f[rng.choice(len(f), 1500, replace=False)]
        g = group_ids.setdefault(rect.get("groupe", rect["id"]), len(group_ids))   # one place = one validation group
        X.append(f); yv.append(np.full(len(f), rect["classe"])); groups.append(np.full(len(f), g)); origin.append(np.full(len(f), ORIG[kind]))

    for rect in labels["rectangles"]:
        sample(feats[rect["annee"]], rect, "ancien" if rect["annee"] < 2018 else "serie")
        if rect["annee"] == 2018 and not repli:
            sample(bridge_feats, rect, "raccord")        # same terrain, same dates, other catalogue (amendment 1.0.4)
    X, yv, groups, origin = np.concatenate(X), np.concatenate(yv), np.concatenate(groups), np.concatenate(origin)
    print(f"échantillon : {len(yv)} pixels, {len(labels['rectangles'])} rectangles, {len(group_ids)} groupes", flush=True)

    def model():
        return RandomForestClassifier(n_estimators=300, min_samples_leaf=2, class_weight="balanced", n_jobs=-1, random_state=SEED)

    # grouped cross-validation: a rectangle is never split between training and test
    pred = np.zeros_like(yv)
    for train, test in GroupKFold(n_splits=5).split(X, yv, groups):
        pred[test] = model().fit(X[train], yv[train]).predict(X[test])
    labels_order = sorted(CLASSES)

    def scores(sel):
        cm = confusion_matrix(yv[sel], pred[sel], labels=labels_order)
        per_class = {}
        for i, k in enumerate(labels_order):
            tp = cm[i, i]; precision = tp / cm[:, i].sum() if cm[:, i].sum() else None; recall = tp / cm[i].sum() if cm[i].sum() else None
            f1 = 2 * precision * recall / (precision + recall) if precision and recall else None
            per_class[str(k)] = {"nom": CLASSES[k], "pixels": int(cm[i].sum()), "rectangles": int(len({int(g) for g in groups[sel & (yv == k)]})),
                                 "precision": precision, "rappel": recall, "f1": f1}
        return cm, per_class, float(np.trace(cm) / cm.sum())

    cm, per_class, overall = scores(np.ones(len(yv), bool))
    validation = {"methode": "GroupKFold 5 plis, un lieu = un groupe (rectangles d'un même lieu et leurs copies sur le composite du raccord réunis)",
                  "pixels": int(len(yv)), "exactitude_globale": overall, "par_classe": per_class,
                  "matrice_confusion": {"ordre": labels_order, "lignes_reference_colonnes_prediction": cm.tolist()},
                  "par_origine": {name: dict(zip(("pixels", "exactitude", "par_classe"), (int((origin == v).sum()), *scores(origin == v)[2:0:-1])))
                                  for name, v in ORIG.items() if (origin == v).any()},
                  "portee": "Cohérence avec les étiquettes de l'agent sur des secteurs non vus ; ce n'est pas une exactitude terrain."}
    print(f"validation croisée : exactitude {validation['exactitude_globale']:.3f}", flush=True)

    clf = model().fit(X, yv)
    importance = dict(sorted(zip(FEATURES, map(float, clf.feature_importances_)), key=lambda kv: -kv[1]))
    dom, dom_geom = domain_mask(shape_, transform)
    cell_ha = grid["pas_m"] ** 2 / 10_000
    rows = []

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
        rows.append(row)
    # cumulative footprint, two-summer confirmation (amendment 1.0.4)
    observed_by_year = {y: (by_year[y] > 0) & dom for y in years}
    cum_years = [y for y in years if not repli or y >= REPLI_START]
    opening = confirmed_opening({y: by_year[y] for y in cum_years}, {y: observed_by_year[y] for y in cum_years})
    pending = first_detection_last_summer({y: by_year[y] for y in cum_years}, {y: observed_by_year[y] for y in cum_years})
    footprint = opening > 0
    for row in rows:
        y = row["annee"]
        row["exploitee_cumulee_ha"] = None if y < cum_years[0] else float(((opening > 0) & (opening <= y)).sum() * cell_ha)
        row["nouvelle_exploitee_ha"] = None if y <= cum_years[0] or y == years[-1] else float((opening == y).sum() * cell_ha)
        fmt = lambda v: "—" if v is None else f"{v:.0f}"  # noqa: E731
        print(f"  {y} : résidus {row['residus_ha']:.0f} ha, cumulée {fmt(row['exploitee_cumulee_ha'])} ha, "
              f"ouverte {fmt(row['nouvelle_exploitee_ha'])}", flush=True)
    a_confirmer = {"annee": years[-1], "surface_ha": float(pending.sum() * cell_ha),
                   "definition": "classé 2 ou 3 pour la première fois au dernier été ; à confirmer l'été suivant"}
    def bridge_report(year, rows_b, alt, years_excluded, pixels):
        """Same dates and same model, scenes of the other catalogue, against the published classes of `year`."""
        ref = by_year[year]
        outside = np.ones(shape_, bool)
        for rect in labels["rectangles"]:
            if rect["annee"] in years_excluded:
                c0, r0, c1, r1 = rect["box"]
                outside[r0:r1, c0:c1] = False
        common = (ref > 0) & (alt > 0) & dom & outside

        def area(c, ks):
            return float((np.isin(c, ks) & common).sum() * cell_ha)
        passage = [[float(((ref == a) & (alt == b) & common).sum() * cell_ha) for b in CLASSES] for a in CLASSES]
        rep_ = {"scenes": [s["id"] for s in rows_b], "pixels_communs_ha": float(common.sum() * cell_ha),
                "accord_pixels": float(((ref == alt) & common).sum() / common.sum()),
                "residus_ha": {"earth_search": area(ref, (3,)), "planetary_computer": area(alt, (3,))},
                "exploitee_annee_ha": {"earth_search": area(ref, (2, 3)), "planetary_computer": area(alt, (2, 3))},
                "lisse_ha": {"earth_search": area(ref, (2,)), "planetary_computer": area(alt, (2,))},
                "pixels": pixels, "harmonise": harm is not None,
                "passage_ha": {"ordre": sorted(CLASSES), "lignes_earth_search_colonnes_planetary_computer": passage}}
        for k in BRIDGE_MAX:
            v = rep_[k]
            v["ecart_relatif"] = (v["planetary_computer"] - v["earth_search"]) / v["earth_search"]
        rep_["critere"] = ("|écart relatif| ≤ 10 % pour les résidus, ≤ 5 % pour l'empreinte de l'année et ≤ 20 % pour la surface remaniée lisse, "
                           + pixels)
        rep_["satisfait"] = all(abs(rep_[k]["ecart_relatif"]) <= m for k, m in BRIDGE_MAX.items())
        print(f"raccord {year} : accord {rep_['accord_pixels']:.3f}, résidus {rep_['residus_ha']['ecart_relatif']:+.3%}, "
              f"empreinte {rep_['exploitee_annee_ha']['ecart_relatif']:+.3%}, lisse {rep_['lisse_ha']['ecart_relatif']:+.3%}, "
              f"critère {'satisfait' if rep_['satisfait'] else 'NON satisfait'}", flush=True)
        return rep_

    # 2018 bridge (amendments 1.0.3–1.0.4; with 1.0.5 the harmonisation is fitted on it, so it no longer decides)
    alt = classify(bridge_feats, bridge_valid)
    raccord = bridge_report(2018, bridge, alt, {2018}, "hors des rectangles d'étiquettes de 2018")
    # 2019 bridge (amendment 1.0.5): independent year, outside every labelled place
    alt19 = classify(bridge19_feats, bridge19_valid)
    raccord19 = bridge_report(2019, bridge19, alt19, set(years), "hors de tout rectangle d'étiquettes")

    # control zones: surfaces already reworked in 2015 according to the photo-interpretation (amendment 1.0.4)
    zones = rasterio.open(ZONES).read(1)
    first = years[0]
    obs0, mined0 = observed_by_year[first], np.isin(by_year[first], (2, 3))
    par_zone = {str(z): {"observe_ha": float(((zones == z) & obs0).sum() * cell_ha),
                         "part_miniere_premier_ete": float(((zones == z) & obs0 & mined0).sum() / max(((zones == z) & obs0).sum(), 1)),
                         "annee_ouverture_confirmee_majoritaire": int(np.bincount(opening[zones == z]).argmax())} for z in range(1, 7)}
    gated = np.isin(zones, ZONES_GATED) & obs0
    controle = {"zones_decisives": list(ZONES_GATED), "seuil": ZONES_MIN,
                "part_miniere_premier_ete": float((gated & mined0).sum() / gated.sum()), "par_zone": par_zone}
    controle["satisfait"] = controle["part_miniere_premier_ete"] >= ZONES_MIN
    decisive = raccord if repli else raccord19
    criteres = {"raccord": decisive["satisfait"], "zones_controle": controle["satisfait"], "validation_croisee": overall >= CV_MIN,
                "raccord_decisif": 2018 if repli else 2019}
    criteres["tous"] = all(v for k, v in criteres.items() if k != "raccord_decisif")
    print(f"zones de contrôle : {controle['part_miniere_premier_ete']:.1%} classés miniers en {first} ; critères {criteres}", flush=True)
    for name, arr, rr in (("raccord-2018-classes.tif", alt, raccord), ("raccord-2019-classes.tif", alt19, raccord19)):
        write_geotiff(tmp / name, arr, transform, 32629, nodata=0,
                      tags={"classes": json.dumps(CLASSES, ensure_ascii=False), "scenes": ",".join(rr["scenes"]), "run_id": run_id})

    write_geotiff(tmp / "empreinte-cumulee.tif", footprint.astype("uint8"), transform, 32629, nodata=None,
                  tags={"definition": "classes 2 ou 3 deux étés observés de suite (amendement 1.0.4)", "run_id": run_id})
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
        "amendements_sha256": {v: sha(CASE / f"amendement-{v}.json") for v in ("1.0.1", "1.0.3", "1.0.4", "1.0.5")},
        "harmonisation": harm, "raccord_2019": raccord19,
        "regle_cumul": "Ouverture confirmée : classes 2 ou 3 l'été y et au prochain été observé (amendement 1.0.4).",
        "a_confirmer": a_confirmer, "zones_controle": controle, "criteres": criteres,
        "etiquettes_version": labels["version"], "etiquettes_sha256": sha(LABELS), "repli": repli,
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
                     "cases/benguerir-suivi-surfaces/etiquettes-agent-2.json",
                     "cases/benguerir-suivi-surfaces/scenes-anciennes.json", "cases/benguerir-suivi-surfaces/amendement-1.0.4.json",
                     "cases/benguerir-suivi-surfaces/amendement-1.0.5.json",
                     "cases/benguerir-suivi-surfaces/zones-controle-1.0.4.tif", "src/nasa_in_mining/mining/cumul.py"))
    manifest = {"run_id": run_id, "code_commit": git("rev-parse", "HEAD"), "code_dirty": dirty,
                "code": [{"path": str(c.relative_to(ROOT)).replace("\\", "/"), "sha256": sha(c)} for c in code],
                "inputs": {"scenes": inputs, LABELS.name: sha(LABELS), "scenes-anciennes.json": sha(OLD_SCENES),
                           "zones-controle-1.0.4.tif": sha(ZONES), "cumul.py": sha(ROOT / "src/nasa_in_mining/mining/cumul.py"),
                           "maus2022": sha(MAUS)},
                "outputs": outputs}
    (tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    if args.publish and not criteres["tous"] and not repli:
        out = CASE / f"runs/{run_id}"                    # amendment 1.0.4: nothing is published unless every criterion holds
        print("critères de l'amendement 1.0.4 non satisfaits : calcul écrit dans runs/, rien n'est publié", flush=True)
    if out.exists():
        shutil.rmtree(out)
    tmp.rename(out)
    print(json.dumps({"run_id": run_id, "out": str(out.relative_to(ROOT)), "exactitude_cv": validation["exactitude_globale"], "criteres": criteres,
                      "duree_s": summary["duree_s"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()

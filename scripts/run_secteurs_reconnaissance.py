"""Sectors to examine during a waste-dump reconnaissance campaign (protocol cases/benguerir-secteurs-reconnaissance/protocole.json).

Reads the published yearly class maps of the surface monitoring (cases/benguerir-suivi-surfaces/output), builds a 500 m grid,
computes per-sector indicators, selects five sectors (method A), compares them with the five largest dump areas (B) and with
random draws (C), runs the sensitivity analyses (400 m, 750 m, reference model 20261128T163659827801Z read from Git) and the
retrospective test with a 2024 cut-off. Writes cases/benguerir-secteurs-reconnaissance/output/ with its manifest.

Run from the repository root:  .venv/Scripts/python.exe scripts/run_secteurs_reconnaissance.py
"""
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageDraw
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.io import MemoryFile
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nasa_in_mining.mining import secteurs as S  # noqa: E402

CASE = ROOT / "cases/benguerir-secteurs-reconnaissance"
SRC = ROOT / "cases/benguerir-suivi-surfaces/output"
ATLAS = ROOT / "cases/benguerir-opera-history/output/optique"
REF_RUN, REF_COMMIT = "20261128T163659827801Z", "bf22567"
YEARS = list(range(2018, 2026))
HISTORY = [2015, 2016, 2017]
STEP_M = 500
TO_WGS = Transformer.from_crs(32629, 4326, always_xy=True).transform


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def fr(v, d=1):
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",").replace(" ", " ")


def pct(v):
    return f"{round(100 * v):d} %"


def read_classes(years):
    out = {}
    for y in years:
        with rasterio.open(SRC / f"classes-{y}.tif") as ds:
            out[y] = ds.read(1)
            transform = ds.transform
    return out, transform


def reference_classes():
    out = {}
    for y in YEARS:
        raw = subprocess.run(["git", "show", f"{REF_COMMIT}:cases/benguerir-suivi-surfaces/output/classes-{y}.tif"], cwd=ROOT, capture_output=True, check=True).stdout
        with MemoryFile(raw) as mf, mf.open() as ds:
            out[y] = ds.read(1)
    return out


def run(classes, dom, step_px):
    p = S.Params().scaled(step_px)
    h = S.pixel_histories(classes, dom, p)
    sectors = S.aggregate(h, dom, p)
    last = max(classes)
    a, why = S.select_a(sectors, last)
    b = S.select_b(sectors, last)
    step_m = step_px * 10
    return {"params": p, "h": h, "sectors": sectors, "A": a, "A_raison": why, "B": b,
            "mA": S.metrics(a, last, step_m), "mB": S.metrics(b, last, step_m), "C": S.random_baseline(sectors, last, step_m)}


def summary_line(res, label):
    return {"maille": label, "admissibles": res["C"]["admissibles"],
            "situations_disponibles": {k: sum(k in s["situations"] for s in res["sectors"]) for k in "PET"},
            "A": {"secteurs": [s["id"] for s in res["A"]], **res["mA"], "raison_incomplete": res["A_raison"]},
            "B": {"secteurs": [s["id"] for s in res["B"]], **res["mB"]},
            "C": {k: res["C"][k] for k in ("situations_couvertes", "paires_contigues", "verses_dernier_ete_ha", "part_trois_situations")}}


def views(s, last, first):
    k = s.get("situation_principale")
    if k == "E":
        return [last - 3, last]
    if k == "T":
        share = {int(y): v for y, v in s["alternance_par_ete"].items() if v is not None}
        if len(share) >= 2:
            hi = max(share, key=lambda y: (share[y], -y))
            lo = min(share, key=lambda y: (share[y], y))
            return sorted({hi, lo}) if hi != lo else [first, last]
    return [first, last]


def describe(s, last, first, lonlat):
    """Justification, concrete question to check, disagreements and notes, written from the sector's own values."""
    k = s.get("situation_principale")
    lon, lat = lonlat
    where = f"{lat:.4f}° N, {abs(lon):.4f}° O".replace(".", ",")
    alt_partner = s["cause_alternance"]["nom"] if s["cause_alternance"] else "une autre classe"
    tr_last = s["passages_recents"][-1] if s["passages_recents"] else None
    if k == "P":
        just = (f"Déjà visible en {first} : {fr(s['verses_anciennes_persistantes_ha'])} ha classés verses en {first} et lors d'au moins 80 % des étés observés "
                f"suivants (persistance moyenne du classement {pct(s['persistance_moyenne'] or 0)}) ; {fr(s['verses_ha'][str(last)])} ha de verses en {last}.")
        question = (f"Les cordons visibles en {first} autour de {where} sont-ils toujours en place sur environ {fr(s['verses_anciennes_persistantes_ha'], 0)} ha, "
                    f"sans reprise, nivellement ni végétalisation récente ?")
    elif k == "E":
        just = (f"{fr(s['extension_recente_ha'])} ha classés verses pour la première fois en {last - 2}–{last - 1} et encore en {last}"
                + (f" ; entre {tr_last['de']} et {tr_last['a']}, {fr(tr_last['vers_verses_ha'])} ha sont passés vers les verses sur "
                   f"{fr(tr_last['observe_deux_dates_ha'])} ha observés aux deux dates." if tr_last else "."))
        question = (f"Les {fr(s['extension_recente_ha'], 0)} ha apparus en {last - 2}–{last - 1} autour de {where} sont-ils un nouveau dépôt de stériles "
                    f"(cordons frais, traces d'engins, front de déversement) ou le remaniement d'une surface déjà exploitée ?")
    elif k == "T":
        just = (f"{fr(s['alternance_ha'])} ha alternent au moins trois fois entre verses et {alt_partner} ({pct(s['indice_alternance'])} de la surface observable) ; "
                f"{pct(s['part_alternances_classes_peu_fiables'] or 0)} des alternances impliquent une classe peu fiable (surface lisse ou installations).")
        question = (f"Sur les {fr(s['alternance_ha'], 0)} ha qui alternent entre verses et {alt_partner} autour de {where}, laquelle de ces explications le terrain "
                    f"confirme-t-il : {s['cause_alternance']['interpretations'] if s['cause_alternance'] else 'aucune explication dominante'} ?")
    else:
        just = f"Aucune des trois situations n'atteint son seuil ; {fr(s['verses_ha'][str(last)])} ha de verses en {last}."
        question = "Secteur non retenu : aucune question de terrain proposée."
    disagreements, notes = [], []
    if k == "P" and s["indice_alternance"] >= 0.10:
        disagreements.append(f"Le classement « verses » persiste depuis {first} sur {fr(s['verses_anciennes_persistantes_ha'])} ha, mais {pct(s['indice_alternance'])} de la "
                             f"surface observable alterne entre verses et {alt_partner} : la persistance ne vaut pas pour tout le secteur.")
    if k == "E" and tr_last and tr_last["vers_verses_ha"] > 0 and tr_last["depuis_lisse_ha"] / tr_last["vers_verses_ha"] >= 0.5:
        disagreements.append(f"{pct(tr_last['depuis_lisse_ha'] / tr_last['vers_verses_ha'])} des passages vers les verses entre {tr_last['de']} et {tr_last['a']} viennent "
                             f"de la « surface lisse » (classe peu fiable) : l'extension peut refléter un changement de texture d'une surface déjà remaniée.")
    if k == "E" and s["deja_visible_premier_ete"]:
        notes.append(f"Le secteur portait déjà {fr(s['verses_ha'][str(first)])} ha de verses en {first} : l'extension s'ajoute à un dépôt existant.")
    if k in ("P", "E") and "T" in s["situations"]:
        disagreements.append(f"Le secteur relève aussi des transitions difficiles ({fr(s['alternance_ha'])} ha en alternance avec {alt_partner}).")
    poor = [y for y, ok in s["ete_suffisamment_observe"].items() if not ok]
    if poor:
        notes.append("Été(s) " + ", ".join(poor) + " observé(s) à moins de 80 % : les indicateurs n'utilisent que les pixels observés.")
    if s["surface_domaine_ha"] < s["surface_totale_ha"] - 0.01:
        notes.append(f"Maille en bordure du domaine : {fr(s['surface_domaine_ha'])} ha dans le domaine sur {fr(s['surface_totale_ha'])} ha.")
    other = [S.SITUATIONS[x] for x in s["situations"] if x != k and not (x == "T" and k in ("P", "E"))]   # T already stated as a disagreement
    if other:
        notes.append("Relève aussi de : " + ", ".join(other).lower() + ".")
    return just, question, disagreements, notes


def crops(sectors, classes_years, out_dir, step_px, label):
    """Natural colours and classes of 2024 and 2025 at the same framing (3 × 3 cells), sector outlined: visual examination."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    fonds = {y: np.array(Image.open(ATLAS / f"ete-{y}.png").convert("RGB")) for y in (2024, 2025)}
    disp = {y: np.array(Image.open(SRC / "evolution" / f"affichage-classes-{y}.png").convert("RGBA")) for y in (2024, 2025)}
    for s in sectors:
        c0, r0, c1, r1 = s["emprise_px"]
        R0, C0 = max(r0 - step_px, 0), max(c0 - step_px, 0)
        R1, C1 = min(r1 + step_px, fonds[2024].shape[0]), min(c1 + step_px, fonds[2024].shape[1])
        tiles = []
        for y in (2024, 2025):
            base = Image.fromarray(fonds[y][R0:R1, C0:C1]).convert("RGBA")
            over = Image.alpha_composite(base, Image.fromarray(disp[y][R0:R1, C0:C1]))
            for im in (base, over):
                im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
                d = ImageDraw.Draw(im)
                d.rectangle([(c0 - C0) * 3, (r0 - R0) * 3, (c1 - C0) * 3 - 1, (r1 - R0) * 3 - 1], outline=(0, 255, 255, 255), width=3)
                d.text((6, 6), f"{y}", fill=(255, 255, 0, 255))
                tiles.append(im)
        sheet = Image.new("RGBA", (sum(t.width for t in tiles) + 18, tiles[0].height), (0, 0, 0, 255))
        x = 0
        for t in tiles:
            sheet.paste(t, (x, 0)); x += t.width + 6
        name = f"{label}-{s['id']}.png"
        sheet.save(out_dir / name, optimize=True)
        paths[s["id"]] = name
    return paths


def main():
    t0 = time.time()
    protocol_path = CASE / "protocole.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    summary = json.loads((SRC / "resume.json").read_text(encoding="utf-8"))
    manifest = json.loads((SRC / "manifest.json").read_text(encoding="utf-8"))
    run_src = summary["run_id"]
    if manifest["run_id"] != run_src:
        raise SystemExit("résumé et manifeste du calcul source ne concordent pas")
    used = [f"classes-{y}.tif" for y in HISTORY + YEARS] + ["domaine.geojson", "resume.json"]
    for name in used:
        if name in manifest["outputs"] and sha(SRC / name) != manifest["outputs"][name]:
            raise SystemExit(f"fichier source modifié : {name}")
    publication = json.loads((SRC / "publication.json").read_text(encoding="utf-8")) if (SRC / "publication.json").exists() else None

    classes, transform = read_classes(YEARS)
    hist_classes, _ = read_classes(HISTORY)
    shape_ = classes[YEARS[0]].shape
    x0, y0 = transform.c, transform.f
    geom = shape(json.loads((SRC / "domaine.geojson").read_text(encoding="utf-8"))["features"][0]["geometry"])
    dom = ~geometry_mask([geom], out_shape=shape_, transform=transform)
    step_px = STEP_M // 10
    first, last = YEARS[0], YEARS[-1]

    print("calcul principal (500 m, 2018–2025)…", flush=True)
    main_res = run(classes, dom, step_px)
    sectors = main_res["sectors"]
    # area balance: the grid partitions the raster and the domain exactly
    bal_total = round(sum(s["surface_totale_ha"] for s in sectors), 2)
    bal_dom = round(sum(s["surface_domaine_ha"] for s in sectors), 2)
    bal_obs = {y: round(sum(s["observable_ha"][str(y)] for s in sectors), 2) for y in YEARS}
    ref_obs = {y: round(float((dom & (classes[y] > 0)).sum() * S.PIXEL_HA), 2) for y in YEARS}
    ref_dump = {y: round(float((dom & (classes[y] == 3)).sum() * S.PIXEL_HA), 2) for y in YEARS}
    bal_dump = {y: round(sum(s["verses_ha"][str(y)] for s in sectors), 2) for y in YEARS}
    checks = {
        "surface_raster_ha": {"grille": bal_total, "raster": round(shape_[0] * shape_[1] * S.PIXEL_HA, 2)},
        "surface_domaine_ha": {"grille": bal_dom, "domaine": round(float(dom.sum() * S.PIXEL_HA), 2)},
        "observable_ha": {str(y): {"grille": bal_obs[y], "raster": ref_obs[y]} for y in YEARS},
        "verses_ha": {str(y): {"grille": bal_dump[y], "raster": ref_dump[y], "resume_json": round(next(r["residus_ha"] for r in summary["surfaces"] if r["annee"] == y), 2)} for y in YEARS},
        "identifiants_uniques": len({s["id"] for s in sectors}) == len(sectors),
    }
    for k in ("observable_ha", "verses_ha"):
        for y, v in checks[k].items():
            if abs(v["grille"] - v["raster"]) > 0.05 or ("resume_json" in v and abs(v["grille"] - v["resume_json"]) > 0.05):
                raise SystemExit(f"bilan des surfaces faux : {k} {y} {v}")
    if abs(bal_total - checks["surface_raster_ha"]["raster"]) > 0.05 or abs(bal_dom - checks["surface_domaine_ha"]["domaine"]) > 0.05 or not checks["identifiants_uniques"]:
        raise SystemExit("bilan des surfaces ou identifiants faux")
    # reproducibility: a second computation gives the same selection
    again = run(classes, dom, step_px)
    checks["classement_reproductible"] = [s["id"] for s in again["A"]] == [s["id"] for s in main_res["A"]] and [s["id"] for s in again["B"]] == [s["id"] for s in main_res["B"]]

    # historic summers (other catalogue, indicative): dump areas per sector
    idx, rows, cols = S.cell_index(shape_, step_px)
    hist = {y: np.bincount(idx.ravel(), weights=(dom & (hist_classes[y] == 3)).ravel().astype(float), minlength=rows * cols) * S.PIXEL_HA for y in HISTORY}
    scenes = summary.get("scenes_par_annee", {})
    chosen_a = {s["id"]: (i + 1, s["situation_retenue"]) for i, s in enumerate(main_res["A"])}
    chosen_b = {s["id"]: i + 1 for i, s in enumerate(main_res["B"])}
    for s in sectors:
        c0, r0, c1, r1 = s["emprise_px"]
        cx, cy = x0 + (c0 + c1) / 2 * 10, y0 - (r0 + r1) / 2 * 10
        lon, lat = TO_WGS(cx, cy)
        s["centre_utm"] = [round(cx, 1), round(cy, 1)]
        s["centre_lonlat"] = [round(lon, 6), round(lat, 6)]
        s["historique_indicatif_verses_ha"] = {str(y): round(float(hist[y][s["ligne"] * cols + s["colonne"]]), 2) for y in HISTORY}
        s["selection_A"] = chosen_a.get(s["id"], (None, None))[0]
        s["selection_B"] = chosen_b.get(s["id"])
        s["situation_principale"] = chosen_a[s["id"]][1] if s["id"] in chosen_a else (s["situations"][0] if s["situations"] else None)
        s["situation_libelle"] = S.SITUATIONS.get(s["situation_principale"]) if s["situation_principale"] else None
        if s["eligible"]:
            s["justification"], s["question"], s["desaccords"], s["notes"] = describe(s, last, first, (lon, lat))
            s["vues"] = views(s, last, first)
            s["dates_vues"] = {str(y): [x["date"] for x in scenes.get(str(y), [])] for y in s["vues"]}

    print("sensibilité (400 m, 750 m, modèle de référence)…", flush=True)
    sens = [summary_line(main_res, "500 m")]
    for px in (40, 75):
        sens.append(summary_line(run(classes, dom, px), f"{px * 10} m"))
    ref_res = run(reference_classes(), dom, step_px)
    sens.append(summary_line(ref_res, f"500 m, modèle de référence {REF_RUN}"))

    print("test rétrospectif (coupure 2024)…", flush=True)
    cut_classes = {y: classes[y] for y in YEARS if y <= 2024}
    assert 2025 not in cut_classes
    cut = run(cut_classes, dom, step_px)
    # the cut-off selection cannot depend on 2025: recompute it after replacing the 2025 map with noise
    noisy = {**classes, 2025: np.random.default_rng(1).integers(0, 5, shape_).astype(np.uint8)}
    cut_again = run({y: noisy[y] for y in YEARS if y <= 2024}, dom, step_px)
    independent = [s["id"] for s in cut_again["A"]] == [s["id"] for s in cut["A"]]
    c25, hc = classes[2025], cut["h"]
    obs25, obs24 = dom & (c25 > 0), hc["obs"][2024]

    def outcome(s):
        c0, r0, c1, r1 = s["emprise_px"]
        win = np.zeros(shape_, bool); win[r0:r1, c0:c1] = True

        def share(mask, good):
            m = mask & win
            return round(float((m & good).sum() / m.sum()), 3) if m.sum() else None
        return {"id": s["id"], "situation": s.get("situation_retenue"),
                "verses_2024_ha": s["verses_ha"]["2024"], "verses_2025_ha": round(float((win & obs25 & (c25 == 3)).sum() * S.PIXEL_HA), 2),
                "observable_2025_ha": round(float((win & obs25).sum() * S.PIXEL_HA), 2),
                "part_verses_2024_encore_verses_2025": share(hc["dump"][2024] & obs25, c25 == 3),
                "part_persistantes_encore_verses_2025": share(hc["persistent"] & obs25, c25 == 3),
                "part_extension_encore_verses_2025": share(hc["extension"] & obs25, c25 == 3),
                "part_alternance_qui_change_encore_2024_2025": share(hc["alternating"] & obs25 & obs24, (c25 == 3) != (cut_classes[2024] == 3))}
    retro = {
        "coupure": 2024, "etes": sorted(cut_classes), "fichiers_lus_pour_la_selection": [f"classes-{y}.tif" for y in sorted(cut_classes)] + ["domaine.geojson"],
        "selection_independante_de_2025": independent,
        "A": [outcome(s) for s in cut["A"]], "A_raison": cut["A_raison"], "B": [outcome(s) for s in cut["B"]],
        "metriques_A": cut["mA"], "metriques_B": cut["mB"], "C": {k: cut["C"][k] for k in ("situations_couvertes", "paires_contigues", "verses_dernier_ete_ha", "part_trois_situations")},
        "commun_avec_selection_complete": sorted(set(s["id"] for s in cut["A"]) & set(s["id"] for s in main_res["A"])),
        "limite": protocol["test_retrospectif"]["limite"],
    }

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = CASE / "output"
    tmp = CASE / "output.pending"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    retro["images"] = crops(cut["A"] + [s for s in cut["B"] if s["id"] not in {x["id"] for x in cut["A"]}], cut_classes, tmp / "test-retrospectif", step_px, "coupure2024")

    comparison = {
        "A": {"secteurs": [s["id"] for s in main_res["A"]], **main_res["mA"], "raison_incomplete": main_res["A_raison"]},
        "B": {"secteurs": [s["id"] for s in main_res["B"]], **main_res["mB"]},
        "C": main_res["C"],
        "definitions": protocol["metriques_de_comparaison"],
    }
    # blind review sheet: A and B sectors shuffled, without method or situation
    rng = np.random.default_rng(20261128)
    blind_ids = sorted({s["id"] for s in main_res["A"]} | {s["id"] for s in main_res["B"]})
    order = rng.permutation(len(blind_ids))
    blind = [(f"R{i + 1:02d}", blind_ids[j]) for i, j in enumerate(order)]
    by_id = {s["id"]: s for s in sectors}
    with (tmp / "relecture-aveugle.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["code", "longitude", "latitude", "ce_que_je_vois_en_2018", "ce_que_je_vois_en_2025", "situation_observee_P_E_T_autre", "commentaire"])
        for code, sid in blind:
            w.writerow([code, *by_id[sid]["centre_lonlat"], "", "", "", ""])

    result = {
        "calcul": run_id, "protocole": protocol["version"], "protocole_sha256": sha(protocol_path),
        "source": {"run_id": run_src, "etiquettes": summary.get("etiquettes_version"), "publication": publication and {k: publication[k] for k in ("amendement", "nature")},
                   "reference": REF_RUN},
        "periode": YEARS, "historique_indicatif": HISTORY, "grille": {"pas_m": STEP_M, "origine": [x0, y0], "epsg": 32629, "lignes": rows, "colonnes": cols,
                                                                      "forme_raster": list(shape_)},
        "situations": S.SITUATIONS, "dates_sources": {str(y): [x["date"] for x in scenes.get(str(y), [])] for y in HISTORY + YEARS},
        "selection_A": [{"rang": i + 1, "id": s["id"], "situation": s["situation_retenue"]} for i, s in enumerate(main_res["A"])],
        "selection_A_raison_incomplete": main_res["A_raison"],
        "selection_B": [{"rang": i + 1, "id": s["id"]} for i, s in enumerate(main_res["B"])],
        "comparaison": comparison, "sensibilite": sens, "test_retrospectif": retro,
        "relecture_aveugle": {"statut": "non réalisée", "feuille": "relecture-aveugle.csv", "correspondance": dict(blind)},
        "controles": checks,
        "secteurs": sectors,
    }
    # exports keep the sectors that touch the research domain (the area balance above is checked on the full grid)
    sectors = [s for s in sectors if s["surface_domaine_ha"] > 0]
    result["secteurs"] = sectors
    result["secteurs_hors_domaine_omis"] = len(main_res["sectors"]) - len(sectors)
    (tmp / "secteurs.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")

    cols_csv = ["id", "ligne", "colonne", "longitude", "latitude", "x_utm", "y_utm", "surface_totale_ha", "surface_domaine_ha",
                *[f"observable_{y}_ha" for y in YEARS], *[f"verses_{y}_ha" for y in YEARS], "premiere_observation_verses", "deja_visible_2018",
                "verses_anciennes_persistantes_ha", "persistance_moyenne", "extension_recente_ha", "vers_verses_2024_2025_ha", "observe_2024_2025_ha",
                "alternance_ha", "indice_alternance", "cause_alternance", "eligible", "raison_exclusion", "situations", "situation_principale",
                "selection_A_rang", "selection_B_rang", "methode", "protocole", "calcul", "calcul_source"]
    with (tmp / "secteurs.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(cols_csv)
        for s in sectors:
            tr = s["passages_recents"][-1] if s["passages_recents"] else {}
            w.writerow([s["id"], s["ligne"], s["colonne"], *s["centre_lonlat"], *s["centre_utm"], s["surface_totale_ha"], s["surface_domaine_ha"],
                        *[s["observable_ha"][str(y)] for y in YEARS], *[s["verses_ha"][str(y)] for y in YEARS], s["premiere_observation_verses"] or "",
                        s["deja_visible_premier_ete"], s["verses_anciennes_persistantes_ha"], "" if s["persistance_moyenne"] is None else s["persistance_moyenne"],
                        s["extension_recente_ha"], tr.get("vers_verses_ha", ""), tr.get("observe_deux_dates_ha", ""), s["alternance_ha"], s["indice_alternance"],
                        s["cause_alternance"]["nom"] if s["cause_alternance"] else "", s["eligible"], s["raison_exclusion"] or "", "".join(s["situations"]),
                        s["situation_principale"] or "", s["selection_A"] or "", s["selection_B"] or "",
                        "règles du protocole (sélection A : tours P, E, T, P, E sans contiguïté)", protocol["version"], run_id, run_src])
    feats = []
    for s in sectors:
        c0, r0, c1, r1 = s["emprise_px"]
        ring = [(x0 + c0 * 10, y0 - r0 * 10), (x0 + c1 * 10, y0 - r0 * 10), (x0 + c1 * 10, y0 - r1 * 10), (x0 + c0 * 10, y0 - r1 * 10)]
        ring = [list(map(lambda v: round(v, 7), TO_WGS(*pt))) for pt in ring]
        props = {k: s[k] for k in ("id", "surface_totale_ha", "surface_domaine_ha", "premiere_observation_verses", "deja_visible_premier_ete",
                                   "verses_anciennes_persistantes_ha", "persistance_moyenne", "extension_recente_ha", "alternance_ha", "indice_alternance",
                                   "eligible", "raison_exclusion", "situations", "situation_principale", "selection_A", "selection_B")}
        props.update({f"verses_{y}_ha": s["verses_ha"][str(y)] for y in YEARS})
        props.update({f"observable_{y}_ha": s["observable_ha"][str(y)] for y in YEARS})
        props.update({"methode": "protocole " + protocol["version"], "calcul": run_id, "calcul_source": run_src, "surfaces": "calculées en EPSG:32629"})
        feats.append({"type": "Feature", "id": s["id"], "properties": props, "geometry": {"type": "Polygon", "coordinates": [ring + [ring[0]]]}})
    (tmp / "secteurs.geojson").write_text(json.dumps({"type": "FeatureCollection", "name": "secteurs-a-reconnaitre", "features": feats}, ensure_ascii=False),
                                          encoding="utf-8", newline="\n")

    code = [Path(__file__).resolve(), ROOT / "src/nasa_in_mining/mining/secteurs.py"]
    dirty = bool(git("status", "--porcelain", "--", *[str(c.relative_to(ROOT)) for c in code], "cases/benguerir-secteurs-reconnaissance/protocole.json"))
    files = sorted(p for p in tmp.rglob("*") if p.is_file())
    man = {"calcul": run_id, "code_commit": git("rev-parse", "HEAD"), "code_dirty": dirty,
           "code": [{"path": str(c.relative_to(ROOT)).replace("\\", "/"), "sha256": sha(c)} for c in code],
           "protocole_sha256": sha(protocol_path),
           "inputs": {"calcul_source": run_src, **{n: sha(SRC / n) for n in used}, "reference": f"{REF_COMMIT}:{REF_RUN}"},
           "outputs": {str(p.relative_to(tmp)).replace("\\", "/"): sha(p) for p in files}, "duree_s": round(time.time() - t0, 1)}
    (tmp / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    if out.exists():
        shutil.rmtree(out)
    tmp.rename(out)
    print(json.dumps({"calcul": run_id, "A": comparison["A"], "B": comparison["B"],
                      "C": {k: main_res["C"][k] for k in ("situations_couvertes", "paires_contigues", "verses_dernier_ete_ha", "part_trois_situations")},
                      "controles": {"reproductible": checks["classement_reproductible"], "independant_2025": independent}}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

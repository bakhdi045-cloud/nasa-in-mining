"""French desktop section of /historique/ for the robustness study (computed results only).

1. Builds three example sheets (concordance, divergence, undetermined) from the automatic Sentinel-2 comparison, when such cases exist:
   rule fixed here, before looking at the images: summer 2024 first (then the other summers in order), study units first, the smallest
   opaque label in each category. Chips are re-read from the public Sentinel-2 COGs (cases/benguerir-opera-robustness/optique/fiches/).
2. Writes cases/benguerir-opera-robustness/site/section.html, injected at the top of the atlas by scripts/render_opera_viewer.py.
Run: python scripts/render_robustness_page.py
"""
from __future__ import annotations

import csv
from html import escape
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
CASE = ROOT / "cases/benguerir-opera-robustness"
BASE = "/historique/robustesse"


def rd(p: Path) -> list[dict]:
    return list(csv.DictReader(open(p, encoding="utf-8")))


def fr(v, d=2, sign=True) -> str:
    if v in (None, ""):
        return "—"
    s = f"{float(v):+.{d}f}" if sign else f"{float(v):.{d}f}"
    return s.replace(".", ",").replace("-", "−")


def fiches() -> list[dict]:
    units = rd(CASE / "optique/analyste/unites_et_statut_radar.csv")
    scenes = {(r["year"], r["window"]): r for r in rd(CASE / "optique/scenes.csv") if r["selected"] == "True"}
    cats = [("concordance", "Concordance", lambda u: u["stratum"].startswith("flagged") and u["optical_class"].startswith("changement")),
            ("divergence", "Divergence", lambda u: (u["stratum"].startswith("flagged") and u["optical_class"].startswith("aucun"))
             or (u["stratum"].startswith("unflagged") and u["optical_class"].startswith("changement"))),
            ("indetermine", "Cas indéterminé", lambda u: u["optical_class"].startswith("observation"))]
    years = ["2024", "2020", "2021", "2022", "2023", "2025"]
    out_dir = CASE / "optique/fiches"
    out_dir.mkdir(exist_ok=True)
    chosen = []
    for key, title, pred in cats:
        cand = sorted((u for u in units if pred(u)), key=lambda u: (years.index(u["year"]), not u["stratum"].endswith("study"), u["unit_label"]))
        if not cand:
            continue
        u = cand[0]
        png = out_dir / f"fiche_{key}.png"
        if not png.exists():
            draw(u, png)
        chosen.append({"key": key, "title": title, "unit": u, "png": f"{BASE}/optique/fiches/{png.name}"})
    (out_dir / "fiches.json").write_text(json.dumps([{**c, "unit": {k: c["unit"][k] for k in ("year", "unit_label", "stratum", "radar_direction", "optical_class", "d_ndvi", "d_b11", "clear_both_fraction", "scene_debut", "scene_fin")}} for c in chosen],
                                                    ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return chosen


def draw(u: dict, png: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import requests
    import run_optical_check as O
    items = {}
    for side in ("debut", "fin"):
        r = requests.get(f"https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a/items/{u['scene_' + side]}", timeout=60)
        r.raise_for_status()
        items[side] = r.json()
    unit = {"x0": float(u["x0"]), "y1": float(u["y1"])}
    rgbs = {side: np.dstack([O.read_unit_windows(items[side]["assets"][b]["href"], [unit], 10.0, 0, None)[0] for b in ("red", "green", "blue")]).astype(float) / 10000
            for side in ("debut", "fin")}
    lo, hi = O.stretch([rgbs["debut"], rgbs["fin"]])
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.4))
    for ax, side in zip(axes, ("debut", "fin")):
        it = items[side]
        rgb = rgbs[side]
        ax.imshow(np.clip((rgb - lo) / (hi - lo), 0, 1), interpolation="nearest")
        ax.add_patch(plt.Rectangle((11.5, 11.5), 9, 9, fill=False, ec="#ffd400", lw=1.5))
        ax.set_title(("Début d'été " if side == "debut" else "Fin d'été ") + it["properties"]["datetime"][:10], fontsize=9)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(png, dpi=120, metadata={"Software": "matplotlib"})
    plt.close(fig)


def section() -> str:
    rows = rd(CASE / "output/robustness.csv")
    summ = json.loads((CASE / "output/summary.json").read_text(encoding="utf-8"))
    main = [r for r in rows if r["threshold_db"] == "2.0" and r["comparison"] == "témoins appariés"]
    hist = {(r["year"], r["polarization"]): r for r in rows if r["threshold_db"] == "2.0" and r["comparison"] == "témoin historique filtré"}
    get = lambda y, p: next(r for r in main if r["year"] == y and r["polarization"] == p)  # noqa: E731
    v24, h24 = get("2024", "VV"), get("2024", "VH")
    b = summ["blocks"]
    trs = "".join(f"<tr><th scope='row'>{r['year']}</th><td>{r['polarization']}</td><td>{fr(r['study_pct'], 2, False)} %</td><td>{fr(r['control_pct'], 2, False)} %</td>"
                  f"<td><strong>{fr(r['difference_pp'])}</strong></td><td>[{fr(r['ci95_low_pp_1km'])} ; {fr(r['ci95_high_pp_1km'])}]</td><td>[{fr(r['ci95_low_pp_2km'])} ; {fr(r['ci95_high_pp_2km'])}]</td>"
                  f"<td>{fr(hist[(r['year'], r['polarization'])]['difference_pp'])}</td><td>{escape(r['reading_1km'])}</td></tr>" for r in sorted(main, key=lambda r: (r["year"], r["polarization"] != "VV")))
    # rain
    rain = json.loads((CASE / "pluie/summary.json").read_text(encoding="utf-8"))
    # optics
    agree = rd(CASE / "optique/accord_radar_optique.csv")
    agree_tr = "".join(f"<tr><th scope='row'>{a['year']}</th><td>{escape(a['region'])}</td><td>{a['flagged_units']}</td><td>{a['flagged_optical_change']}</td><td>{a['flagged_no_change']}</td>"
                       f"<td>{a['unflagged_units']}</td><td>{a['unflagged_optical_change']}</td><td>{a['unflagged_no_change']}</td><td>{a['agreements']}</td><td>{a['disagreements']}</td><td>{a['unobservable']}</td></tr>"
                       for a in agree)
    plates = sorted((CASE / "optique/planches").glob("*.png"))
    plates_links = " · ".join(f"<a href='{BASE}/optique/planches/{p.name}'>{p.stem.replace('planche_', 'été ').replace('_', ', planche ')}</a>" for p in plates)
    fi = fiches()
    missing_cases = [t_ for k_, t_ in (("concordance", "concordance"), ("divergence", "divergence"), ("indetermine", "cas indéterminé")) if k_ not in {c["key"] for c in fi}]
    fiche_html = "".join(
        f"<article class='fiche' id='fiche-{c['key']}' aria-labelledby='fiche-{c['key']}-t'><h4 id='fiche-{c['key']}-t'>{c['title']} · été {c['unit']['year']}</h4>"
        f"<img src='{c['png']}' alt='Unité {escape(c['unit']['unit_label'])}, Sentinel‑2 début et fin de l’été {c['unit']['year']}' loading='lazy'>"
        f"<p>Radar T154, VV, 2 dB : <strong>{'secteur signalé (' + c['unit']['radar_direction'] + ')' if c['unit']['stratum'].startswith('flagged') else 'secteur non signalé'}</strong>, "
        f"{'dans l’emprise' if c['unit']['stratum'].endswith('study') else 'dans les témoins appariés'}. Optique automatique : <strong>{escape(c['unit']['optical_class'])}</strong> "
        f"(ΔNDVI {fr(c['unit']['d_ndvi'], 3)}, ΔB11 {fr(c['unit']['d_b11'], 3)}, surface lisible sur les deux vues {fr(float(c['unit']['clear_both_fraction']) * 100 if c['unit']['clear_both_fraction'] else None, 0, False)} %). "
        f"Aucune lecture humaine.</p></article>" for c in fi)
    # T045
    t45 = rd(CASE / "t045/comparaison.csv")
    t45_tr = "".join(f"<tr><th scope='row'>{r['summer']}</th><td>{r['polarization']}</td><td>{r['orbit']}</td><td><strong>{fr(r['difference_pp'])}</strong></td>"
                     f"<td>[{fr(r['ci95_low_pp_1km'])} ; {fr(r['ci95_high_pp_1km'])}]</td><td>{escape(r['reading'])}</td></tr>" for r in t45)
    sel = rd(CASE / "t045/selection.csv")
    excluded = "; ".join(f"{r['summer']} : {escape(r['reasons'])}" for r in sel if r["admissible"] != "True") or "aucun"
    acc = rd(CASE / "t045/accord_cellules.csv")
    acc_tr = "".join(f"<tr><th scope='row'>{a['summer']}</th><td>{a['polarization']}</td><td>{escape(a['region'])}</td><td>{a['même signe sur les deux orbites']}</td><td>{a['T154 seule']}</td>"
                     f"<td>{a['T045 seule']}</td><td>{a['signes opposés']}</td><td>{fr(a['jaccard_persistent'], 3, False)}</td></tr>" for a in acc)
    def verdict(r):
        lo1, hi1, lo2, hi2 = (float(r[k]) for k in ("ci95_low_pp_1km", "ci95_high_pp_1km", "ci95_low_pp_2km", "ci95_high_pp_2km"))
        if lo1 > 0 and lo2 > 0:
            return "persiste, avec un intervalle au‑dessus de 0 pour les deux tailles de blocs"
        if lo1 > 0:
            return "persiste avec des blocs de 1 km, mais l’intervalle à blocs de 2 km contient 0 : l’excès est fragile"
        if hi1 < 0:
            return "s’inverse (déficit)"
        return "n’est plus distinguable de 0"
    others = [r for r in main if r["year"] != "2024"]
    n_def = sum(1 for r in others if float(r["ci95_high_pp_1km"]) < 0)
    n_exc = sum(1 for r in others if float(r["ci95_low_pp_1km"]) > 0)
    n_nd = len(others) - n_def - n_exc
    ans = (f"<p class='answer'><strong>Réponse.</strong> Après appariement en pente et en couverture du sol, l’excès de 2024 en VV ({fr(v24['difference_pp'])} point, IC 95 % "
           f"[{fr(v24['ci95_low_pp_1km'])} ; {fr(v24['ci95_high_pp_1km'])}] à 1 km, [{fr(v24['ci95_low_pp_2km'])} ; {fr(v24['ci95_high_pp_2km'])}] à 2 km) {verdict(v24)}. "
           f"En VH ({fr(h24['difference_pp'])} point, [{fr(h24['ci95_low_pp_1km'])} ; {fr(h24['ci95_high_pp_1km'])}] à 1 km, [{fr(h24['ci95_low_pp_2km'])} ; {fr(h24['ci95_high_pp_2km'])}] à 2 km), il {verdict(h24)}. "
           f"Sur les dix autres combinaisons été × polarisation : {n_def} déficits, {n_nd} écarts non distinguables de 0, {n_exc} excès. "
           f"Analyse rétrospective : l’écart de 2024 était déjà connu avant ce protocole.</p>")
    return f"""
<section id="robustesse" aria-labelledby="robustesse-titre" class="robust">
<style>
 .robust {{ background:#fff; border:1px solid #c1caca; border-radius:.4rem; padding:1rem 1.2rem; margin:0 0 1.5rem; }}
 .robust h2 {{ font-size:1.45rem; margin:.2rem 0 .6rem; }} .robust h3 {{ margin:1.4rem 0 .5rem; font-size:1.15rem; }}
 .robust figure {{ border:0; padding:0; }} .robust figure img {{ max-height:none; width:100%; background:#fff; }}
 .robust .answer {{ background:#eef5f8; border-left:4px solid #154f72; padding:.6rem .8rem; }}
 .robust nav a:focus, .robust a:focus, .robust summary:focus {{ outline:3px solid #f0a400; outline-offset:2px; }}
 .robust table {{ font-size:.9rem; }} .robust .fiches {{ display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:1rem; }}
 .robust .fiche {{ border:1px solid #c1caca; border-radius:.3rem; padding:.6rem; }} .robust .fiche img {{ width:100%; }}
 .robust .small {{ color:#495862; font-size:.88rem; }}
</style>
<p class="small"><a href="/resultats">Vue d’ensemble de tous les résultats publiés</a></p>
<h2 id="robustesse-titre">L’écart observé en 2024 persiste‑t‑il avec des témoins comparables ?</h2>
<nav aria-label="Sections de la robustesse"><a href="#rob-figure">Six étés</a> <a href="#rob-temoins">Témoins</a> <a href="#rob-optique">Sentinel‑2</a> <a href="#rob-pluie">Pluie</a> <a href="#rob-t045">Seconde géométrie</a> <a href="#rob-fiches">Fiches</a> <a href="#atlas">Atlas des cartes</a></nav>
<figure id="rob-figure">
 <img src="{BASE}/output/figure_six_etes.png" alt="Graphique des six étés : écart de part de cellules à changement persistant entre l’emprise et les témoins appariés, VV et VH, avec intervalles à 95 % et repère à zéro">
 <figcaption class="small">Point rouge : emprise − témoins appariés (seuil 2 dB). Trait foncé : IC 95 % par blocs spatiaux de 1 km ({b['1000']['n_study_blocks']} blocs dans l’emprise, {b['1000']['n_control_blocks']} dans les témoins) ; bande claire : blocs de 2 km ({b['2000']['n_study_blocks']} et {b['2000']['n_control_blocks']}).
 Cercle vert : écart au témoin historique filtré (sans intervalle). Tirets gris : chaque secteur témoin seul. <a href="{BASE}/output/figure_six_etes.svg">SVG</a> · <a href="{BASE}/output/robustness.csv">CSV complet (seuils 1,5 / 2 / 2,5 dB)</a></figcaption>
</figure>
{ans}
<details><summary>Tableau à 2 dB</summary>
<table><caption class="small">Part de cellules à changement persistant sur la partie comparée de l’emprise ({fr(summ['study_matched_km2'], 2, False)} km², {fr(summ['study_unmatched_km2'], 3, False)} km² sans équivalent extérieur) et dans les témoins appariés ({fr(summ['control_matched_km2'], 0, False)} km²).</caption>
<thead><tr><th scope="col">Été</th><th scope="col">Pol.</th><th scope="col">Emprise</th><th scope="col">Témoins appariés</th><th scope="col">Écart (pp)</th><th scope="col">IC 95 % (1 km)</th><th scope="col">IC 95 % (2 km)</th><th scope="col">Écart au témoin historique filtré</th><th scope="col">Lecture</th></tr></thead><tbody>{trs}</tbody></table></details>
<h3 id="rob-temoins">Témoins appariés</h3>
<figure><img src="{BASE}/output/maps/temoins_apparies.png" alt="Carte des huit secteurs témoins appariés autour de l’emprise de Benguerir" loading="lazy">
<figcaption class="small">Huit secteurs de 45° entre 1 et 10 km de l’emprise, hors emprises minières publiques (OSM, Maus et al. 2022) et marge de 500 m, hors bâti et eau WorldCover 2020 (+90 m). Appariement exact sur 12 strates couverture du sol × pente (Copernicus DEM GLO‑30, ESA WorldCover 2020), sans utiliser les variations radar. Pente moyenne : emprise {fr(summ['balance']['study_matched']['slope_mean'], 1, False)}°, témoins repondérés {fr(summ['balance']['matched_controls_reweighted']['slope_mean'], 1, False)}°, témoin historique filtré {fr(summ['balance']['historical_control_screened']['slope_mean'], 1, False)}°.
<a href="{BASE}/output/strata.csv">Strates</a> · <a href="{BASE}/output/rasters/controls.tif">GeoTIFF des témoins</a></figcaption></figure>
<h3 id="rob-optique">Confrontation à Sentinel‑2</h3>
<p>Unités de 90 m tirées au hasard (15 par catégorie et par été) parmi les secteurs signalés et non signalés en VV à 2 dB, dans l’emprise et dans les témoins. Vues Sentinel‑2 L2A de début et de fin d’été, nuages et ombres masqués (SCL). <strong>Aucune lecture visuelle : seules les comparaisons automatiques NDVI et SWIR (B11) sont comptées</strong>, avec un seuil au 95e centile des unités témoins non signalées du même été.</p>
<details><summary>Accord radar / optique automatique, par été</summary><table><thead><tr><th scope="col">Été</th><th scope="col">Zone</th><th scope="col">Signalées</th><th scope="col">dont changement</th><th scope="col">dont aucun changement</th><th scope="col">Non signalées</th><th scope="col">dont changement</th><th scope="col">dont aucun changement</th><th scope="col">Accords</th><th scope="col">Désaccords</th><th scope="col">Inobservables</th></tr></thead><tbody>{agree_tr}</tbody></table></details>
<p class="small">Planches en aveugle (statut radar masqué) : {plates_links}.</p>
<h3 id="rob-pluie">Contexte pluviométrique</h3>
<figure><img src="{BASE}/pluie/figure_pluie_radar.png" alt="Pluie IMERG quotidienne et médiane de la variation radar dans l’emprise et les témoins, étés 2020 à 2025" loading="lazy">
<figcaption class="small">IMERG (NASA POWER, jours UTC, cellule 0,1° ≈ 10 km). Cumuls 72 h avant les 46 passages : de {fr(rain['rain_72h_mm_range'][0], 1, False)} à {fr(rain['rain_72h_mm_range'][1], 2, False)} mm ; aucune valeur manquante. Co‑variation entre dates successives : « ensemble » {sum(v.get('ensemble', 0) for v in rain['covariation_counts'].values())} fois, « localisée » {sum(v.get('localisée', 0) for v in rain['covariation_counts'].values())} fois, le reste mixte ou faible. Les fichiers GES DISC demi‑horaires n’étaient pas accessibles (licence non acceptée sur le compte). <a href="{BASE}/pluie/pluie_acquisitions.csv">CSV par acquisition</a> · <a href="{BASE}/pluie/covariation.csv">co‑variation</a></figcaption></figure>
<h3 id="rob-t045">Seconde géométrie de visée : T045 (ascendante, soir)</h3>
<p>Sentinel‑1A T045, traité séparément avec la même méthode, sur les cellules observables par les deux orbites. Étés exclus : {excluded}. Le pilote Sentinel‑1C de 2025 reste un cas séparé. <a href="{BASE}/t045/dates_appariees.csv">Dates appariées</a> · <a href="{BASE}/t045/selection.csv">sélection motivée</a></p>
<details><summary>Écarts emprise − témoins appariés par orbite</summary><table><thead><tr><th scope="col">Été</th><th scope="col">Pol.</th><th scope="col">Orbite</th><th scope="col">Écart (pp)</th><th scope="col">IC 95 % (1 km)</th><th scope="col">Lecture</th></tr></thead><tbody>{t45_tr}</tbody></table></details>
<details><summary>Localisation des cellules persistantes (accord par cellule)</summary><table><thead><tr><th scope="col">Été</th><th scope="col">Pol.</th><th scope="col">Zone</th><th scope="col">Même signe</th><th scope="col">T154 seule</th><th scope="col">T045 seule</th><th scope="col">Signes opposés</th><th scope="col">Jaccard</th></tr></thead><tbody>{acc_tr}</tbody></table></details>
<figure><img src="{BASE}/t045/carte_accord_divergence.png" alt="Cartes d’accord et de divergence des cellules persistantes entre les orbites T154 et T045, VV" loading="lazy"></figure>
<h3 id="rob-fiches">Fiches d’exemples</h3>
<p class="small">Choix déterministe (été 2024 d’abord, unités de l’emprise d’abord, plus petit identifiant opaque) parmi les cas effectivement observés par la comparaison automatique.</p>
<div class="fiches">{fiche_html}</div>
{"<p class='small'>Situation non observée dans l’échantillon : " + ", ".join(missing_cases) + ("" if "cas indéterminé" not in missing_cases else " (toutes les unités tirées étaient lisibles sur les deux vues)") + "." + "</p>" if missing_cases else ""}
<p class="small"><strong>Ce que mesure l’étude.</strong> Une mesure radar descriptive (rétrodiffusion OPERA RTC‑S1), sa corroboration partielle par une seconde géométrie et des indices optiques automatiques, et un contexte de pluie régional. Les causes des changements (travaux, humidité, végétation, rugosité, arrosage) restent indéterminées. L’emprise est une emprise de recherche cartographiée (OSM), pas un contour officiel ; aucune donnée OCP, aucune validation terrain.</p>
</section>
"""


def main() -> None:
    out = CASE / "site"
    out.mkdir(exist_ok=True)
    (out / "section.html").write_text(section(), encoding="utf-8", newline="\n")
    print("written", out / "section.html")


if __name__ == "__main__":
    main()

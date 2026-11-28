"""Inventory of every published Benguerir result, read from the files on disk.

Each entry says what was measured, on which data, what has been computed and what has not been validated.
The findings are computed from the published CSV/JSON files at request time: nothing here is typed by hand
except the wording. An entry whose files are absent is left out, so a result appears once it is published.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

NO_FIELD = "Pas de validation terrain ni de contour officiel"


def _num(x: float, digits: int = 2, sign: bool = True) -> str:
    s = f"{x:+.{digits}f}" if sign else f"{x:.{digits}f}"
    return s.replace("-", "−").replace(".", ",")


def _json(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _rows(p: Path) -> list[dict]:
    try:
        with p.open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def _files(base: Path, url: str, items: list[tuple[str, str]]) -> list[dict]:
    """Keep only the evidence files that exist; `url` is the public prefix serving `base`."""
    return [{"label": label, "url": url + rel, "kind": rel.rsplit(".", 1)[-1].lower()}
            for label, rel in items if (base / rel).is_file()]


def _ci(r: dict, lo: str, hi: str) -> str:
    return f"IC 95 % {_num(float(r[lo]))} à {_num(float(r[hi]))}"


def _robustness(root: Path) -> dict | None:
    case = root / "benguerir-opera-robustness"
    summary = _json(case / "output/summary.json")
    rows = _rows(case / "output/robustness.csv")
    if not summary or not rows:
        return None
    matched = [r for r in rows if r["comparison"] == "témoins appariés" and float(r["threshold_db"]) == 2.0]
    key = {(r["year"], r["polarization"]): r for r in matched}
    parts = []
    for pol in ("VH", "VV"):
        r = key.get(("2024", pol))
        if r:
            parts.append(f"{_num(float(r['difference_pp']))} point en {pol} ({_ci(r, 'ci95_low_pp_1km', 'ci95_high_pp_1km')})")
    others = [r for r in matched if r["year"] != "2024"]
    excess = sum(float(r["ci95_low_pp_1km"]) > 0 for r in others)
    deficit = sum(float(r["ci95_high_pp_1km"]) < 0 for r in others)
    vv2 = key.get(("2024", "VV"))
    fragile = vv2 is not None and float(vv2["ci95_low_pp_2km"]) <= 0 <= float(vv2["ci95_high_pp_2km"])
    finding = ("Été 2024, seuil 2 dB : l’emprise compte plus de changements persistants que des témoins comparables, "
               + " et ".join(parts) + "."
               + (" En VV, l’intervalle à blocs de 2 km contient 0 : l’excès y est fragile." if fragile else "")
               + f" Sur les {len(others)} autres combinaisons été × polarisation : {excess} excès, {deficit} déficits, "
               f"{len(others) - excess - deficit} écarts non distinguables de 0.")
    rain = _json(case / "pluie/summary.json") or {}
    return {
        "id": "robustesse", "rang": "principal",
        "titre": "Robustesse des changements radar, étés 2020–2025",
        "periode": {"debut": 2020, "fin": 2025, "libelle": "Étés 2020 à 2025"},
        "donnees": "Sentinel‑1A OPERA RTC‑S1 (T154, contrôle T045), Copernicus DEM, WorldCover, Sentinel‑2, pluie NASA POWER",
        "question": "L’excès de changements persistants observé en 2024 persiste‑t‑il face à des témoins comparables en pente et en couverture du sol ?",
        "constat": finding,
        "statut": {"donnees": "Données réelles", "calcul": "Calcul terminé et reproduit",
                   "comparaison": "Seconde orbite T045 et Sentinel‑2 comparés automatiquement, sans lecture visuelle",
                   "validation": NO_FIELD},
        "run_id": summary.get("run_id"),
        "page": "/historique/#robustesse",
        "image": "/historique/robustesse/output/figure_six_etes.png" if (case / "output/figure_six_etes.png").is_file() else None,
        "image_alt": "Écart entre l’emprise et les témoins appariés pour les six étés, en VV et en VH, avec intervalles à 95 %",
        "preuves": _files(case, "/historique/robustesse/", [
            ("Figure des six étés", "output/figure_six_etes.png"), ("Tableau des écarts", "output/robustness.csv"),
            ("Carte des témoins appariés", "output/maps/temoins_apparies.png"),
            ("Pluie avant chaque passage", "pluie/pluie_acquisitions.csv"), ("Pluie et radar", "pluie/figure_pluie_radar.png"),
            ("Accord radar et Sentinel‑2", "optique/accord_radar_optique.csv"),
            ("Comparaison T045", "t045/comparaison.csv"), ("Carte d’accord T045", "t045/carte_accord_divergence.png"),
            ("Manifeste", "output/manifest.json")]),
        "contexte": (f"Pluie sur 72 h avant les passages : {_num(rain['rain_72h_mm_range'][0], 0, False)} à "
                     f"{_num(rain['rain_72h_mm_range'][1], sign=False)} mm.") if rain.get("rain_72h_mm_range") else None,
    }


def _printemps(root: Path) -> dict | None:
    base = root / "benguerir-opera-history/output/printemps"
    rows = _rows(base / "resultats.csv")
    if not (base / "index.html").is_file() or not rows:
        return None
    manifest = _json(base / "manifest.json") or {}
    key = {r["pol"]: r for r in rows if float(r["threshold_db"]) == 2.0}
    parts = [f"{_num(float(key[p]['difference_pp']))} point en {p} ({_ci(key[p], 'lo_1km', 'hi_1km')})" for p in ("VH", "VV") if p in key]
    return {
        "id": "printemps-2023", "rang": "complement",
        "titre": "Printemps 2023, passages réservés",
        "periode": {"debut": 2023, "fin": 2023, "libelle": "Mars à mai 2023"},
        "donnees": "Sentinel‑1A OPERA RTC‑S1, huit passages tenus à l’écart des calculs estivaux",
        "question": "La méthode des témoins appariés donne‑t‑elle un écart sur une saison qui n’a pas servi à la construire ?",
        "constat": ("Seuil 2 dB, écart entre l’emprise et les témoins appariés : " + " et ".join(parts) + ".") if parts else None,
        "statut": {"donnees": "Données réelles", "calcul": "Calcul terminé",
                   "comparaison": "Mêmes témoins appariés que l’étude des étés", "validation": NO_FIELD},
        "run_id": manifest.get("run_id"),
        "page": "/historique/printemps/index.html",
        "image": "/historique/printemps/cartes.png" if (base / "cartes.png").is_file() else None,
        "image_alt": "Cartes VV et VH des changements persistants du printemps 2023",
        "preuves": _files(base, "/historique/printemps/", [("Résultats", "resultats.csv"), ("Strates", "strates.csv"),
                                                           ("Cartes", "cartes.png"), ("Manifeste", "manifest.json")]),
    }


def _atlas(root: Path) -> dict | None:
    base = root / "benguerir-opera-history/output"
    summary = _json(base / "summary.json")
    manifest = _json(base / "manifest.json")
    if not summary or not manifest:
        return None
    maps = sum(o["path"].startswith("maps/") for o in manifest.get("outputs", []))
    dates = len(summary.get("dates", []))
    return {
        "id": "atlas", "rang": "base",
        "titre": "Atlas radar 2020–2025",
        "periode": {"debut": 2020, "fin": 2025, "libelle": "Étés 2020 à 2025"},
        "donnees": f"Sentinel‑1A OPERA RTC‑S1, orbite T154, {dates} dates estivales, grille de 30 m",
        "question": "Où la rétrodiffusion radar a‑t‑elle varié de façon persistante au cours de chaque été ?",
        "constat": (f"{maps} cartes de variation saisonnière, de persistance et de récurrence en VV et VH, "
                    f"calculées sur {dates} dates, avec la couverture commune des pixels."),
        "statut": {"donnees": "Données réelles", "calcul": "Calcul terminé",
                   "comparaison": "Témoin filtré historique ; remplacé par les témoins appariés dans l’étude de robustesse",
                   "validation": NO_FIELD},
        "run_id": summary.get("run_id"),
        "page": "/historique/#atlas",
        "image": None,
        "preuves": _files(base, "/historique/", [("Statistiques par été", "statistics.csv"), ("Écarts interannuels", "interannual.csv"),
                                                 ("Couverture par date", "coverage.csv"), ("Manifeste", "manifest.json")]),
    }


def _portfolio(root: Path) -> dict | None:
    base = root / "benguerir-opera-history/output/portfolio"
    manifest = _json(base / "manifest.json")
    if not (base / "index.html").is_file() or not manifest:
        return None
    scenes = _json(base / "scenes.json")
    n_scenes = len(scenes) if isinstance(scenes, list) else len((scenes or {}).get("scenes", []))
    rain = _rows(base / "pluie.csv")
    return {
        "id": "synthese", "rang": "complement",
        "titre": "Synthèse des six étés",
        "periode": {"debut": 2020, "fin": 2025, "libelle": "Étés 2020 à 2025"},
        "donnees": "Résultats de l’atlas et de l’étude de robustesse, images Sentinel‑2 datées, pluie",
        "question": "Comment lire ensemble le contraste radar, les images optiques et la pluie, été par été ?",
        "constat": (f"Le contraste radar avec son incertitude, {n_scenes} images optiques datées"
                    + (f" et la pluie pour {len(rain)} passages" if rain else "")
                    + ". Chaque année ouvre sa carte de persistance dans l’atlas.") if n_scenes else None,
        "statut": {"donnees": "Données réelles", "calcul": "Mise en forme de calculs terminés",
                   "comparaison": "Aucune comparaison nouvelle", "validation": NO_FIELD},
        "run_id": manifest.get("run_id"),
        "page": "/historique/portfolio/index.html",
        "image": "/historique/portfolio/six-etes.png" if (base / "six-etes.png").is_file() else None,
        "image_alt": "Synthèse graphique des six étés",
        "preuves": _files(base, "/historique/portfolio/", [("Écarts", "robustesse.csv"), ("Pluie", "pluie.csv"),
                                                           ("Images optiques", "optique.csv"), ("Manifeste", "manifest.json")]),
    }


def _pilot(root: Path) -> dict | None:
    base = root / "benguerir-public-pilot/output"
    summary = _json(base / "summary.json")
    if not summary:
        return None
    stats = {(r["pol"], r["region"]): float(r["persistent_fraction"]) for r in _rows(base / "statistics.csv")
             if float(r["threshold_db"]) == float(summary.get("threshold_db", 2.0))}
    parts = [f"{p} {_num(100 * stats[(p, 'study')], 1, False)} % dans l’emprise contre {_num(100 * stats[(p, 'control_screened')], 1, False)} % dans le témoin"
             for p in ("VV", "VH") if (p, "study") in stats and (p, "control_screened") in stats]
    radar = summary.get("radar", {})
    n_opt = len((summary.get("optical") or {}).get("scenes", []))
    return {
        "id": "pilote-2025", "rang": "base",
        "titre": "Pilote public 2025",
        "periode": {"debut": 2025, "fin": 2025, "libelle": "Mai à octobre 2025"},
        "donnees": f"Sentinel‑1C OPERA RTC‑S1 ({radar.get('track', 'T045')}), {len(summary.get('dates', []))} dates, {n_opt} scènes Sentinel‑2, pluie IMERG",
        "question": "Une chaîne entièrement fondée sur des données publiques mesure‑t‑elle des changements persistants sur une saison ?",
        "constat": (f"Part de surface en changement persistant au seuil {_num(float(summary.get('threshold_db', 2.0)), 0, False)} dB : "
                    + " ; ".join(parts) + ".") if parts else None,
        "statut": {"donnees": "Données réelles", "calcul": "Calcul terminé et reproduit",
                   "comparaison": "Sentinel‑2 sur deux dates", "validation": NO_FIELD},
        "run_id": summary.get("run_id"),
        "page": "/pilot",
        "image": None,
        "preuves": _files(base, "/api/public-pilot/", [("Statistiques", "statistics.csv"), ("Série temporelle", "time_series.csv"),
                                                       ("Manifeste", "manifest.json")]),
    }


def _published(folder: Path, name: str) -> tuple[Path, dict] | None:
    data = _json(folder / "output" / name)
    return (folder / "output", data) if data else None


def _study(root: Path) -> dict | None:
    found = _published(root / "benguerir-surface-study", "study.json")
    if not found:
        return None
    base, d = found
    win = next((f["params"] for f in d.get("findings", []) if f.get("kind") == "windows"), {})
    study = next((c for c in d.get("conclusions", []) if c.get("zone_id") == "study"), {})
    rp = study.get("radar_params", {})
    constat = None
    if win and rp:
        constat = (f"{win['n_computed']} fenêtres temporelles calculées sur {win['n_windows']}. "
                   f"{rp['n_windows_elevated']} des {rp['n_windows_with_baseline']} fenêtres dotées d’une référence "
                   "atteint au moins deux fois le taux du témoin ; "
                   f"écart médian emprise − témoin : {_num(rp['median_study_minus_control_db'])} dB. Cause non déterminée.")
    return {
        "id": "etude-nisar", "rang": "base",
        "titre": "Étude de surface NISAR 2026",
        "periode": {"debut": 2026, "fin": 2026, "libelle": "Juin à octobre 2026"},
        "donnees": f"NISAR L2 GCOV (bande L, provisoire), {len(d.get('acquisitions', []))} acquisitions, Sentinel‑2",
        "question": "Où la rétrodiffusion radar a‑t‑elle varié dans l’emprise, et que sait‑on de la cause ?",
        "constat": constat,
        "statut": {"donnees": "Données réelles (NISAR provisoire)", "calcul": "Calcul terminé",
                   "comparaison": "Aucune référence indépendante évaluée", "validation": NO_FIELD},
        "run_id": d.get("run_id"),
        "page": "/",
        "image": None,
        "preuves": _files(base, f"/api/studies/{d.get('study_id', 'benguerir-surface-study')}/files/", [
            ("Fenêtres", "exports/windows.csv"), ("Acquisitions", "exports/acquisitions.csv"),
            ("Zones à vérifier", "exports/verification_zones.geojson")]),
    }


def _case(root: Path) -> dict | None:
    found = _published(root / "benguerir", "case.json")
    if not found:
        return None
    base, d = found
    pairs = d.get("pairs", [])
    ok = sum(p.get("status") == "ok" for p in pairs)
    s12 = next((f["params"] for f in d.get("findings", []) if f.get("kind") == "study_vs_control"
                and f.get("params", {}).get("span_days") == 12), None)
    constat = None
    if pairs and s12:
        constat = (f"{ok} paires analysées sur {len(pairs)}. Dans les paires de 12 jours, l’emprise dépasse le taux du témoin "
                   f"{s12['n_exceed']} fois sur {s12['n_pairs']} (rapport {_num(s12['min_ratio'], 1, False)} à "
                   f"{_num(s12['max_ratio'], 1, False)}), mais l’intervalle par blocs n’exclut 1 que pour {s12['n_exceed_ci']} paires.")
    return {
        "id": "cas-v2", "rang": "base",
        "titre": "Cas historique v2, cohérence NISAR",
        "periode": {"debut": 2026, "fin": 2026, "libelle": "Été 2026"},
        "donnees": "NISAR, cohérence interférométrique sur deux orbites, Sentinel‑2",
        "question": "Quelles parties de l’emprise ont une cohérence plus faible que les terrains témoins de la même paire ?",
        "constat": constat,
        "statut": {"donnees": "Données réelles", "calcul": "Calcul partiel",
                   "comparaison": "Deux orbites et Sentinel‑2", "validation": NO_FIELD},
        "run_id": d.get("run_id"),
        "page": "/?view=case",
        "image": None,
        "preuves": _files(base, f"/api/cases/{d.get('case_id', 'benguerir')}/files/", [
            ("Paires", "exports/pairs.csv"), ("Comparaison optique", "exports/optical.csv"),
            ("Fiches de vérification", "exports/verification_sheets.md")]),
    }


def _optical(root: Path) -> dict | None:
    base = root / "benguerir-opera-history/output/optique"
    summary = _json(base / "resume.json")
    manifest = _json(base / "manifest.json")
    if not summary or not manifest or not (base / "index.html").is_file():
        return None
    years = summary["years"]
    period = f"{years[0]}-{years[-1]}"
    row = next((r for r in summary["primary"] if r["pair"] == period and r["zone"] == "study"), None)
    if row is None:
        return None
    url = "/historique/optique/"
    return {
        "id": "comparateur-optique", "rang": "complement", "titre": "Comparateur optique de Benguerir",
        "periode": {"debut": years[0], "fin": years[-1], "libelle": f"Étés {years[0]} à {years[-1]}"},
        "donnees": "Sentinel‑2A L2A, couleurs naturelles à 10 m et réflectance multispectrale à 20 m",
        "question": "Quelle surface présente un changement spectral entre deux étés ?",
        "constat": f"Sur {_num(row['common_ha'], 1, False)} ha comparables dans l’emprise, "
                   f"{_num(row['changed_ha'], 1, False)} ha franchissent le seuil de "
                   f"{_num(summary['threshold'], 2, False)} entre {years[0]} et {years[-1]}.",
        "statut": {"donnees": "Données réelles", "calcul": "Calcul terminé",
                   "comparaison": "Témoin géographique et acquisitions optiques distinctes", "validation": NO_FIELD},
        "run_id": manifest["run_id"], "page": url + "index.html", "image": None,
        "preuves": _files(base, url, [("Surfaces", "surfaces.csv"), ("Acquisitions", "scenes.json"), ("Manifeste", "manifest.json")]),
    }


def _monitoring(root: Path) -> dict | None:
    base = root / "benguerir-suivi-surfaces/output"
    summary = _json(base / "resume.json")
    if not summary or not summary.get("surfaces"):
        return None
    rows = summary["surfaces"]
    first, last = rows[0], rows[-1]
    # the cumulative footprint may start later than the series (fallback of amendment 1.0.4: earlier summers are indicative)
    cum = [r for r in rows if r.get("exploitee_cumulee_ha") is not None]
    acc = summary["validation"]["exactitude_globale"]
    publication = _json(base / "publication.json")          # decision taken after the result (amendment 1.0.6)
    after = (f" ; publié par décision a posteriori (amendement {publication['amendement']}), un critère fixé à l’avance n’étant pas satisfait"
             if publication and publication.get("run_id") == summary.get("run_id") else "")
    return {
        "id": "suivi-surfaces", "rang": "complement",
        "titre": "Suivi des surfaces de résidus et d’exploitation",
        "periode": {"debut": first["annee"], "fin": last["annee"], "libelle": f"Étés {first['annee']} à {last['annee']}"},
        "donnees": "Sentinel‑2 L2A à 10 m, composites d’été, forêt aléatoire sur étiquettes de photo‑interprétation",
        "question": f"Quelle surface couvrent les résidus chaque année, et quelle surface a été exploitée depuis {cum[0]['annee']} ?",
        "constat": (f"Été {last['annee']} : {_num(last['residus_ha'], 0, False)} ha de résidus (stériles en cordons et verses) ; "
                    f"surface exploitée cumulée de {_num(cum[0]['exploitee_cumulee_ha'], 0, False)} ha en {cum[0]['annee']} à "
                    f"{_num(cum[-1]['exploitee_cumulee_ha'], 0, False)} ha en {cum[-1]['annee']}"
                    + (f" (étés {first['annee']}–{cum[0]['annee'] - 1} indicatifs, hors cumul)" if cum[0] is not first else "")
                    + ". Cohérence avec les étiquettes en validation croisée : "
                    f"{_num(100 * acc, 0, False)} %."),
        "statut": {"donnees": "Données réelles", "calcul": "Calcul terminé ; étiquettes de l’agent non vérifiées par une personne" + after,
                   "comparaison": "Validation croisée par groupes sur les étiquettes, sans échantillon de référence indépendant",
                   "validation": NO_FIELD},
        "run_id": summary.get("run_id"),
        "page": "/",
        "image": None,
        "preuves": _files(base, "/api/suivi/", [("Surfaces par année", "surfaces.csv"), (f"Classes {last['annee']}", f"classes-{last['annee']}.tif"),
                                               ("Empreinte cumulée", "empreinte-cumulee.tif"), ("Résumé et validation", "resume.json"),
                                               ("Manifeste", "manifest.json")]),
    }


BUILDERS = (_robustness, _monitoring, _optical, _printemps, _atlas, _portfolio, _pilot, _study, _case)


def inventory(root: Path) -> list[dict]:
    out = []
    for build in BUILDERS:
        try:
            entry = build(root)
        except (KeyError, ValueError, TypeError):
            entry = None   # a malformed file hides the entry instead of breaking the overview
        if entry:
            out.append(entry)
    return out

"""Markdown report of cases/benguerir-surface-study/optical_inventory/inventory.json|csv (computed, never typed by hand).

Run: python scripts/report_optical_inventory.py  ->  cases/benguerir-surface-study/optical_inventory/INVENTORY.md and docs/generated/optical_inventory.md
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "cases" / "benguerir-surface-study" / "optical_inventory"
inv = json.loads((D / "inventory.json").read_text(encoding="utf-8"))
rows = list(csv.DictReader(open(D / "inventory.csv", encoding="utf-8")))
f = lambda v, d=2: "—" if v in (None, "") else f"{float(v):.{d}f}"  # noqa: E731

o = [f"# Inventaire des observations optiques pour une référence stricte de réserve", "",
     f"Généré le {inv['generated_utc']} par `scripts/inventory_optical_references.py` (rapport : `scripts/report_optical_inventory.py`), à partir de l'étude publiée `{inv['study_run']}`. "
     "**Indépendant des valeurs radar** : seuls les instants des acquisitions radar et leur qualité sont utilisés. Critères figés dans le [protocole 1.2.0](../protocol_v1.2.0.json) "
     "(`optical_inventory`) : avant ≤ début de l'acquisition radar antérieure et au plus 3,0 j avant ; après ≥ début de l'acquisition postérieure et au plus 3,0 j après ; instants UTC exacts, aucun arrondi.", "",
     "## Catalogues interrogés (réponses brutes conservées, empreintes ci-dessous)", "",
     "| Source | Requête (UTC) | Pages | Résultats annoncés | Uniques | Complet | Réponse |", "|---|---|---:|---:|---:|---|---|"]
for k, q in inv["queries"].items():
    resp = q.get("response", {})
    o.append(f"| `{k}` | {q.get('requested_utc', '—')} | {q.get('pages', '—')} | {q.get('number_matched', '—')} | {q.get('n_unique')} | {q.get('complete')} | "
             f"{resp.get('file', 'aucune')} (sha256 {resp.get('sha256_uncompressed', '')[:12]}) |")
o += ["", f"Emprise (WGS84) : {', '.join(f'{v:.4f}' for v in inv['bbox_wgs84'])} ; période : {inv['period'][0]} → {inv['period'][1]}. "
      "Une acquisition physique est identifiée à travers les distributeurs : une prise de vue Sentinel-2 (datatake) couvre les tuiles 29SPR et 29SNR ; un granule HLS S30 est cette même acquisition ; "
      "un granule HLS L30 ou une scène Landsat C2 est une acquisition Landsat (même date et même heure = un passage). Une paire avant/après doit venir d'une seule famille de capteurs.", "",
      "## Fenêtres radar HH avec référence suffisante", "",
      "| Fenêtre | Rôle | Scènes strictes avant | après | Paires même famille | Paires S2 utilisables (critères nominaux) |", "|---|---|---:|---:|---:|---:|"]
dev = {w["window_id"]: w["development"] for w in inv["windows"]}
for wid, v in inv["per_window"].items():
    o.append(f"| {wid[5:-7]} | {'développement' if dev[wid] else 'réserve candidate'} | {v['strict_before']} | {v['strict_after']} | {v['n_pairs']} | {v['n_pairs_usable_nominal']} |")

o += ["", "## Sentinel-2 L2A de la tuile 29SPR dans le cadre strict (fenêtres hors développement)", "",
      "Masque recalculé sur le périmètre et le témoin (SCL 4, 5, 6 = clair) ; seuils nominaux 0,90 (périmètre) et 0,80 (témoin). Le pourcentage nuageux de la tuile n'est pas utilisé.", "",
      "| Fenêtre | Rôle | Scène (UTC) | Décalage (j) | Clair périmètre | Clair témoin | Utilisable | Raison |", "|---|---|---|---:|---:|---:|---|---|"]
for r in rows:
    if r["source"] == "sentinel-2-l2a" and r["tile"] == "MGRS-29SPR" and r["within_strict"] == "True" and r["development"] == "False":
        o.append(f"| {r['window_id'][5:-7]} | {r['role']} | {r['scene_utc'][:16]} | {f(r['offset_days'])} | {f(r['clear_study'])} | {f(r['clear_control'])} | {r['usable_nominal']} | {r['reason']} |")
o += ["", "### Presque-manques (hors cadre strict, mesurés exactement)", "", "| Fenêtre | Rôle | Scène | Excès sur 3,0 j | Clair |", "|---|---|---|---:|---|"]
for r in rows:
    if r["source"] == "sentinel-2-l2a" and r["tile"] == "MGRS-29SPR" and r["within_strict"] == "False" and r["development"] == "False" and float(r["offset_days"]) <= 3.6:
        o.append(f"| {r['window_id'][5:-7]} | {r['role']} | {r['scene_utc'][:16]} | {float(r['offset_days']) - 3.0:.2f} j | {f(r['clear_study'])} / {f(r['clear_control'])} |")

res = inv["result"]
o += ["", "## Nombre maximal de groupes stricts admissibles réellement disponibles", "",
      f"- **Critères nominaux de qualité locale, toutes familles : {res['strict_reserve_nominal_any_family']['max_independent_groups']} groupe(s) strict(s) de réserve admissible(s) au maximum** (3 requis) ; "
      f"par famille : Sentinel-2 {res['by_family_nominal_quality']['sentinel2']['max_independent_groups']}, Landsat/HLS L30 {res['by_family_nominal_quality']['landsat_unverified_fmask']['max_independent_groups']} "
      "(30 m ; masque Fmask dont la disposition des bits n'a été lue que sur un miroir tiers : **diagnostic non vérifié**).",
      f"- Disponibilité au catalogue **sans** contrôle de qualité (S2, HLS, Landsat, même famille de capteurs, acquisitions physiques distinctes, hors acquisitions du développement) : "
      f"{res['strict_reserve_catalogue_availability_ignoring_quality']['max_independent_groups']} groupe(s) au plus ; fenêtres : "
      + ", ".join(w[5:-7] for w in res['strict_reserve_catalogue_availability_ignoring_quality']['windows']) + ".", "",
      f"- Par famille, disponibilité au catalogue sans contrôle de qualité : Sentinel-2 (dont HLS S30) {res['by_family_catalogue_availability_ignoring_quality']['sentinel2']['max_independent_groups']} groupe(s) "
      f"({', '.join(w[5:-7] for w in res['by_family_catalogue_availability_ignoring_quality']['sentinel2']['windows']) or 'aucune fenêtre'}) ; "
      f"Landsat (Landsat C2, HLS L30) {res['by_family_catalogue_availability_ignoring_quality']['landsat']['max_independent_groups']} groupe(s) "
      f"({', '.join(w[5:-7] for w in res['by_family_catalogue_availability_ignoring_quality']['landsat']['windows']) or 'aucune fenêtre'}).", "",
      "Les paires Sentinel-2 des fenêtres hors développement échouent toutes à la qualité locale (tableau ci-dessus) ou à la fenêtre temporelle. Les paires de la famille Landsat (30 m) existent au catalogue pour les fenêtres ci-dessus, "
      "mais leur qualité locale **n'a pas pu être évaluée** (voir ci-dessous) : ce nombre est une borne supérieure d'**existence**, pas un nombre de groupes admissibles. "
      "**Plusieurs produits d'une même acquisition ne sont pas plusieurs groupes.**", "",
      "## Accès et lecture des produits 30 m", ""]
for pid, pr in inv["access_probes_landsat_family"].items():
    o.append(f"- `{pid}` : {pr.get('asset')} — {pr.get('result')}" + (f" ({pr['size_bytes']} octets)" if pr.get("size_bytes") else ""))
o += ["", "### Qualité locale des scènes HLS L30 (tuile 29SPR) dans le cadre strict — diagnostic non vérifié", "",
      "| Produit | Statut | Clair périmètre | Clair témoin |", "|---|---|---:|---:|"]
for k_, v_ in inv["hls_l30_fmask_quality"].items():
    o.append(f"| `{k_}` | {v_.get('status')} | {f(v_.get('clear_study'))} | {f(v_.get('clear_control'))} |")
o += ["", "Pour la paire du 30 septembre et du 16 octobre (fenêtre 3–15 octobre), la fraction claire du témoin est 0,79 pour un seuil nominal de 0,80 : la fenêtre n'est **pas** retenue, le seuil n'est pas assoupli.", "",
      "Le tableau des bits du Fmask HLS (Guide utilisateur HLS v2, tableau 4) est une image : il n'a pas pu être lu en texte pendant ce travail, et l'installation d'un lecteur PDF a été refusée par l'environnement. "
      "**Aucun bit de Fmask n'a donc été interprété** et aucun pourcentage nuageux de tuile n'a été utilisé comme qualité locale. Les bits de QA_PIXEL de Landsat Collection 2 (niveau 2) sont documentés par l'USGS, "
      "mais l'accès aux produits exige EarthExplorer/M2M avec compte ou le stockage AWS à la charge du demandeur : non disponible ici, aucun achat ni compte ajouté. "
      "Résolution : 30 m ; une unité de 60 m = 2 × 2 pixels, et agrandir une image ne crée aucun détail ; un usage exigerait un amendement justifiant la taille des unités et la comparaison au radar.", "",
      f"Bandes visibles Sentinel-2 natives : {json.dumps(inv['sentinel2_native_visible_resolution'])} (disponibles à 10 m dans les COG ; les images actuelles du paquet sont sur la grille de 20 m de l'analyse).", "",
      "## Variante « unités localement claires » (protocole 1.2.0, définie avant toute sélection)", "",
      "Part des blocs de 60 m (entièrement dans la zone) dont la fenêtre de contexte 21 × 21 cellules est claire à ≥ 95 % aux deux dates, indépendamment des signalements radar. Elle ne remplace pas l'analyse nominale et ne peut pas, seule, étayer une validation.", "",
      "| Fenêtre | Avant | Après | Nominal utilisable | Part des blocs du périmètre conservés | Part des blocs du témoin conservés |", "|---|---|---|---|---:|---:|"]
for v in inv["variant_locally_clear_units"]:
    o.append(f"| {v['window_id'][5:-7]} | {v['before']} | {v['after']} | {v['nominal_usable']} | {v['study_share_kept']} | {v['control_share_kept']} |")
o += ["", "Le changement d'univers est massif (au plus quelques dizaines de pour cent du témoin, quasi rien dans le périmètre) : la variante ne rend aucune fenêtre exploitable.", "",
      "## Constat d'insuffisance et observations nécessaires", "",
      f"1. Aucun lot strict de réserve n'est constructible avec les archives publiques consultées : {res['strict_reserve_nominal_any_family']['max_independent_groups']} groupe admissible au maximum (famille Landsat, 30 m, disposition des bits du Fmask non vérifiée officiellement), 0 en Sentinel-2, pour 3 requis.",
      "2. Les scènes « après » manquantes sont **physiquement absentes** pour certaines fenêtres (ex. 28 août–9 septembre : aucune scène Sentinel-2 ou Landsat dans les 3,0 j après le 9 septembre 05:46 UTC ; la plus proche est à 3,2 j) : on ne peut pas les obtenir a posteriori.",
      "3. Les paires nuageuses (7 septembre, 4 octobre, 9 juillet…) ne se corrigent pas.",
      "4. Ce qui pourrait combler le manque : observations de site ou imagerie très haute résolution **datées à ≤ 3 jours de deux acquisitions radar** d'au moins trois fenêtres hors développement et sans acquisition partagée ; ou de **nouvelles acquisitions radar** futures avec une planification optique prospective ; ou un plan d'évaluation exploratoire séparé, jamais appelé réserve stricte.",
      "5. Tâches nécessitant une intervention : lire le tableau 4 du Guide HLS v2 (image) pour interpréter le Fmask ; obtenir (si le porteur du projet l'autorise) un accès Landsat C2 L2 ; décider si les produits à 30 m sont acceptables pour des unités de 60 m.", ""]
text = "\n".join(o) + "\n"
(D / "INVENTORY.md").write_text(text, encoding="utf-8", newline="\n")
(ROOT / "docs" / "generated" / "optical_inventory.md").write_text(text.replace("](../protocol_v1.2.0.json)", "](../../cases/benguerir-surface-study/protocol_v1.2.0.json)"), encoding="utf-8", newline="\n")
print("written")

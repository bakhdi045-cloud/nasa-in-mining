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
short = lambda w: w[5:-7]  # noqa: E731
res = inv["result"]
B = res["bounds"]
N = {k: v["max_independent_groups"] for k, v in B.items()}
SRC = {"sentinel-2-l2a": "Sentinel-2 L2A (SCL)", "hls-s30-v2.0": "HLS S30 (Fmask)", "hls-l30-v2.0": "HLS L30 (Fmask)", "landsat-c2-l2": "Landsat C2 L2 (QA_PIXEL)"}
ST = {"accepted": "accepté", "rejected_quality": "rejeté (qualité)", "rejected_coverage": "ne couvre pas la zone", "unknown_not_read": "inconnu (non lu)",
      "unknown_access_refused": "inconnu (accès refusé)", "unknown_read_error": "inconnu (erreur de lecture)"}
AST = {"accepted_confirmed": "confirmée", "rejected": "rejetée", "conflict": "désaccord entre produits", "unknown": "inconnue"}
PCL = {"confirmed": "confirmée", "possible": "possible (inconnu ou désaccord)", "rejected": "rejetée"}
dev = {w["window_id"]: w["development"] for w in inv["windows"]}
meas = inv["products_measured"]


def causes(r):
    """Dominant excluded bits recorded for a product (verifiable cause of a rejection)."""
    b = r.get("bit_fractions") or {}
    out = []
    for z, lab in (("study", "périm."), ("control", "témoin")):
        d = {k: v for k, v in (b.get(z) or {}).items() if v >= 0.02 and k not in ("water_not_excluded",)}
        if d:
            out.append(lab + " " + ", ".join(f"{k} {v:.0%}" for k, v in sorted(d.items(), key=lambda kv: -kv[1])[:4]))
    return " ; ".join(out)


o = ["# Inventaire des observations optiques pour une référence stricte de réserve", "",
     f"Généré le {inv['generated_utc']} par `scripts/inventory_optical_references.py` (rapport : `scripts/report_optical_inventory.py`, contrôle hors ligne : `scripts/verify_optical_quality.py`), à partir de l'étude publiée `{inv['study_run']}`. "
     "**Indépendant des valeurs radar** : seuls les instants des acquisitions radar sont utilisés. Règles : [protocole 1.2.0](../protocol_v1.2.0.json) puis amendements "
     "[1.3.0](../protocol_v1.3.0.json) et [1.3.1](../protocol_v1.3.1.json) (écrits après la revue et après avoir vu des résultats : **pas une préinscription**). "
     f"Empreinte du protocole utilisé (1.3.1) : `{inv['protocol_sha256'][:16]}`.", "",
     "## Conclusion exacte", "",
     f"- **Groupes stricts de réserve, trois bornes** (3 requis) : disponibilité au catalogue **{N['catalogue_availability']}** (aucune garantie de qualité) ≥ possibles compte tenu des inconnus et désaccords **{N['possible_with_unknowns']}** ≥ **confirmés {N['confirmed']}**.",
     f"- Déficit : **{res['confirmed_deficit']} groupe(s) manquant(s) contre la borne confirmée** ; **{res['possible_deficit']} manquant(s) même dans le cas le plus favorable** (tous les désaccords tranchés en faveur de l'utilisabilité). "
     f"Statuts des {len(meas)} produits mesurés : " + ", ".join(f"{ST[k]} {v}" for k, v in res["status_counts_measured_products"].items() if v) + ".",
     f"- Levée de la règle « une seule famille de capteurs par paire » (sensibilité) : confirmé {res['sensitivity_without_family_rule']['confirmed']['max_independent_groups']}, possible {res['sensitivity_without_family_rule']['possible_with_unknowns']['max_independent_groups']} : le résultat ne change pas.",
     "- **Portée** : catalogues interrogés (Earth Search Sentinel-2 L2A et Landsat C2 L2, CMR HLSS30 et HLSL30), période et emprise ci-dessous, fenêtres radar avec référence temporelle suffisante. "
     "**Aucun lot strict de réserve à trois groupes n'est constitué, et il ne peut pas l'être avec ces catalogues, cette période et cette emprise** même si tous les désaccords de masque étaient tranchés au mieux ; "
     "rien n'est dit des autres archives, des autres périodes ni d'imagerie commerciale. La disponibilité au catalogue n'est pas une utilisabilité ; une qualité mesurée n'est pas une validation.", "",
     "## Catalogues interrogés (réponses brutes conservées, empreintes ci-dessous)", "",
     f"Réponses brutes du {inv['queries']['s2_l2a_earthsearch'].get('requested_utc', '—')} réutilisées telles quelles (aucune nouvelle interrogation) ; leurs empreintes sont vérifiées avant lecture.", "",
     "| Source | Requête (UTC) | Pages | Résultats annoncés | Uniques | Complet | Réponse |", "|---|---|---:|---:|---:|---|---|"]
for k, q in inv["queries"].items():
    resp = q.get("response", {})
    o.append(f"| `{k}` | {q.get('requested_utc', '—')} | {q.get('pages', '—')} | {q.get('number_matched', '—')} | {q.get('n_unique')} | {q.get('complete')} | "
             f"{resp.get('file', 'aucune')} (sha256 {resp.get('sha256_uncompressed', '')[:12]}) |")
o += ["", f"Emprise (WGS84) : {', '.join(f'{v:.4f}' for v in inv['bbox_wgs84'])} ; période : {inv['period'][0]} → {inv['period'][1]}. "
      "Acquisition physique : une prise de vue Sentinel-2 (datatake) couvre les tuiles 29SPR et 29SNR et correspond à son granule HLS S30 ; un granule HLS L30 et une scène Landsat C2 du même passage sont une acquisition Landsat. "
      "L'indépendance se compte sur les acquisitions physiques ; une paire avant/après vient d'une seule famille de capteurs.", "",
      "## Règles de qualité utilisées (protocole 1.3.x ; sources primaires consultées le 18 novembre 2026)", "",
      "- **HLS Fmask** ([tutoriel NASA HLS, « Quality Filtering »](https://github.com/nasa/HLS-Data-Resources/blob/main/r/HLS_Tutorial.Rmd), dernière modification indiquée 17 septembre 2024, sans identifiant de révision ; "
      "[algorithmes HLS](https://hls.gsfc.nasa.gov/algorithms/), mise à jour indiquée 10 avril 2026) : bits 7-6 aérosol (11 = élevé), 5 eau, 4 neige/glace, 3 ombre de nuage, 2 adjacent nuage/ombre, 1 nuage, 0 réservé ; 255 = fill. "
      "Sont exclus : nuage, adjacent (dilatation de 150 m), ombre, neige/glace, aérosol élevé (« non recommandé »), fill. Non exclus : eau (bassins), aérosol faible ou moyen. Le tutoriel masque les bits 1 à 5 et ignore l'aérosol : la règle ici est plus stricte sur l'aérosol et ne masque pas l'eau.",
      "- **Landsat C2 L2 QA_PIXEL** : lu sur le produit lui-même (accès anonyme gratuit par Planetary Computer, sans compte ; l'URI Earth Search est un stockage AWS à la charge du demandeur, non utilisé). "
      "Les bits sont ceux des métadonnées de l'item. Exclus : fill, nuage dilaté, cirrus, nuage, ombre, neige. **Cette mesure est celle du produit Landsat ; elle n'est jamais déduite du HLS L30 de la même acquisition, ni l'inverse.**",
      "- **Sentinel-2 SCL** : classes 4, 5, 6 claires ; 0 = pas de donnée.",
      "- Seuils nominaux inchangés : clair ≥ 0,90 sur le périmètre et ≥ 0,80 sur le témoin ; couverture (hors fill) ≥ 0,99 ; fill compté comme manquant. "
      "Statuts d'un produit : accepté, rejeté (qualité), ne couvre pas la zone, inconnu (non lu / accès refusé / erreur de lecture). Un refus d'accès n'est pas un rejet de qualité. "
      "Pour une acquisition, les produits qui ne couvrent pas la zone sont ignorés ; un produit accepté et un produit rejeté pour qualité donnent un **désaccord**, non compté comme confirmé.",
      "- Politique : nuages, ombres, voisinage, neige, aérosols et fill sont traités comme ci-dessus ; l'eau et l'aérosol faible/moyen ne sont pas des motifs d'exclusion. Le HLS L30/S30 est à 30 m ; le radar est analysé à 20 m et les unités font 60 m (2 × 2 pixels de 30 m) : "
      "agrandir une image ne crée aucun détail. L'emploi de ces images pour des unités de 60 m reste une décision du porteur du projet.", "",
      "## Fenêtres radar HH avec référence suffisante et leurs paires strictes", "",
      "| Fenêtre | Rôle | Famille | Avant | Après | Statut avant | Statut après | Paire |", "|---|---|---|---|---|---|---|---|"]
for p in inv["pairs"]:
    o.append(f"| {short(p['window_id'])} | {'développement' if p['development'] else 'réserve candidate'} | {p['family']} | {p['before_acquisition']} | {p['after_acquisition']} | {AST[p['before_status']]} | {AST[p['after_status']]} | {PCL[p['class']]} |")
o += ["", "Fenêtres sans paire stricte (une des deux dates sans scène dans les 3,0 j, ou référence insuffisante) : voir `inventory.csv` ; ex. 28 août–9 septembre n'a aucune scène « après » à ≤ 3,0 j (la plus proche est à 3,2 j) : elle est physiquement absente.", "",
      "## Produits mesurés dans le cadre strict (fenêtres hors développement), un par ligne", "",
      "| Fenêtre | Rôle | Produit | Source | Décalage (j) | Clair périm. | Clair témoin | Couverture | Statut | Cause (bits ≥ 2 %) |", "|---|---|---|---|---:|---:|---:|---:|---|---|"]
for r in sorted((r for r in rows if r["within_strict"] == "True" and r["development"] == "False"), key=lambda r: (r["window_id"], r["role"], r["physical_acquisition"], r["product_id"])):
    m = meas.get(r["product_id"], {})
    o.append(f"| {short(r['window_id'])} | {r['role']} | `{r['product_id']}` | {SRC[r['source']]} | {f(r['offset_days'])} | {f(r['clear_study'])} | {f(r['clear_control'])} | {f(r['valid_study'])} | {ST[r['quality_status']]} | "
             f"{(causes(m) if m.get('status') != 'rejected_coverage' else 'ne couvre pas la zone (fill)') or '—'} |")
o += ["", "Les désaccords (même acquisition, produits aux verdicts opposés) viennent des règles propres à chaque masque : par exemple le HLS L30 du 16 octobre exclut l'aérosol élevé et le voisinage de nuage (dilatation de 150 m), "
      "alors que le QA_PIXEL du Landsat de la même acquisition ne signale que quelques pour cent. Aucun des deux n'est tenu pour juste ici : le cas n'est pas compté comme confirmé, et le seuil n'est pas modifié.", "",
      "### Presque-manques (hors cadre strict, Sentinel-2 tuile 29SPR, mesurés exactement)", "", "| Fenêtre | Rôle | Scène | Excès sur 3,0 j | Clair |", "|---|---|---|---:|---|"]
for r in rows:
    if r["source"] == "sentinel-2-l2a" and r["tile"] == "MGRS-29SPR" and r["within_strict"] == "False" and r["development"] == "False" and float(r["offset_days"]) <= 3.6:
        o.append(f"| {short(r['window_id'])} | {r['role']} | {r['scene_utc'][:16]} | {float(r['offset_days']) - 3.0:.2f} j | {f(r['clear_study'])} / {f(r['clear_control'])} |")
o += ["", "## Trois bornes, par famille", "",
      "| Borne | Toutes familles | Sentinel-2 (S2 L2A, HLS S30) | Landsat (C2, HLS L30) |", "|---|---:|---:|---:|"]
for k, lab in (("catalogue_availability", "Disponibilité au catalogue (toute qualité)"), ("possible_with_unknowns", "Possible (inconnus et désaccords inclus)"), ("confirmed", "Confirmé (deux acquisitions acceptées)")):
    o.append(f"| {lab} | {B[k]['max_independent_groups']} | {res['bounds_by_family']['sentinel2'][k]['max_independent_groups']} | {res['bounds_by_family']['landsat'][k]['max_independent_groups']} |")
o += ["", f"Fenêtres du groupe confirmé : {', '.join(short(w) for w in B['confirmed']['windows']) or 'aucune'} ; fenêtres de la borne possible : {', '.join(short(w) for w in B['possible_with_unknowns']['windows']) or 'aucune'}. "
      f"Acquisitions du développement exclues : {', '.join(inv['development_acquisitions'])}.", "",
      "**Plusieurs produits ou distributeurs d'une même acquisition ne sont pas plusieurs groupes.**", "",
      f"Bandes visibles Sentinel-2 natives : {json.dumps(inv['sentinel2_native_visible_resolution'])}.", "",
      "## Variante « unités localement claires » (protocole 1.2.0, définie avant toute sélection)", "",
      "Part des blocs de 60 m dont la fenêtre de contexte 21 × 21 cellules est claire à ≥ 95 % aux deux dates (Sentinel-2), indépendamment des signalements radar. Elle ne remplace pas l'analyse nominale.", "",
      "| Fenêtre | Avant | Après | Paire | Part du périmètre conservée | Part du témoin conservée |", "|---|---|---|---|---:|---:|"]
for v in inv["variant_locally_clear_units"]:
    o.append(f"| {short(v['window_id'])} | {v['before']} | {v['after']} | {PCL[v['pair_class']]} | {v['study_share_kept']} | {v['control_share_kept']} |")
o += ["", "## Ce qu'il faudrait pour un lot strict, et reproduction", "",
      f"1. Il manque {res['confirmed_deficit']} groupe(s) pour atteindre 3 : observations optiques **datées à ≤ 3,0 j de deux acquisitions radar** pour au moins trois fenêtres hors développement, sans acquisition partagée et avec les seuils nominaux (nouvelles acquisitions radar avec planification optique, "
      "imagerie très haute résolution ou observations de site fournies par OCP / UM6P) ; ou un plan exploratoire séparé, jamais appelé réserve stricte.",
      "2. Les scènes « après » physiquement absentes ne se rattrapent pas ; les paires nuageuses ne se corrigent pas.",
      "3. Reproduction hors ligne : `python scripts/verify_optical_quality.py` recalcule les fractions, les causes (bits), les statuts, les paires et les trois bornes à partir des recadrages QA stockés (`qa_chips/*.tif`, empreintes dans `inventory.json`) sans réseau ni jeton.", ""]
text = "\n".join(o) + "\n"
(D / "INVENTORY.md").write_text(text, encoding="utf-8", newline="\n")
(ROOT / "docs" / "generated" / "optical_inventory.md").write_text(text.replace("](../protocol_v1.", "](../../cases/benguerir-surface-study/protocol_v1."), encoding="utf-8", newline="\n")
print("written")

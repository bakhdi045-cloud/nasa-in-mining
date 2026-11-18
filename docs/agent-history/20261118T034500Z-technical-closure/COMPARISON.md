# Comparaison avant / après (clôture technique, 18 novembre 2026)

Les chiffres viennent de `comparison/INVENTORY_COMPARISON.md` (généré par `scripts/compare_optical_inventories.py`), de `logs/run_comparison_check.log` (script de comparaison des runs) et des journaux de tests. L'ancien état reste dans Git et dans `baseline/` et `comparison/inventory_1_2_0/`.

## 1. Inventaire optique (protocole 1.2.0 → 1.3.1)

| Grandeur | Avant | Après |
|---|---|---|
| Produits dont la qualité est mesurée | 31 S2 (cache) + 12 recopiés HLS→Landsat C2 ; 60 lignes HLS S30 « non évaluées » | **84 produits** mesurés sur leur propre bande QA (S2 SCL, HLS Fmask S30 et L30, Landsat QA_PIXEL), recadrages conservés |
| Statut d'un produit | ok / not_assessed | accepté, rejeté (qualité), ne couvre pas la zone, inconnu (non lu, accès refusé, erreur de lecture) |
| Qualité Landsat C2 | recopiée du HLS L30 (« ok ») | lue sur le QA_PIXEL du produit (accès anonyme Planetary Computer) ; le HLS L30 reste un produit à part |
| Bits du Fmask | « non interprétés » (texte faux) puis disposition lue sur un miroir | disposition lue dans le tutoriel NASA et la page des algorithmes (consultés le 18 novembre 2026) ; règle écrite dans le protocole 1.3.1 |
| Groupes stricts de réserve | « 0 S2, 1 Landsat, 3 requis » + « 4 au catalogue » | catalogue **4**, possibles **2**, confirmés **1** ; sensibilité sans règle de famille : identique |
| Conclusion | « non constructible avec les archives publiques » (non démontrée) | non constitué, et **non constructible avec ces catalogues, cette période, cette emprise** même en tranchant au mieux les désaccords ; rien n'est dit au-delà |
| Reproduction | fractions HLS sans recadrage ni empreinte | `scripts/verify_optical_quality.py` recalcule fractions, bits, statuts, paires et bornes depuis les 84 recadrages (hors ligne, vérifié aussi en clone vierge) |

Run 1 (protocole 1.3.0) conservé : il comptait à tort comme désaccord un produit ne couvrant pas la zone (confirmé 0, possible 3) ; l'erratum 1.3.1 corrige cette règle (confirmé 1, possible 2). Le sens de la correction (il peut seulement relever la borne confirmée) est dit dans le protocole.

## 2. Run publié (study.json, rapport, paquet)

| | Avant : `20261118T020728Z` (code `8c254d2`) | Après : `20261118T035545Z` (code `4052c5a`) |
|---|---|---|
| Sorties du manifeste | 703 | 703, 0 écart au contrôle `verify_run` |
| Couches et rasters radar | — | **108/108 identiques** à ceux de `20261118T020728Z` |
| Fenêtres, conclusions, évidence | — | contenu **identique** |
| Paquet | PK-61e8c6ff068319c9 | PK-61e8c6ff068319c9 (identité inchangée, gelé, 0 réponse) |
| Fichiers modifiés | — | `report/report.html` (texte de la limite d'inventaire), `study.json` (limite, lots avec `scope` et `packet_id`), `VERIFIED` |
| Reproduction (`20261118T035801Z`, non publiée) | 702/703 | 702/703 (le rapport HTML porte l'identifiant du run) |

Le run précédent est conservé : commit `9e7ff34` et instantané `baseline/study_20261118T020728Z.json` (SHA-256 `42f66565…`).

## 3. Évaluation d'un paquet historique

Cas synthétique (ancien paquet figé, réponses liées, nouvelle exécution avec une autre fenêtre de développement) :

| Lot historique `strict_reserve` | Évaluation d'origine | Rapport de la nouvelle exécution **avant** correction | Après correction |
|---|---|---|---|
| fenêtres / groupes | 2 / 2 | **3 / 3** (trame de la nouvelle exécution) | 2 / 2 (trame du paquet historique) |
| tailles de trame (signalées, périmètre) | 34 | **22** | 34 |
| lot `strict_development` : fenêtres / groupes | 1 / 1 | **0 / 0** | 1 / 1 |
| réponses attribuées à l'étude courante | — | 194 unités annotées comptées dans l'état courant | 0 ; lots courants en attente, aucune preuve (`evidence.references` vide) |

Journal : `logs/historical_packet_defect_before_fix.log`. Test permanent : `test_a_historical_packet_keeps_its_own_units_eligibility_and_identity_and_does_not_promote_the_current_study`.

## 4. Lanceur E2E

| | Avant | Après |
|---|---|---|
| Fin quand l'arrêt de l'enfant est refusé | dépendait de l'événement de sortie de l'enfant (attente indéfinie observée en environnement restreint) | borne globale indépendante : code 6, rapport, PID survivants, état du port vérifié ou inconnu (test du processus réel du lanceur avec arrêt refusé : fin en ≈ 1 s, code 6) |
| Test du processus factice | restait vivant après une assertion échouée | minuterie interne de 25 s, processus non référencé, nettoyage en `finally` et `after` ; aucun résiduel constaté |
| Tests du lanceur | 6 | 14 (orchestration complète, enfant persistant, arrêt refusé, enregistrement périmé, vérifications qui dépassent leur borne, processus réel) |
| E2E réel | 22/22 | 22/22 deux fois (76 s puis 87 s), fin autonome, code 0, port libre |

## 5. Tests

Python 130 → **148** (clone vierge : 148 OK) ; Vitest 22 → 22 ; launcher 6 → **14**.

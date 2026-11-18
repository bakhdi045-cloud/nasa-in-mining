# Validation logicielle — clôture technique (18 novembre 2026)

Trace : [REPORT.md](agent-history/20261118T034500Z-technical-closure/REPORT.md) et `checks.json`. **Aucune évaluation scientifique indépendante n'a été faite.**

| Contrôle | Résultat |
|---|---|
| Python | 148 tests réussis (130 + qualité optique, statuts, bornes, recadrages, texte publié + séparation d'une évaluation historique), aussi en clone vierge |
| Vitest, typage, contrat, build | 22 tests ; types identiques au schéma (champs `scope` et `packet_id` des lots) ; construction réussie, avant et après publication |
| Tests du lanceur (`npm run test:launcher`) | 14 réussis, déterministes et bornés (≈ 14 s) : orchestration avec enfant persistant et arrêt refusé, enregistrement périmé jamais arrêté, vérifications qui dépassent leur borne, processus réel du lanceur ; aucun processus résiduel |
| Playwright (22 parcours) | réussis deux fois, `npm run e2e` sort seul (code 0, 76 s puis 87 s), port libre |
| Vérification hors ligne de l'inventaire optique | `scripts/verify_optical_quality.py` : 84 recadrages, bornes 4 / 2 / 1 recalculées, aussi en clone vierge |
| Reproductibilité | `20261118T035545Z` (publiée) et `20261118T035801Z` : 702/703 sorties identiques (le rapport HTML porte l'identifiant) ; radar 108/108 identique au run précédent |

---

# Validation logicielle — mission « références indépendantes » (18 novembre 2026)

Trace complète : [REPORT.md](agent-history/20261118T012650Z-independent-reference-readiness/REPORT.md) et `checks.json`. Tests logiciels, reproductibilité et évaluation scientifique restent distincts ; **aucune évaluation indépendante n'a été faite**.

| Contrôle | Résultat |
|---|---|
| Python | 130 tests réussis (règle majoritaire aux limites 4/9, 5/9, 9/9 ; paquet non vide, identité reproductible ; réponses refusées si date, scène ou image change ; archive altérée ; métadonnées typées) |
| Vitest, typage, contrat, build | 22 tests ; types identiques aux schémas ; construction réussie |
| Tests du lanceur E2E (`npm run test:launcher`) | 6 réussis : port étranger, inspection refusée, arrêt qui échoue, processus qui ne termine pas, verdicts |
| Playwright (22 parcours, FR/EN/AR, bureau et 390 px) | réussis, `npm run e2e` sort seul (code 0, 85 s), port libre vérifié |
| Mesure du KPI historique | 1,4 s au repos, 2,1–3,1 s cœurs saturés ; l'échec à 5 s du 18 novembre n'est pas reproduit, sa cause reste indéterminée |
| Reproductibilité | `20261118T020728Z` (publiée) et `20261118T020950Z` : 702/703 sorties identiques (le rapport HTML porte l'identifiant) ; paquet identique (`packet_id` et manifeste) |
| Invariants radar | 104/104 rasters et couches radar identiques à `20261116T151130Z` ; payload des fenêtres et conclusions identique |

---

# Validation logicielle après correction des fondations — 16 novembre 2026 (soir)

Trace complète, commandes, journaux et identifiants : [docs/agent-history/20261116T145009Z-validation-foundations/REPORT.md](agent-history/20261116T145009Z-validation-foundations/REPORT.md)
et son `checks.json`. Tests logiciels, reproductibilité et évaluation scientifique restent distincts ; **aucune évaluation indépendante n'a été faite**.

| Contrôle | Résultat |
|---|---|
| Python (`unittest discover`) | 122 réussis (dont tests synthétiques de support natif, référence mutuellement disjointe, paquet non vide avec scènes optiques, fuites, calibration, développement, groupes, entrées typées) |
| Vitest, typage, contrat | 22 réussis ; types générés identiques aux schémas 2.1 et 3.1 |
| Playwright (22 parcours, FR/EN/AR, bureau et 390 px) | réussis ; `npm run e2e` rend la main seul (code 0, 76 s, aucun serveur ni port résiduel) ; refus vérifié quand le port est occupé par un processus étranger (code 2, processus intact) |
| Reproductibilité | exécutions réelles `20261116T151130Z` (publiée) et `20261116T151333Z` : 700/701 sorties identiques, seule différence le rapport HTML qui porte l'identifiant ; `study.json` identique hors manifeste |
| Copie propre | clone du commit 75b28b0, sans `data/` ni jeton : 122 tests Python, API, 701/701 sorties du manifeste vérifiées, toutes les couches servies (npm non refait dans le clone) |

---

# Validation logicielle de l'étude de surface — 16 novembre 2026

Complète le rapport v2 ci-dessous. Tests logiciels, reproductibilité et évaluation scientifique restent trois preuves
distinctes : **aucune évaluation indépendante des résultats n'a été faite** ([SURFACE_STUDY.md](SURFACE_STUDY.md)).
Environnement : Windows 10, Python 3.12, Node 24, Chromium Playwright (exécution sous PowerShell : Git Bash perd la
configuration jest-dom de Vitest).

| Contrôle | Commande | Résultat |
|---|---|---|
| Tests Python | `.\.venv\Scripts\python.exe -B -m unittest discover -s tests` | **105 réussis** (34 nouveaux : 30 sur la surface et 4 sur la lecture des preuves ; valeurs de Δ en dB connues, moyenne linéaire, bits de raison, bits de validité P05036, référence temporelle, plan d'échantillonnage, refus d'évaluation sans références, échelon de 0,25 km² retrouvé, `insufficient_baseline`, grille incompatible, date rejetée, crop altéré) |
| Dépendance optique et validation sans référence | `tests.test_mining.EvidenceReading`, `FindingRules` | 3 comparaisons / 2 couples sur le cas v2 publié ; une étiquette seule est refusée |
| Types TypeScript ↔ schémas (2.1 et 3.0) | `npm run contract` + Vitest | identiques |
| Tests unitaires interface | `npm test` | 21 réussis (dont clés de traduction FR/EN/AR de l'étude enregistrée) |
| Typage, construction | `npm run typecheck`, `npm run build` | aucune erreur |
| Parcours navigateur | `npm run e2e` (bureau 1440 × 900, mobile 390 × 844) | **22 réussis** (10 v2, 12 étude : cinq étapes, axe sans violation sérieuse, pas de débordement, FR/EN/AR, fichiers servis, impression) |
| Fin du serveur Playwright sous Windows | lanceur `web/e2e/serve.mjs` (arrêt de l'arbre de processus) | l'exécution se termine seule (1,1 min), aucun serveur résiduel sur le port 8799 |
| Reproductibilité | deux exécutions réelles successives de la même version du code (20261116T131850Z publiée, puis une seconde non publiée) | 507 des 508 sorties identiques (même constat sur deux paires d'exécutions précédentes du même code de calcul) ; la seule différence est le rapport HTML qui porte l'identifiant d'exécution ; contenu de `study.json` identique hors manifeste |
| Intégrité | empreintes lues à l'entrée (286 entrées) et vérifiées avant publication (508 sorties) | conformes |
| Cas v2 | `cases/benguerir/output` | inchangé (aucun fichier modifié) ; relu avec son bloc de preuves calculé à la lecture |

Défauts trouvés en exécutant sur les données réelles, corrigés et testés : durée de fenêtre arrondie vers le bas (11 j au lieu
de 12) ; bits de validité du masque d'exception P05036 pris pour des anomalies (deux acquisitions rejetées à tort) ;
GeoTIFF de Δ en virgule flottante trop lourds (57 Mo) remplacés par un entier 16 bits à échelle 0,05 dB (40 Mo au total,
HV non exporté en raster).

Limites de la validation logicielle : pas de test avec lecteur d'écran ; pas de démarrage depuis un clone vierge de cette
branche (les données GCOV restent dans `data/`, non versionné) ; le téléchargement réel dépend du jeton Earthdata local.

---

# Validation logicielle v2 — 15 novembre 2026

Rapport distinct de la validation scientifique ([SCIENTIFIC_VALIDATION.md](SCIENTIFIC_VALIDATION.md)).
Environnement : Windows 10, Python 3.12.10 (`.venv` du dépôt), Node 24.11.1, Chromium Playwright. NASA_SAR n'est
ni importé ni modifié ; les 16 fichiers extraits gardent les empreintes de `UPSTREAM.json`.

## Résultats

| Contrôle | Commande | Résultat |
|---|---|---|
| Tests Python | `.\.venv\Scripts\python.exe -B -m unittest discover -s tests` | **71 réussis** (34 hérités, 37 nouveaux) |
| Tableaux de documentation à jour | `python scripts/report_tables.py --check` | inclus dans les tests Python |
| Types TypeScript ↔ schéma | `npm run contract` + test Vitest | identiques |
| Tests unitaires interface | `npm test` (Vitest) | 14 réussis |
| Typage, construction | `npm run typecheck`, `npm run build` | aucune erreur |
| Parcours navigateur | `npm run e2e` (Playwright, bureau 1440 × 900 et mobile 390 × 844) | 10 réussis |
| Accessibilité | axe dans le parcours, FR/EN/AR, deux largeurs | aucune violation sérieuse ou critique |
| Reproductibilité | deux exécutions réelles (20261115T145514Z et 20261115T150945Z) | 102 fichiers de sortie identiques ; contenu du cas identique hors manifeste |
| Intégrité | empreintes recalculées à la lecture (218 entrées) et vérifiées avant publication (102 sorties) | conformes |
| Démarrage depuis une copie propre | `git clone` de la branche (commit eec51d8), nouvel environnement, sans `data/` ni jeton | 71 tests Python, 14 Vitest, construction et 10 parcours Playwright réussis ; aucune requête externe |

## Défauts corrigés et tests associés

| Défaut v1 | Test v2 |
|---|---|
| Taux du témoin mesuré sur ses propres pixels de calibration | `test_calibration_and_evaluation_are_disjoint` |
| Pixels traités comme indépendants | `test_block_bootstrap_needs_enough_blocks` |
| Zones « identiques » par proximité de centroïdes | `test_neighbouring_zone_is_not_the_same_zone` |
| Rapport infini ou absent présenté comme nombre | `test_contingency_keeps_absolute_counts`, `test_every_quantile_and_profile_is_reported` |
| Niveau de preuve promu sur un rapport médian | `test_large_optical_ratio_without_interval_support_does_not_raise_the_level` |
| Direction « anneau intérieur plus faible » écrite d'avance | `test_ring_direction_follows_the_data` (+ test Vitest des gabarits) |
| Fenêtres de 24 jours mélangées | `test_24_day_pairs_are_summarised_separately` |
| LOS déclarée « au niveau du bruit » sans calcul | `test_los_statement_follows_the_values` |
| Motif de rejet imprécis | `test_coherence_qc_reports_its_real_reason`, `test_flat_phase_alone_does_not_reject_coherence` |
| Fichier corrompu ou modifié non détecté | `test_corrupt_input_stops_the_run`, `test_modified_crop_is_detected` |
| Cache réutilisé avec d'autres paramètres | `test_sentinel2_cache_requires_same_parameters` |
| Anciens fichiers mélangés à une nouvelle exécution | `test_new_run_never_reuses_old_files` |
| Publication malgré un fichier manquant | `test_missing_referenced_file_blocks_publication`, `test_recorded_case_and_every_referenced_file` (aperçus de cohérence inclus) |
| `processing.status` dépendant de la seule présence de scènes | `test_status_reflects_missing_optional_steps` |
| Contrat permissif (NaN, fraction > 1, IC inversé) | `ContractRules` (Python) et validation ajv + règles sémantiques (Vitest) |
| Validation sans terrain | `test_never_validated_without_field_truth` |
| Focus perdu, page active derrière le panneau | test Vitest focus/inert et parcours clavier Playwright (3 langues) |
| Erreurs de carte silencieuses | annonce `role="alert"` (inspection) |
| Carte absente de l'impression | test Playwright « print view keeps a static map » |

## Mode hors ligne (définition)

L'application et le serveur local (`python -m nasa_in_mining serve`) fonctionnent sans accès Internet : l'API lit les
résultats publiés dans `cases/*/output/` ; polices, worker MapLibre, fonds Sentinel-2 datés et couches sont servis
localement. Le fond OpenStreetMap n'est chargé que sur choix explicite. Les parcours Playwright bloquent toute requête
hors du service local et vérifient qu'aucune n'est émise. Recalculer l'étude, en revanche, demande les données
(`data/`) et, pour NISAR, un jeton Earthdata.

## Limites connues

- Audit axe automatisé seulement ; pas de test avec lecteur d'écran.
- Le rendu PDF d'impression n'est pas comparé à une référence ; le test vérifie la présence de la carte statique,
  de la légende, des sources et des limites.
- Les exécutions locales (`runs/`) ne sont pas versionnées ; seule l'exécution publiée l'est.

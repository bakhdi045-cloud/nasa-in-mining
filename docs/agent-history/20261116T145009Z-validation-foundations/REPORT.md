# Rapport de passation — fondations de l'évaluation de Benguerir (16 novembre 2026)

Site : **Benguerir OCP uniquement**. Livraison **locale** : aucun push, aucune PR, aucun message externe n'ont été faits ; rien n'est sur GitHub pour cette mission.
Le projet reste une **étude exploratoire non validée** (contour OSM 2020, aucune annotation indépendante, produits NISAR provisoires).

## 1. Demande, périmètre, décisions

- Demande : exécuter [le prompt de suivi](../../audit/2026-11-16-followup/PROMPT_AGENT.md) à partir de [la revue](../../audit/2026-11-16-followup/REVIEW.md) : corriger les défauts vérifiés, recalculer, comparer, préparer une
  évaluation indépendante et laisser une trace ([AGENTS.md](../../../AGENTS.md), [AGENT_HANDOFF.md](../../AGENT_HANDOFF.md)).
- Décisions : conserver tout l'acquis (21 acquisitions GCOV, 18 fenêtres, API/interface, v2 inchangée) ; amender le protocole (1.1.0) **avant** le recalcul ; ne baisser aucun minimum ; ne rien inventer
  (revue humaine, annotations, contour, confirmation OCP) ; ne pas ajouter OPERA, classification, LOS, volume, danger.
- Fichiers d'équipe déjà présents (`AGENTS.md`, `docs/AGENT_HANDOFF.md`, `docs/audit/2026-11-16-followup/`, README) conservés tels quels dans le commit `e2de34d`. `.vscode/` (non suivi) n'est pas à moi et n'a pas été touché.

## 2. Dépôt et références Git

- Branche : `fix/benguerir-validation-foundations` (locale, **non poussée**). SHA de départ : `b5a6386d0dc9a18bf5f3ad9cabb8272999eba401` (`feature/benguerir-surface-study`, aussi sur origin).
- Commits de la mission (`git log b5a6386..HEAD`), du plus ancien au plus récent :
  `e2de34d` fichiers d'équipe · `b6f2fad` protocole 1.1.0 + erratum + instantané de référence (avant tout calcul) · `a9cd5ac` corrections (référence, support natif, lots, paquet, entrées, groupes) et tests ·
  `4c88191` rapport, interface, API contrat 3.1, dossier de revue du périmètre, lanceur Playwright · `3f83a4a` script de comparaison · `294f2e3` publication locale du recalcul ·
  `75b28b0` archive du paquet annotateur versionnée · `0bd19ab` documentation et décisions · le commit qui contient ce rapport suit (son SHA n'est pas écrit ici ; `git log -1 -- docs/agent-history/20261116T145009Z-validation-foundations/REPORT.md`).
- **SHA du code utilisé pour le calcul publié : `3f83a4ae2643a6b9f26c5718cfe29af2fc9127a1`**, arbre propre (`code_dirty: false` dans le manifeste). Aucun fichier de `src/` n'a changé depuis.
- Sortie historique conservée : instantané `baseline/study_20261116T131850Z.json` (empreinte dans `logs/baseline_hashes.log`) et commit `b5a6386` pour tous les fichiers ; `cases/benguerir/output/` (v2) inchangé.

## 3. Calculs réels (identifiants)

| Exécution | Protocole / contrat | Code | Statut | Notes |
|---|---|---|---|---|
| `20261116T131850Z` | 1.0.0 / 3.0 | `b5a6386` | publiée précédemment (point de comparaison) | 508 sorties |
| `20261116T142048Z` | 1.0.0 / 3.0 | revue | non publiée, dossier encore présent dans `runs/` (non versionné) | recalcul de la revue ; non modifié |
| `20261116T150707Z` | 1.1.0 / 3.1 | `4c88191` | non publiée, **dossier supprimé** après diff de répétition | journal `logs/study_run_nopublish.log` ; non utilisée comme preuve |
| **`20261116T151130Z`** | **1.1.0 (`4c2369d8…ffba`) / 3.1** | `3f83a4a` | **publiée localement** après vérification contrat/fichiers/empreintes | 286 entrées, 701 sorties ; `logs/study_run_publish.log` |
| `20261116T151333Z` | 1.1.0 / 3.1 | `3f83a4a` | non publiée, supprimée après comparaison | reproduction : 700/701 sorties identiques (seul `report/report.html`, qui contient l'identifiant) ; `study.json` identique hors manifeste, `run_id` et empreinte du rapport (`logs/reproducibility.log`) |

Empreinte du protocole 1.0.0 (référence) : `fb78392cd275ce7170af698f9968c80b3543b0de6f55844f1419d5ecd6f92396` (commit `0b90f3f`, 11:59:51 UTC).

## 4. Ce qui a été fait, par rubrique du prompt

### 0. Trace — terminé
Ce dossier, `checks.json`, `logs/` (sans secret), journal de commandes `logs/commands.log`, lien depuis le README.

### 1. Référence temporelle et qualité des différences — terminé
- **Protocole 1.1.0** ([protocol_v1.1.0.json](../../../cases/benguerir-surface-study/protocol_v1.1.0.json)) écrit et commité (`b6f2fad`) avant le recalcul, avec **erratum** : la date de gel de 14:00 UTC était fausse
  (publication à 13:20:21, commit du protocole à 11:59:51) ; un horodatage Git est une métadonnée locale ; **aucun pré-enregistrement indépendant** n'est revendiqué ; la 1.1.0 est postérieure à la revue et aux résultats de la 1.0.0.
- **Référence principale mutuellement disjointe** (`temporal.select_mutually_disjoint`) : paires sans acquisition commune avec la cible ni entre elles, règle déterministe sur identifiants et dates (plus grand ensemble, puis plus proche
  dans le temps, puis ordre lexicographique), minimum de trois inchangé (aussi au niveau des cellules). Comparaisons nommées conservées dans chaque fenêtre HH : méthode 1.0.0 (`v1_shared_among_references`) et références
  antérieures seulement (`past_only_mutually_disjoint`). Sensibilité, dépendance temporelle résiduelle et caractère rétrospectif documentés (protocole, limites, interface, rapport).
  Les fenêtres insuffisantes gardent leur delta descriptif et leur couche qualité (testé).
- **Support natif commun** (`backscatter.aggregate_pair`) : moyennes sur les mêmes sous-pixels valides aux deux dates, puis couverture 3/4 ; HH et HV ; bruit par canal inchangé. Contre-exemple de la revue testé :
  `[[1,1],[1,100]]` avec un sous-pixel masqué différent par date donnait ±15,315 dB ; maintenant non observable (2/4 communs) ; avec 3/4 communs, 0 dB pour une surface inchangée et +3,01 dB pour un doublement sur les trois communs.
  Test de pipeline : données hétérogènes, ≤ 3,5 dB partout, alors que l'ancienne agrégation dépasse 10 dB sur les mêmes données.
- Alignement, masque/carte/statistiques (tests existants conservés : mêmes pixels dans le raster delta et la couche qualité) ; séparation collection/CRID/orbite/géométrie/polarisation/durée inchangée ; aucun masque de layover, aucune calibration, aucune précision de localisation inventés.

### 2. Échantillon d'évaluation admissible — terminé (le plan réservé n'atteint pas les effectifs : état conservé)
- `ctrl_eval` est réellement utilisé, **érodé d'une cellule** de la calibration (`reference_margin_cells`) : aucune unité témoin ne touche la calibration ni sa marge (test sur toutes les cellules). Exclusions comptées dans `analyst/eligibility.csv`
  (blocs témoins exclus : ≈ 21 000 par fenêtre ; blocs mixtes ou partiellement observés).
- Lots **strict/exploratoire × réserve/développement**, jamais mélangés jusque dans les métriques ; le décalage optique maximal est enregistré ; la quantité annotée est « changement visible entre les deux dates optiques ».
- Groupes de dépendance par **scènes partagées** (union-find) ; un **site** au plus une fois par lot (choix par hachage à graine) ; tirage stratifié (lot, groupe, strate), probabilités et tailles de strate enregistrées.
- Tableau d'éligibilité (candidat, motif, lot, dates, décalages, dépendances, effectifs) : `output/annotation/analyst/eligibility.{csv,json}`. Résultat : 5 fenêtres incluses (2 développement strictes, 3 exploratoires de réserve),
  13 exclues avec leur raison. **Lot strict·réserve : 0 fenêtre, 0 groupe sur 3 requis** → `awaiting_annotations`, aucun lot ne peut étayer une validation. Besoins par fenêtre : [optical_needs.md](../../generated/optical_needs.md) (p. ex. la fenêtre 29 juin–11 juillet n'a pas de paire stricte
  parce que la scène « après » la plus proche est à 3,2 jours).
- Les métriques sont nommées pour ce qu'elles sont (précision des unités signalées homogènes, taux de changement visible parmi les non signalées, bornes avec indéterminés) ; le « rappel » a été retiré.

### 3. Paquet aveugle et critères — terminé
- Identifiants publics **opaques** (hachage à clé), ordre mélangé indépendamment des strates ; correspondances et probabilités dans `analyst/` (séparé). **Contrôle de fuite bloquant** à la génération (strates, fenêtres, orbites, lots,
  mots radar dans noms et contenus) et test ; le paquet de l'exécution `131850Z` (188/188 identifiants révélateurs) est déclaré **impropre** (README du paquet, interface, rapport, limites, prochaines étapes).
- Dossier/archive annotateur autonome : `annotation/annotator/` et `annotator_package.zip` (déterministe), images datées avec **repère neutre**, échelle de 100 m, grille de 20 m indiquée (pas le pas natif de 10 m), consignes, formulaire, gabarit
  de métadonnées. **Non transmis à personne.**
- `evaluate` : ne compte que les groupes portant des unités radar évaluables (le cas à deux groupes + un groupe `not_observable` est refusé) ; entrées **strictement typées** (`reviewer_independent: "false"` refusé, annotateurs déclarés, dates, doublons,
  unités inconnues, attestations) ; `agent`/`automated` jamais comptés ; la dépendance aux déclarations humaines que le logiciel ne peut vérifier est documentée.
- Tests avec un paquet non vide, scènes optiques synthétiques et plusieurs strates (voir `tests/test_surface.py`, classe `SurfacePipeline`).

### 4. Recalcul, comparaison, contrôles — terminé
- Diff scientifique : [comparison/COMPARISON.md](comparison/COMPARISON.md) (et `comparison.json`), généré par `scripts/compare_surface_runs.py`.
- **Fermeture Playwright** : `web/scripts/run_e2e.mjs` (`npm run e2e`) : hors du port occupé, délai borné, ne supprime que les serveurs de **ce** test, vérifie le port, code 0 seulement si la sortie est autonome. Résultat observé : 22 parcours, code 0,
  76 s, aucun serveur ni port résiduel ; refus (code 2) avec un processus étranger sur 8799, processus intact. **Limite** : l'observation de la revue (blocage après les tests) n'a pas été reproduite ici ; le lanceur la détecterait (code 3/4/5) mais n'a pas été mis à l'épreuve par un vrai blocage.
- Copie propre : voir § 6.

### 5. Validation externe — préparée (aucune revue réelle)
- Dossier de revue du périmètre : `cases/benguerir-surface-study/boundary/review_packet/` (contour de travail = OSM 2020 inchangé, 3 scènes claires récentes avec le contour, 51 segments classés par contraste, parcelles OSM, classes à relever,
  grille de décision, formulaire). **Aucune limite dessinée par l'agent** ; état inchangé `historical_map` / revue humaine en attente.
- Prochaines étapes corrigées ([NEXT_STEPS.md](../../NEXT_STEPS.md)) : plus personne ne doit recevoir l'ancien paquet.

## 5. Avant / après (calculé ; détail dans COMPARISON.md)

| Élément | `131850Z` (avant) | `151130Z` (après) | Cause |
|---|---|---|---|
| Fenêtres calculées / avec référence suffisante (HH) | 16 / 13 | 16 / **8** | référence mutuellement disjointe : toutes les descendantes (2 paires disjointes) → `insufficient_baseline`, delta descriptif conservé |
| Couples de référence par fenêtre | 3–6 | 3–4 | règle mutuellement disjointe |
| Δ périmètre − témoin (12 j) | −0,21 … +0,24 dB | **identique au millième** | le support natif commun n'a pas modifié les cellules HH (16/16 rasters delta, 36/36 rasters qualité identiques bit à bit) |
| Rapport signalé périmètre / témoin | 1,10 – 3,31 (13 fenêtres) | 1,29 – 2,03, médiane 1,58 (8 fenêtres) | fenêtres descendantes retirées ; ascendantes légèrement modifiées par la nouvelle référence (p. ex. 29 août–9 sept. 1,31 → 1,52) |
| Intervalle > 1 | 6/13 | 3/8 | idem |
| Méthode 1.0.0 recalculée avec la nouvelle agrégation | — | rapports identiques à l'ancien run au millième | confirme l'absence d'effet du support natif |
| Z1 | 13/13 fenêtres, fraction médiane 0,24 | 8/8 fenêtres, 0,21 | seules les fenêtres avec référence comptent |
| N1–N4 | 4 zones | **N1, N2** | N3/N4 reposaient sur les fenêtres descendantes ; N* restent circulaires |
| Appui optique | 3 comparaisons stricte / 2 couples ; 8 expl. / 5 couples | 2 / 2 couples ; 5 / 5 couples | moins de fenêtres signalées ; **l'appui de Z1 est entièrement sur des fenêtres de développement** (0 couple soutenu hors développement) |
| Unités de référence | 188 (strate dans l'identifiant, 40 touchant la calibration, 46 de développement, strict/expl. mélangés) | 287 en 3 lots (132 · 155 · 0), témoin hors calibration+marge, sites uniques, identifiants opaques | refonte de l'échantillon |
| Lot pouvant étayer une validation | non défini | **aucun** (strict·réserve : 0 groupe sur 3) | aucun couple strict hors développement |
| Statut des références | `awaiting_annotations` | `awaiting_annotations` | aucune annotation |
| Sorties | 508 | 701 | paquet annotateur (chips opaques), tables d'éligibilité, rasters |

Lecture : les corrections **réduisent** le nombre de fenêtres signalables et retirent les rapports élevés des fenêtres descendantes ; elles ne changent pas la mesure de variation Δγ⁰. L'excès de signalement est modeste (ratio médian 1,58) ; Z1 et deux petites zones restent des
pistes à vérifier, pas une excavation démontrée. Aucun nombre d'ancienne publication n'est maintenu dans l'interface ou le rapport sans être recalculé.

## 6. Contrôles (voir `checks.json` pour commandes, répertoires, codes et journaux)

| Contrôle | Résultat observé |
|---|---|
| Python `unittest discover` | **passed**, 122 tests, code 0, 82 s (`logs/python_tests.log`) |
| `npm run contract`, `typecheck`, `test`, `build` | **passed**, codes 0 (`logs/web_exit_codes.log`) ; Vitest 22 tests ; types identiques aux schémas |
| `npm run e2e` (22 parcours FR/EN/AR, bureau + 390 px, API réelle) | **passed**, code 0, 76 s, sortie autonome (`logs/e2e_run1.log`, `web/test-results/e2e-teardown.json` copié dans `logs/`) |
| Refus avec port occupé par un processus étranger | **passed** : code 2, processus étranger intact (`logs/e2e_foreign_port_check.log`) |
| Calcul réel, vérification contrat/fichiers/empreintes | **passed** : publié `151130Z` ; 701 sorties, 286 entrées |
| Reproduction | **passed** : voir § 3 |
| Copie propre (clone du commit `75b28b0`, sans `data/` ni jeton, `PYTHONPATH` sur le clone) | **passed_with_limits** : API, 701/701 sorties vérifiées, 122 tests Python ; l'environnement Python est celui du dépôt (pas de nouvelle installation) ; `npm ci`/Vitest/Playwright non refaits dans le clone |

Intervention : un premier clone a révélé que l'archive `annotator_package.zip` n'était pas versionnée (règle `*.zip`) ; corrigé (`75b28b0`) puis reverifié (701/701). Aucun processus étranger n'a été arrêté ; les seuls processus que j'ai arrêtés sont les
serveurs et le serveur factice que j'avais lancés moi-même.

## 7. Défauts de la revue : état

| Défaut | État |
|---|---|
| R1 paquet révélant la strate | corrigé (opaque, séparé, contrôle de fuite bloquant, tests) ; ancien paquet impropre |
| R2 échantillon non réservé | corrigé (témoin hors calibration, lots, sites uniques, groupes par scènes) ; **plan réservé insuffisant** → pas d'évaluation |
| R3 références non disjointes entre elles | corrigé (référence principale) ; ancienne méthode en comparaison nommée |
| R4 promotions indues (groupes `not_observable`, `bool("false")`) | corrigé, testé |
| R5 support natif | corrigé et testé ; aucun impact HH publié (rasters identiques) |
| R6 chronologie et fermeture des tests | erratum ; lanceur borné (non éprouvé sur un vrai blocage) |

## 8. Défauts ouverts et limites restantes

1. Aucune annotation indépendante ; **aucun lot ne peut étayer une validation** (strict·réserve vide) : il faut ≥ 3 fenêtres radar hors développement avec des scènes optiques à ≤ 3 jours et sans scène partagée (voir `generated/optical_needs.md`) ou des observations de site datées.
2. Le logiciel ne peut pas vérifier l'indépendance ou l'aveugle déclarés par un relecteur ; ni qu'un humain a réellement annoté.
3. « Réserve » n'est pas un test temporel : toutes les dates ont été examinées dans la v2 et la référence principale emploie des dates postérieures (analyse rétrospective). Non-partage d'acquisition ≠ indépendance statistique.
4. Les zones `N*` sont sélectionnées par leurs propres signalements ; Z1 vient de la v2 ; l'appui optique de ces zones repose sur des fenêtres de développement.
5. Contour OSM 2020 non revu ; aucune limite dessinée ; imagerie locale à 20 m seulement ; RCID absent des métadonnées GCOV (le résidu d'environ 1 dB d'avant le 12 novembre ne peut pas être exclu) ; produits provisoires.
6. Lanceur Playwright : l'ancien blocage n'a pas été reproduit ; la copie propre n'a pas rejoué npm/Playwright ; pas de test avec lecteur d'écran.
7. HV reste secondaire (plancher de bruit) ; pas de masque d'ombre/repli (non fourni par le produit) ; pas de précision de localisation.
8. Les intervalles par blocs sont conditionnels au protocole ; avec peu de groupes, les intervalles d'évaluation seraient larges et fragiles.

## 9. Prochaines actions (ordre)

1. Ne transmettre que `annotation/annotator/` à un relecteur indépendant, **sur instruction du porteur du projet**, après avoir comblé le point 1 ci-dessus pour un lot strict de réserve (sinon l'annotation reste exploratoire).
2. Obtenir des images optiques datées supplémentaires (≤ 3 jours des acquisitions) ou des observations de site pour ≥ 3 fenêtres hors développement ; vérifier catalogue, résolution, dates avant usage.
3. Faire relire le périmètre avec `boundary/review_packet/` ; confirmation écrite d'OCP/UM6P seulement si elle existe réellement.
4. Interroger l'ASF sur le RCID ; retraiter avec les produits revalidés.
5. Rejouer `npm ci` + Vitest + Playwright dans un clone vierge ; test avec lecteur d'écran.

## 10. Fichiers importants

[comparison/COMPARISON.md](comparison/COMPARISON.md) · [checks.json](checks.json) · [logs/](logs) · [protocole 1.1.0](../../../cases/benguerir-surface-study/protocol_v1.1.0.json) ·
`src/nasa_in_mining/surface/{backscatter,temporal,references,packet,study,report,contract}.py` · `scripts/{compare_surface_runs,report_optical_needs,build_boundary_review_packet}.py` · `web/scripts/run_e2e.mjs` ·
[SURFACE_STUDY.md](../../SURFACE_STUDY.md) · [NEXT_STEPS.md](../../NEXT_STEPS.md) · [generated/surface_tables.md](../../generated/surface_tables.md) · [generated/optical_needs.md](../../generated/optical_needs.md).

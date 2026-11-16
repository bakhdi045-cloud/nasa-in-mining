# Revue de la réalisation de l'agent — 16 novembre 2026

**Verdict : l'agent a réalisé une avancée substantielle et reproductible vers une étude de surface sur Benguerir OCP. L'étude reste exploratoire. Corriger le protocole d'évaluation et le paquet d'annotation avant de les confier à un relecteur.**

Cette revue examine le code, les données locales, les sorties publiées, l'API, les parcours automatisés et les preuves. Elle ne constitue ni une revue humaine du périmètre ni une validation par OCP.

## Travail retrouvé et attribution

- Branche locale et distante : `feature/benguerir-surface-study`, HEAD `b5a6386d0dc9a18bf5f3ad9cabb8272999eba401`. Concordance vérifiée par `git ls-remote --heads origin` pendant cette revue.
- Point de départ scientifique : `22c6ed951463bdb965a7557d57c19f88ec90c545` (`feature/benguerir-robustness-v2`). Onze commits supplémentaires, dont `629cd32` enregistre notre audit préalable ; les dix suivants portent la réalisation et ses corrections. Le SHA seul n'identifie pas l'auteur humain ou le processus qui a travaillé.
- Historique consultable : [branche GitHub](https://github.com/bakhdi045-cloud/nasa-in-mining/tree/feature/benguerir-surface-study), [comparaison des commits](https://github.com/bakhdi045-cloud/nasa-in-mining/compare/22c6ed951463bdb965a7557d57c19f88ec90c545...b5a6386d0dc9a18bf5f3ad9cabb8272999eba401).
- Des traces existaient déjà : `docs/SURFACE_STUDY.md`, `SOFTWARE_VALIDATION.md`, `NEXT_STEPS.md`, `SIMPLIFICATION.md`, protocole, manifests et sorties. Il manquait surtout une passation consolidée liant chaque affirmation aux commandes, journaux, commits et limites.
- Les sorties historiques `cases/benguerir/output/` sont identiques à la v2 de départ. Aucun changement dans NASA_SAR n'était nécessaire à cette revue.

## Avancement par rapport à la demande

| Attendu | Réalisation constatée | Ce qui manque |
|---|---|---|
| Données SAR NASA réelles | 21 acquisitions NISAR GCOV avec provenance et empreintes : 19 P05023 provisoires, 2 P05036 dans un lot distinct | Les réserves de calibration restent applicables ; une collection validée ne valide pas l'étude |
| Périmètre vérifié | Dossier de limite, géométrie datée, contrôles automatiques, états de revue | Le contour reste OSM 2020, 39,548 km², `historical_map` ; aucune limite actuelle relue ou confirmée |
| Carte des changements | Delta gamma-0 HH, canal HV secondaire, 18 fenêtres dont 16 calculées, rasters/cartes et contexte v2 séparé | Renforcer la référence temporelle et réévaluer les signalements ; aucune attribution à une excavation démontrée |
| Dates et qualité | Acquisitions UTC, séparation des orbites/CRID, bits de qualité, exclusions et couverture | Corriger le défaut latent de support natif décrit ci-dessous ; ne pas confondre non-observé et stable |
| Comparaison indépendante | Sentinel-2 : 3 comparaisons strictes sur 2 couples distincts ; 8 exploratoires sur 5 couples | Zéro annotation humaine ; paquet actuel impropre à l'aveugle et échantillon d'évaluation à revoir |
| Conclusion et usage | Rapport HTML français, interface FR/EN/AR en cinq étapes, API `/api/studies`, conclusion exploratoire, limites et zones proposées | Ces résultats ne démontrent ni une opération minière précise ni une validation de site |
| Simplification | Étude de surface en entrée principale, cohérence v2 accessible comme contexte ; LOS retirée du parcours principal | Pas de réécriture générale nécessaire ; conserver les composants scientifiques utiles |

Les variations moyennes HH de la mine relativement au témoin sont faibles (environ −0,21 à +0,24 dB sur les fenêtres de 12 jours). Cela ne démontre pas une absence de changement local. Les signalements publiés et Z1/N1–N4 restent des pistes à examiner ; les zones choisies à partir des résultats ne deviennent pas un jeu de validation indépendant.

## Vérifications réellement refaites

| Contrôle | Observation |
|---|---|
| Python | 105 tests réussis, code de sortie 0 |
| Vitest | 21 tests réussis, code de sortie 0 |
| Construction TypeScript/Vite | Réussie, code de sortie 0 |
| Playwright, API réelle locale, bureau/mobile, FR/EN/AR | 22 assertions de parcours réussies ; fermeture bloquée après les tests. Arrêt ciblé de l'arbre du serveur de cette revue nécessaire, puis sortie 0. **Fermeture autonome non confirmée**, contrairement au rapport de l'agent |
| Manifest publié | 286 entrées et 508 sorties déclarées existent et correspondent à leurs SHA-256 ; cela ne prouve pas l'exhaustivité du manifest |
| Recalcul réel sans publication | `20261116T142048Z`, terminé ; 507/508 sorties identiques à `20261116T131850Z` |
| Différence de reproduction | Uniquement l'identifiant d'exécution dans `report/report.html`. Dans `study.json`, hors manifeste : `run_id` et l'empreinte de ce rapport changent ; les données scientifiques restent identiques |

Commandes et journaux : [checks.json](checks.json). Résultats détaillés des contre-vérifications : [evidence.json](evidence.json), reproductibles avec [reproduce_checks.py](reproduce_checks.py). Les résultats publiés n'ont pas été remplacés par cette revue.

## Défauts et décisions prioritaires

### R1 — Le paquet d'annotation révèle le résultat radar (bloquant avant remise)

`surface/references.py:draw` construit les identifiants avec la strate ; `surface/study.py:_references` les réutilise dans le GeoJSON, le CSV et les noms des images. **188 identifiants sur 188** contiennent `flagged_study`, `unflagged_control`, etc. Retirer une propriété `stratum` ne suffit donc pas. La livraison doit employer des identifiants opaques et un ordre indépendant des strates, avec une table de correspondance réservée à l'analyste. Le test actuel d'absence de mots radar utilise une fixture sans scènes optiques et ne couvre pas un paquet rempli.

### R2 — L'échantillon n'est pas un jeu d'évaluation réservé (bloquant avant toute métrique de validation)

L'argument `ctrl_eval` de `_references` n'est pas utilisé dans l'appel à `refs.frame`, qui reçoit tout `Z["control"]`. Parmi 73 unités témoins, **40 touchent la calibration, dont 34 entièrement**. De plus, 46 unités viennent directement des fenêtres de développement. Le paquet combine **71 unités strictes et 117 exploratoires** ; `evaluate` ne les sépare pas. Un changement visible sur un intervalle optique plus long ne prouve pas qu'il s'est produit dans la fenêtre radar.

Décision : définir les unités éligibles à l'évaluation, réserver les témoins hors calibration, exclure ou présenter séparément les données de développement et leurs dépendances, séparer les supports temporels stricts/exploratoires. Si les effectifs ou groupes deviennent insuffisants, conserver cet état. La déduplication d'un couple optique est utile mais ne rend pas indépendantes deux paires partageant une scène.

### R3 — Le nombre de paires temporelles surestime le nombre sans acquisition partagée

`disjoint_baseline` exclut correctement les acquisitions de la fenêtre cible, mais les paires de référence peuvent partager des acquisitions **entre elles**. C'est conforme à la règle textuelle actuelle limitée à la cible ; ce n'est pas une référence de paires mutuellement indépendantes. Les cinq fenêtres descendantes HH signalées utilisent 3–4 paires qui ne permettent que **2 paires mutuellement disjointes**. Les ascendantes en permettent 3–4.

Décision méthodologique pour la prochaine version : référence principale de paires mutuellement disjointes, sélection déterministe avant examen des résultats, minimum de trois conservé ; comparaison avec la méthode actuelle archivée. Les fenêtres insuffisantes gardent leur carte de delta descriptive, sans signalement fondé sur une référence insuffisante. Cette modification doit être versionnée comme amendement du protocole, pas présentée comme une simple correction de coquille. Des acquisitions disjointes ne garantissent pas l'absence de dépendance temporelle résiduelle. Le calcul utilise parfois des dates futures : il décrit une analyse rétrospective, pas une surveillance prospective validée.

### R4 — Deux critères permettent une promotion indue de l'évaluation

Contre-exemples synthétiques reproduits en mémoire, sans créer de fausses annotations dans l'étude :

- `evaluate` renvoie `evaluated` avec seulement deux groupes portant des unités radar évaluables si un troisième groupe ne contient qu'une unité `not_observable`.
- `to_reference_evidence` transforme `reviewer_independent: "false"` en `True` via `bool(...)`.

Décision : compter les groupes réellement utilisés dans les métriques, typer strictement les métadonnées, documenter l'univers et les exclusions du plan d'échantillonnage, contrôler les auteurs/dates et les doublons. Aucun de ces exemples ne signifie qu'une validation erronée a déjà été publiée : l'état actuel reste `awaiting_annotations`.

### R5 — Moyennes natives différentes entre dates (défaut latent, impact actuel non observé)

Les moyennes 10→20 m sont faites séparément par acquisition avec trois sous-pixels sur quatre suffisants. Sur une surface synthétique inchangée `[[1,1],[1,100]]`, changer uniquement le sous-pixel masqué produit **+15,315 dB** avec qualité 0 aux deux dates ; il n'y a pourtant que deux sous-pixels communs valides. Il faut agréger sur l'intersection des supports natifs, puis appliquer le seuil de couverture commun.

Le diagnostic sur les 16 fenêtres HH calculées et l'ensemble du rectangle exporté trouve **zéro cellule HH actuellement valide dont le support natif diffère entre dates**. Ce défaut est donc prouvé par un contre-exemple, sans impact HH démontré sur cette publication. L'audit de support réel ne couvre pas HV ; le correctif doit couvrir les deux canaux.

### R6 — Chronologie et fin des tests à corriger

- `protocol.json` déclare un gel à 14:00 UTC, après la création de la publication à 13:20:21 UTC. Le protocole figure déjà dans le commit `0b90f3f` de 11:59:51 UTC : ce décalage ne prouve pas un choix après coup. Consigner un erratum et l'ancrage Git vérifiable ; ne pas inventer une date de pré-enregistrement.
- Corriger et tester la fermeture autonome de Playwright sous Windows. Les assertions réussies et la terminaison propre sont deux contrôles distincts.

## Suite retenue et trace de cette revue

La priorité est de fiabiliser l'évaluation et de recalculer les conclusions avant d'ajouter OPERA, un classificateur ou davantage de fonctions d'interface. Préparer ensuite un paquet réellement aveugle et une revue de limite sur imagerie récente ; leur validation humaine reste une dépendance externe explicite.

Le [prochain prompt d'exécution](PROMPT_AGENT.md) précise les décisions, tests et livrables. [AGENTS.md](../../../AGENTS.md) au niveau racine et [la règle de passation](../../AGENT_HANDOFF.md) imposent désormais une trace à chaque agent. Pour cette revue : base et HEAD examinés ci-dessus ; seuls la documentation, le reproducer d'audit et les traces ont été ajoutés, avec un lien depuis le README. Aucun correctif du pipeline ni aucune publication de résultats n'a été effectué. Ces fichiers sont livrés localement, sans nouveau commit ni push de cette revue.

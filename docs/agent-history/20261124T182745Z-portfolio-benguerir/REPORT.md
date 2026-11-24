# Benguerir · Étude historique et démonstration de portfolio

**Revue après passation.** La branche locale `feature/robustesse-benguerir` contient désormais le rapport de robustesse de l’équipe (`3edc591`) et la livraison du portfolio (`203b5b4`). Les deux vérificateurs hors ligne passent. Les octets des 12 sorties du portfolio enregistrés dans Git correspondent au manifeste. Voir [journal de revue](revue-commits.log). En 2020 VH, l’estimation passe de −0,45 à +0,03 point après appariement, avec un intervalle incluant zéro. Les accords optiques décrivent une classification automatique, dont le seuil utilise les témoins non signalés. La pluie des jours civils précédents laisse ouverte la question de l’humidité locale.

[Ouvrir la synthèse illustrée](../../../cases/benguerir-opera-history/output/portfolio/index.html) · [Atlas interactif](../../../cases/benguerir-opera-history/output/atlas-interactif.html) · [Contrôles](checks.json) · [Commandes](commands.log)

## Demande et décisions

Livrer les étapes 2 à 4 de l’étude étudiante sur données publiques de Benguerir. Reprise du [plan scientifique](../../research/2026-11-18-public-data/PLAN_ETUDE.md), du [calcul historique](../20261119T021635Z-opera-maps/REPORT.md) et du [protocole apparié déjà figé](../../../cases/benguerir-opera-robustness/protocol.json). La sélection d’année et les 37 cartes existaient. Ajout d’une synthèse accessible depuis l’atlas, avec retour à la persistance VV de l’été choisi. Les filtres, le zoom et les GeoTIFF ont été revérifiés sur ordinateur.

Le [protocole complémentaire](../../../cases/benguerir-opera-history/protocole-portfolio.json) définit le recoupement descriptif optique sur l’emprise, le contexte pluviométrique et une réserve saisonnière. Document écrit avant les lectures optiques et pluviométriques de ce complément, après examen des résultats radar. Les seuils radar et la construction des témoins relèvent du protocole apparié préexistant. La réserve est le printemps 2023, sélectionné sur métadonnées pour sa série complète hors des saisons déjà exploitées. Huit passages admissibles, sans date commune avec les 46 passages d’été. Les pixels de cette réserve n’ont pas été ouverts dans cette mission. Le futur test examinera la transférabilité au printemps.

## Résultats réels

- **Radar.** Run historique `20261119T022113123928Z`. Le calcul apparié de l’équipe `20261124T183314892396Z` porte sur 39,5316 km² des 39,5442 km² observés. Au seuil de 2 dB en 2024, les écarts historiques étaient d’environ +0,50 et +1,14 point (VV, VH). Avec les témoins appariés, ils sont de +0,73 point en VV (IC 95 % sur blocs de 1 km +0,01 à +1,42 ; sur 2 km −0,19 à +1,67), et +1,41 en VH (+0,76 à +2,07 ; +0,46 à +2,38). En VH les bornes inférieures restent positives aux trois seuils et aux deux tailles de blocs. En 2020, les deux intervalles principaux recouvrent zéro. En 2021, 2022 et 2023, les deux écarts sont négatifs avec leurs intervalles entièrement sous zéro. En 2025, seul l’écart VV est distinguable de zéro à 2 dB.
- **Optique.** Douze scènes Sentinel‑2 L2A et douze lignes de résultats. Le pixel optique natif au centre de chaque cellule radar est comparé après filtrage SCL et contrôle des bandes rouge et proche infrarouge aux deux dates. Les fichiers exportés identifient les scènes et les dates UTC effectives. En 2024, 470/1 047 cellules VV persistantes et 19 402/42 891 autres sont observables. La médiane de |ΔNDVI| est respectivement 0,01382 et 0,01523. Conclusion limitée au support observable et à l’indice de végétation. Aucune annotation visuelle ni classification d’une opération.
- **Pluie.** 46 dates, deux cumuls par passage, 92 concordances avec le calcul d’équipe `20261124T183537363074Z` (tolérance 0,005 mm). Contrôle commun du même produit, contexte régional. Sur 40 transitions par polarisation, une variation collective en VH, aucune transition classée localisée selon la règle du protocole apparié. Les jours entiers UTC excluent la pluie du matin du passage.
- **NISAR.** La distance minimale entre les deux séries archivées est de 290 jours. Le seuil de recoupement est de trois jours ; aucun couple contemporain pour l’atlas d’été.
- **Publication locale.** `PORT-a85ff36990739702`, identifiant dérivé des empreintes des sorties. Les 12 sorties, les 41 entrées du manifeste et les 81 sorties historiques ont été vérifiées. Les CSV optique et pluie sont identiques entre la lecture réseau et la reproduction depuis le cache. La synthèse est stable à la seconde génération. [Manifeste scientifique](../../../cases/benguerir-opera-history/output/portfolio/manifest.json).

## Reprendre et démontrer

Dans l’interface, ouvrir **Pilote public 2025 → Cartes 2020–2025 → Résultats de l’étude et témoins appariés**. L’adresse locale est `/historique/portfolio/index.html`. Les liens d’année reviennent à la carte choisie et le rapport fonctionne aussi depuis le disque. Depuis la racine, après installation de l’environnement du dépôt et en présence des sorties d’équipe de robustesse et de pluie :

```powershell
.\.venv\Scripts\python.exe scripts/portfolio_context.py optique --offline
.\.venv\Scripts\python.exe scripts/portfolio_context.py pluie --offline
.\.venv\Scripts\python.exe scripts/render_portfolio.py
.\.venv\Scripts\python.exe scripts/render_opera_viewer.py
.\.venv\Scripts\python.exe docs/agent-history/20261124T182745Z-portfolio-benguerir/verify.py
```

Les deux premières commandes utilisent `.cache/portfolio-benguerir/`. En l’absence de cache, omettre `--offline` pour relire les sources publiques. Les identifiants optiques publiés sont réutilisés lorsqu’ils sont disponibles. Les réponses brutes NASA POWER incluent des métadonnées de service susceptibles d’évoluer ; comparer les valeurs et les empreintes des sorties lors d’une nouvelle collecte. [NASA POWER](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/) · [Sentinel‑2 L2A](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html).

## Git et limites

Dépôt `nasa-in-mining`, branche `feature/robustesse-benguerir`. SHA initial observé `9b52fef34949ce867070262bbb77ad24919a157b`. L’équipe a continué à commiter pendant ce travail. SHA observé aux vérifications finales `ec3dc7bbdaaadf3a8d593f8cbde95f034adc3861`. Code radar apparié `c52c21d6919dd406dc172d97ecfa0e956832926b`. Livraison portfolio locale non commitée dans cette session. Les empreintes des scripts de calcul figurent dans le manifeste. Fichiers modifiés ou ajoutés : `scripts/portfolio_context.py`, `scripts/render_portfolio.py`, `scripts/render_opera_viewer.py`, `cases/benguerir-opera-history/{atlas_zoom.js,protocole-portfolio.json,rapport-portfolio.html,output/atlas-interactif.html,output/portfolio/}`, `web/e2e/portfolio.spec.ts`, le README et ce dossier de passation.

Le premier parcours navigateur a réussi ses assertions et nécessité l’arrêt manuel de son propre serveur pour rendre la main. Sa fermeture est enregistrée avec intervention. Le second essai sur la version finale a réussi sans intervention, avec port libéré. La suite intégrale du dépôt n’a pas été relancée. Les emprises sont cartographiques et les changements sont des observations de surface. La réserve reste à évaluer ultérieurement, avec les règles figées.

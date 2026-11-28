# NASA in Mining

Observation de sites miniers avec les produits radar NISAR : une étude exploratoire réelle (mine de phosphate de
Benguerir, Maroc, juin–octobre 2026), un pipeline reproductible, une API légère et une interface web sur ordinateur, en français.

**Périmètre de l’interface.** Concevoir et tester les nouvelles fonctionnalités sur ordinateur, en français, avec souris et clavier. Le même périmètre s’applique à l’atlas et aux vues NISAR.

**Niveau de présentation : étude exploratoire calculée, avec associations entre observations et limites explicites.**
Aucune observation de terrain n'a été utilisée ; les produits NISAR sont provisoires.

**Étés 2015–2017 publiés (28 novembre 2026, amendement 1.0.6, décision a posteriori).** À la demande du propriétaire, le calcul corrigé 1.0.5 est publié malgré l’échec du critère sur la surface lisse : l’empreinte (+2,7 %) et les résidus (+0,4 %) respectent leurs limites au contrôle 2019. La surface lisse 2015–2017 et les changements qui en dépendent sont masqués. Ouvertures 2016–2017 : 356 et 435 ha, à vérifier. [Passation](docs/agent-history/20261128T194500Z-publication-2015-2017/REPORT.md).

**Réintégration de 2015–2017 tentée (28 novembre 2026, amendement 1.0.5).** Les images de l’autre catalogue ont été corrigées par bande (estimation sur 2018, contrôle indépendant sur 2019). L’empreinte (+2,7 %) et les résidus (+0,4 %) respectent leurs limites, mais pas la surface lisse (+24,7 % pour ±20 %) : le calcul n’est pas publié et le repli 1.0.4 reste en ligne. [Passation et décision à prendre](docs/agent-history/20261128T190000Z-reintegration-2015-2017/REPORT.md).

**Correction des ouvertures 2016–2019 (28 novembre 2026, amendement 1.0.4).** Les fortes ouvertures de 2016–2017 venaient surtout de surfaces déjà remaniées en 2015 que le modèle ne reconnaissait pas sur les images de l’autre catalogue. Un modèle réentraîné les réduisait (744 et 777 ha → 378 et 474 ha) mais n’a pas atteint les critères fixés avant le calcul ; il n’est pas publié. Le repli prévu est publié : ouverture confirmée sur deux étés, empreinte cumulée à partir de 2018 (129 ha/an en moyenne sur 2019–2024), étés 2015–2017 en cartes indicatives. [Passation](docs/agent-history/20261128T180000Z-correction-2015-2017/REPORT.md).

**Étés 2015–2017 ajoutés au suivi des travaux (28 novembre 2026, amendement 1.0.3).** La série couvre désormais 2015–2025 avec le même modèle ; les classes 2018–2025 sont identiques pixel à pixel. Les images 2015–2017 viennent d’un autre catalogue (Planetary Computer) : à dates égales en 2018, l’empreinte de l’année ressort −8,8 % et la surface remaniée lisse −69 % (critère de publication fixé avant le calcul satisfait, ±10 % sur les résidus et l’empreinte). Les surfaces 2015–2017 et les ouvertures 2016–2018 sont donc à lire avec prudence. [Passation](docs/agent-history/20261128T160000Z-etes-2015-2017/REPORT.md).

**Outil de suivi des travaux (28 novembre 2026).** L’application s’ouvre désormais sur l’outil de suivi destiné à la planification minière à long terme (`/`). Il comprend une vue générale, des cartes d’évolution (état du site, changements de l’année, année d’ouverture, année des résidus, comparaison au rideau), cinq courbes de suivi, ainsi que les données et fichiers SIG. L’étude NISAR est à `/etude`. [Passation](docs/agent-history/20261128T141500Z-outil-planification/REPORT.md).

**Suivi des surfaces de résidus et d’exploitation (28 novembre 2026).** La page `/suivi` cartographie chaque été 2018–2025 la mine de Benguerir par une forêt aléatoire appliquée aux images Sentinel‑2 à 10 m (choix de l’optique plutôt que du radar : résolution et nature des matériaux). Elle suit la surface de résidus et la surface exploitée cumulée (4 629 ha en 2018, 5 753 ha en 2025). Cartes provisoires : les étiquettes d’apprentissage sont celles de l’agent, non vérifiées par une personne. [Passation](docs/agent-history/20261128T125500Z-suivi-surfaces/REPORT.md).

**Robustesse des changements radar à Benguerir (24 novembre 2026).** Avec des témoins appariés en pente et en couverture du sol (8 secteurs à 1–10 km, hors emprises minières publiques), l’excès de changements persistants de l’été 2024 se maintient en VH (+1,41 point, IC 95 % +0,76 à +2,07) et, plus fragilement, en VV (+0,73 point, IC 95 % +0,01 à +1,42 ; l’intervalle à blocs de 2 km contient 0) ; la seconde géométrie T045 donne aussi un excès en 2024. Les autres étés montrent un déficit ou un écart non distinguable de 0. Graphique des six étés en tête de `/historique/`. [Rapport de passation](docs/agent-history/20261124T181412Z-robustesse-benguerir/REPORT.md) · [figure](cases/benguerir-opera-robustness/output/figure_six_etes.png) · [CSV](cases/benguerir-opera-robustness/output/robustness.csv).

**Vue d’ensemble de tous les résultats (24 novembre 2026).** La page `/resultats` présente chaque résultat publié. On y lit sa question, son constat recalculé depuis les fichiers publiés, son statut (données, calcul, comparaison, absence de validation terrain), son exécution et ses fichiers. Une barre de navigation commune la relie à l’étude NISAR, au pilote et aux cartes 2020–2025. [Passation](docs/agent-history/20261124T201500Z-interface-resultats/REPORT.md).

**Frises de dates (25 novembre 2026).** Dans l’étude NISAR, le cas v2, le pilote, les images optiques et l’atlas, les listes de dates sont remplacées par une frise. On la parcourt à la souris, au clavier (flèches, Début, Fin, Espace) ou en lecture automatique, et la carte, sa légende et ses mesures suivent la date affichée. [Passation](docs/agent-history/20261125T110900Z-frise-dates/REPORT.md).

**Volumes exploités : scénario à hypothèses (25 novembre 2026).** Aucun volume n’est mesurable avec les données publiques. La page `/volumes` combine la surface optique qui change chaque année avec des hypothèses de terrain modifiables : part excavée, profondeur, épaisseur phosphatée, masses volumiques. Chaque hypothèse affiche sa valeur par défaut, sa plage et sa source. Le résultat est un scénario, pas une mesure. [Passation](docs/agent-history/20261125T150000Z-volumes-scenario/REPORT.md).

**Démo de portfolio.** Dans l’atlas, ouvrir **Résultats de l’étude et témoins appariés**. La [synthèse des six étés](cases/benguerir-opera-history/output/portfolio/index.html) présente l’incertitude du contraste radar, douze images optiques datées et le contexte de pluie pour 46 passages. Chaque année du tableau ouvre sa carte de persistance. [Rapport de passation et reproduction](docs/agent-history/20261124T182745Z-portfolio-benguerir/REPORT.md).

**Orientation prioritaire — 18 novembre 2026 : projet étudiant fondé exclusivement sur des sources publiques.** Le propriétaire n'a pas d'accès opérateur OCP ; le livrable vise une étude reproductible des changements de surface, de leur persistance et de leur contexte optique/pluviométrique, sans revendiquer de validation terrain ou de contour officiel.
La [recherche de sources et ses vérifications](docs/research/2026-11-18-public-data/REPORT.md) confirme des archives OPERA/Sentinel-1 sur Benguerir et un jeu public d'emprises minières : [sources](docs/research/2026-11-18-public-data/SOURCES.md), [plan scientifique](docs/research/2026-11-18-public-data/PLAN_ETUDE.md), [prochain prompt : pilote public](docs/research/2026-11-18-public-data/PROMPT_AGENT.md).
Le **pilote public 2025 est calculé et disponible dans l'interface** via « Pilote public 2025 » (`/pilot`). Il couvre 14 dates OPERA/Sentinel‑1C, deux scènes Sentinel‑2 et la pluie IMERG. Le [rapport d'exécution](docs/agent-history/20261118T214803Z-public-data-pilot/REPORT.md) donne les résultats, les limites et les commandes pour reproduire l'analyse. [Vérifications](docs/agent-history/20261118T214803Z-public-data-pilot/checks.json).
L’**inventaire OPERA 2020–2025 est complet sur l’emprise interrogée**, avec 2021 et 2023 vérifiés au catalogue NASA CMR. La [passation](docs/agent-history/20261118T233153Z-opera-history/REPORT.md) décrit la [table par passage](docs/agent-history/20261118T233153Z-opera-history/tables/acquisitions.csv) et la [sélection recommandée de 46 dates estivales](docs/agent-history/20261118T233153Z-opera-history/tables/priority_summers.csv) sur Sentinel‑1A T154. La couverture est estimée à partir des empreintes géométriques du catalogue.
Les **276 GeoTIFF des 46 dates T154 sont téléchargés et vérifiés** dans le cache local `.cache/opera-history-t154/`. Le [rapport de téléchargement](docs/agent-history/20261119T011856Z-opera-download/REPORT.md) contient la provenance et le [manifeste des fichiers](docs/agent-history/20261119T011856Z-opera-download/download_manifest.json).
Les **37 cartes historiques T154 sont calculées**. L’atlas local est disponible via « Cartes 2020–2025 » depuis le pilote ou à l’adresse `/historique/`. Les [résultats et contrôles](docs/agent-history/20261119T021635Z-opera-maps/REPORT.md) couvrent les variations saisonnières VV/VH, leur persistance et leur récurrence, l’écart 2025–2020 et le support commun des pixels.
L’[atlas interactif](cases/benguerir-opera-history/output/atlas-interactif.html) permet de zoomer à la molette ou avec +/− et de se déplacer à la souris ou au clavier. [Passation de la version ordinateur en français](docs/agent-history/20261123T162604Z-interface-fr-ordinateur/REPORT.md).

**Orientation du 16 novembre 2026 : Benguerir OCP uniquement, étude de changements de surface.** À partir de l'[audit](docs/audit/2026-11-16/AUDIT.md)
et du [plan](docs/audit/2026-11-16/PLAN_EXECUTION.md), la branche `feature/benguerir-surface-study` ajoute une étude de variation de
rétrodiffusion NISAR GCOV (gamma-0 en dB, qualité par pixel, référence temporelle, recoupement Sentinel-2 compté par couple
optique distinct, protocole de références indépendantes) : [docs/SURFACE_STUDY.md](docs/SURFACE_STUDY.md). Elle est **exploratoire et non
validée** : le périmètre est une carte historique (revue humaine en attente) et aucune référence indépendante n'a été évaluée.
L'interface s'ouvre sur cette étude ; la v2 (cohérence) reste accessible en « Cas historique v2 ». Les résultats ci-dessous sont ceux de la v2.

**Revue après réalisation :** [évaluation du 16 novembre](docs/audit/2026-11-16-followup/REVIEW.md) et
[prochain prompt d'exécution](docs/audit/2026-11-16-followup/PROMPT_AGENT.md). Le calcul a été reproduit ; le paquet
d'annotation et les critères d'évaluation nécessitent des corrections avant une revue indépendante.
**Correction des fondations de l'évaluation (même jour, locale, non poussée) :** [rapport de passation](docs/agent-history/20261116T145009Z-validation-foundations/REPORT.md), [checks.json](docs/agent-history/20261116T145009Z-validation-foundations/checks.json), [comparaison avant/après](docs/agent-history/20261116T145009Z-validation-foundations/comparison/COMPARISON.md) : référence temporelle mutuellement disjointe (8 fenêtres sur 13 gardent un signalement), paquet d'annotation réellement aveugle, aucun lot encore apte à étayer une validation.
Chaque agent doit désormais laisser une [trace de passation](docs/AGENT_HANDOFF.md), conformément à [AGENTS.md](AGENTS.md).

**Réception du 18 novembre 2026 :** [revue vérifiée](docs/audit/2026-11-18/REVIEW.md) et
[mission](docs/audit/2026-11-18/PROMPT_AGENT.md) (état avant correction).

**État courant — 18 novembre 2026, clôture technique exécutée (locale, non poussée, branche `feature/technical-closure`) :** [rapport de passation](docs/agent-history/20261118T034500Z-technical-closure/REPORT.md),
[checks.json](docs/agent-history/20261118T034500Z-technical-closure/checks.json), [comparaison](docs/agent-history/20261118T034500Z-technical-closure/COMPARISON.md), [commandes](docs/agent-history/20261118T034500Z-technical-closure/commands.log).
Run publié `20261118T035545Z` (radar, fenêtres et paquet `PK-61e8c6ff068319c9` inchangés). **Inventaire optique par produit** ([INVENTORY.md](cases/benguerir-surface-study/optical_inventory/INVENTORY.md), protocole 1.3.1) : groupes stricts de réserve catalogue 4, possibles 2, confirmés 1 pour 3 requis ;
aucun lot strict à trois groupes n'est constitué et il ne peut pas l'être avec ces catalogues, cette période et cette emprise (rien n'est dit au-delà). **Lanceur E2E** à fin bornée même si l'arrêt est refusé ; **évaluation d'un paquet historique** séparée de l'étude courante.
**Aucune annotation, aucune revue humaine, aucune validation** : [travail technique achevé, accès manquants et actes humains](docs/HUMAN_INPUTS_NEEDED.md). Missions précédentes : [références indépendantes](docs/agent-history/20261118T012650Z-independent-reference-readiness/REPORT.md).

**Revue reçue — 18 novembre 2026 (état avant cette clôture) :** [revue et erratum](docs/audit/2026-11-18-readiness/REVIEW.md), [contrôles observés](docs/audit/2026-11-18-readiness/checks.json) et [prompt exécuté](docs/audit/2026-11-18-readiness/PROMPT_AGENT.md).
Ses constats sur l'inventaire (qualités non évaluées, désaccords masqués) et sur le lanceur (attente indéfinie si l'arrêt échoue) sont traités ; son erratum (28 unités partiellement observées) est confirmé.

**Réception de la clôture — 18 novembre 2026 :** [évaluation vérifiée](docs/audit/2026-11-18-closure/REVIEW.md),
[contrôles](docs/audit/2026-11-18-closure/checks.json) et [prochaine mission : dossier scientifique et collecte](docs/audit/2026-11-18-closure/PROMPT_AGENT.md).
148 tests Python, 22 tests web et l'inventaire 4/2/1 confirmés. Le lanceur rend la main sans intervention en environnement restreint
(10/14 tests, quatre assertions d'arrêt échouées) et passe 14/14 hors restriction. La suite porte sur les preuves indépendantes et le périmètre ; l'étude reste non validée.

## Question et observable

Pour chaque paire d'acquisitions NISAR, quelles parties du périmètre cartographié de la mine présentent une cohérence
plus faible que celle des terrains témoins de la même paire ? L'observable est une **faible cohérence relative au
témoin**. Ce n'est ni une baisse mesurée du même pixel dans le temps, ni une surface « changée ». La cohérence dépend
des remaniements, mais aussi de l'humidité, de la végétation, du bruit, de la géométrie de visée et de la surface.

L'application ne détecte ni minerai, ni teneur, ni production, ni volume ; elle n'attribue pas de cause, ne prédit pas
de rupture et ne qualifie jamais une zone de « stable », « inactive » ou « sûre ».

## Résultat en bref (exécution publiée)

- 15 paires analysées sur 17 ; 2 écartées parce que le masque du produit déclare invalide l'acquisition du 2026-09-07.
- Le périmètre dépasse le taux du témoin (évalué hors calibration) dans les 13 paires de 12 jours, d'un facteur
  1,2 à 2,6 ; l'intervalle par blocs n'exclut 1 que pour 2 paires, et l'excès disparaît au quantile 5 %.
- Les deux orbites désignent les mêmes secteurs (5 fenêtres appariées) ; Sentinel-2, en comparaison stricte (3 paires),
  montre une association nette mais un faible recouvrement absolu.
- Une zone de 0,31 km² (Z1) est sous le seuil dans toutes les paires de 12 jours des deux orbites, avec une signature
  optique d'humidification ou d'assèchement (hypothèse) : c'est la vérification proposée en priorité.

Détails : [docs/SCIENTIFIC_VALIDATION.md](docs/SCIENTIFIC_VALIDATION.md), comparaison avec la v1 :
[docs/COMPARISON_V1_V2.md](docs/COMPARISON_V1_V2.md), méthode : [docs/METHOD.md](docs/METHOD.md), feuille de route :
[ROADMAP_DECISIONS.md](ROADMAP_DECISIONS.md), décisions : [DECISIONS.md](DECISIONS.md).

## Comparer huit étés en images optiques

Dans **Images optiques → Relief ASTER**, consulter la [carte topographique exploratoire](http://127.0.0.1:8000/optique#relief) et les GeoTIFF du 20 février 2018 au 16 mars 2025. Les témoins donnent un seuil de détection de 55,97 m ; une seule paire exploitable ne permet pas de chiffrer les volumes ou le tonnage. [Résultats et contrôles](docs/agent-history/20261125T103303Z-aster-deblais/REPORT.md).

Pour approfondir la mesure des matériaux déplacés, la [note sur les sondages publics de Benguerir et la stéréoscopie ASTER](docs/agent-history/20261125T102746Z-geologie-volumes/REPORT.md) identifie deux modèles d’altitude candidats et les paramètres géologiques disponibles par couche.

Ouvrir **Images optiques** dans le menu principal, ou directement [la rubrique locale](http://127.0.0.1:8000/optique). Le sélecteur de période synchronise les cartes, les surfaces, les acquisitions et les fichiers à télécharger. L’option « Afficher les 32 acquisitions » ouvre le catalogue complet. [Passation de l’intégration et contrôles](docs/agent-history/20261125T100335Z-interface-optique/REPORT.md).

Dans **Vue d’ensemble → Comparateur optique de Benguerir**, déplacer le séparateur pour comparer les étés **2018 et 2025**. Le menu propose aussi les sept intervalles annuels et la comparaison historique 2021–2025. La vue « Changement spectral » indique où la réflectance franchit le seuil de changement. La vue « Surface comparable » indique où les observations permettent la mesure. De 2018 à 2025, au seuil de 0,05, le changement concerne 2 110,72 ha sur 3 954,44 ha comparables dans l’emprise de recherche (53,38 %), contre 20,71 % dans la zone témoin. La part attribuable aux opérations minières reste indéterminée. [Comparateur hors ligne](cases/benguerir-opera-history/output/optique/index.html) · [Étude étendue et vérifications](docs/agent-history/20261125T013012Z-optique-2018/REPORT.md) · [Publication historique 2021–2025](docs/agent-history/20261124T224504Z-atlas-optique/REPORT.md).

## Lancer la démonstration (Windows / PowerShell)

Prérequis : Python ≥ 3.10, Node ≥ 22. Aucune donnée scientifique, aucun jeton et aucun accès Internet ne sont
nécessaires après l'installation : le cas publié (`cases/benguerir/output/`, environ 14 Mo) est versionné.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[api,test]"
cd web; npm ci; npm run build; cd ..
.\.venv\Scripts\python.exe -m nasa_in_mining serve
```

Ouvrir http://127.0.0.1:8000 (ou `--port 8010` si ce port est pris). L'étude de surface est servie sous `/api/studies`. **Mode hors ligne** : l'application et le serveur local fonctionnent sans Internet
(polices, worker MapLibre, fonds Sentinel-2 datés et couches servis localement) ; seul le fond OpenStreetMap, proposé
en option, demande un accès réseau. L'état affiché est partageable par l'URL : `?lang=fr&case=…&run=…&pair=…&layer=…`.

API : `/api/health`, `/api/cases` (exécution publiée et exécutions locales vérifiées), `/api/cases/{id}?run=…`,
`/api/cases/{id}/files/{chemin}?run=…`, documentation `/api/docs`. Développement de l'interface : service sur le port
8000 puis `cd web; npm run dev`.

## Lire les résultats

1. **Question** — l'observable et ses causes possibles.
2. **Site et données** — périmètre daté (OSM 2020, pas une concession), témoins, dates radar UTC, motifs de rejet,
   couverture optique mesurée.
3. **Observations** — chaque valeur est un bouton qui ouvre sa provenance (unité, intervalle, paire, granule, DOI,
   fichiers SHA-256). Comparer la part du périmètre au **taux du témoin évalué**, lire l'intervalle, puis la table de
   sensibilité (3 quantiles × 4 témoins), l'incertitude de périmètre et la stabilité des zones.
4. **Qualité et preuves** — niveaux de preuve et leurs critères ; fenêtres appariées entre orbites ; comparaisons
   Sentinel-2 avec effectifs absolus (un rapport élevé peut reposer sur peu de pixels) ; LOS rapportée, non interprétée.
5. **Vérifications suivantes** — fiches par zone : observation, paires, hypothèses alternatives, informations à recueillir.

La carte affiche toujours la date de son fond ; un avertissement apparaît si ce fond ne correspond pas à la paire.
La vue imprimable garde une carte statique, la légende, les dates, les sources et les limites.

## Recalculer l'étude de surface depuis les données

Commandes exactes dans [docs/SURFACE_STUDY.md](docs/SURFACE_STUDY.md) (`fetch_benguerir_gcov.py` pour les 21 crops GCOV, puis
`python -m nasa_in_mining study-run --case casesenguerir-surface-study`). Le cas v2 se recalcule ainsi :

```powershell
.\.venv\Scripts\python.exe scripts\build_benguerir_zones.py           # zones OSM (option --fetch)
$env:EARTHDATA_TOKEN = "<jeton>"    # ou fichier .earthdata_token à la racine (ignoré par Git)
.\.venv\Scripts\python.exe scripts\fetch_benguerir_nisar.py           # inventaire CMR paginé + recadrage GUNW
.\.venv\Scripts\python.exe scripts\fetch_benguerir_sentinel2.py       # Sentinel-2 (public) + WorldCover
.\.venv\Scripts\python.exe -m nasa_in_mining case-run --case cases\benguerir --data data
.\.venv\Scripts\python.exe scripts\report_tables.py                   # tableaux de la documentation
```

Chaque exécution s'écrit dans `cases/benguerir/runs/<id>/` (non versionné) et n'est publiée dans `output/` qu'après
vérification du contrat, des fichiers et des empreintes (`--no-publish` pour ne pas publier). Les données lues
(environ 700 Mo) restent dans `data/`, ignoré par Git.

## Vérifier

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests          # 105 tests
cd web; npm run typecheck; npm test; npm run build; npm run e2e       # 21 tests unitaires, 22 parcours navigateur (axe inclus)
```

Le parcours navigateur démarre le service sur le port 8799 et nécessite une fois
`npx playwright install chromium --only-shell`. Rapport : [docs/SOFTWARE_VALIDATION.md](docs/SOFTWARE_VALIDATION.md).

## Organisation

| Dossier | Contenu |
|---|---|
| `src/nasa_in_mining/` (modules hérités) | traitements extraits de NASA_SAR, inchangés (empreintes `UPSTREAM.json`) |
| `src/nasa_in_mining/access/` | CMR et STAC paginés, lecture partielle HDF5 NISAR, Sentinel-2, WorldCover |
| `src/nasa_in_mining/mining/` | statistiques, comparaison optique, conclusions, pipeline, contrat `MiningCase` 2.0, exports |
| `src/nasa_in_mining/surface/` | étude de surface : rétrodiffusion, qualité, référence temporelle, références, périmètre, rapport, contrat 3.0 |
| `src/nasa_in_mining/api.py` | FastAPI en lecture seule (cas v2 et études) |
| `contract/mining_case.schema.json` | schéma JSON du contrat (source des types TypeScript générés) |
| `cases/benguerir/` | configuration, zones, inventaires datés, exécution publiée (v2, référence inchangée) |
| `cases/benguerir-surface-study/` | protocole figé, configuration, périmètre, inventaires CMR/OPERA, étude publiée (contrat 3.0) |
| `web/` | interface React + TypeScript + Vite + MapLibre |
| `docs/` | périmètre, sources, méthode, validations, comparaison v1/v2, tableaux générés |

## Sources et licences

NISAR : NASA/JPL, ASF DAAC (DOI 10.5067/NIL2GUNW-P1). Sentinel-2 : « Contains modified Copernicus Sentinel data 2026 ».
ESA WorldCover 2021 : CC BY 4.0. Zones : © OpenStreetMap contributors, ODbL. Provenance du code extrait :
[PROVENANCE.md](PROVENANCE.md) ; la licence du code amont reste à clarifier avec ses auteurs.

# Extension optique de Benguerir aux étés 2018, 2019 et 2020

Le propriétaire a approuvé l’extension Sentinel‑2A proposée après vérification au catalogue. La demande porte sur le même site et sur une comparaison directe des étés 2018 et 2025, ainsi que sur les années intermédiaires. [Cadrage de l’étude publique](../../research/2026-11-18-public-data/PLAN_ETUDE.md) · [Étude optique de départ](../20261124T224504Z-atlas-optique/REPORT.md).

## Résultat

Les 32 acquisitions couvrent huit étés. Chaque composite utilise trois acquisitions, avec au moins deux observations claires par pixel. Une quatrième acquisition distincte sert au contrôle. Les mesures portent sur la réflectance de surface de quatre bandes à 20 m. Les vues en couleurs naturelles sont produites à 10 m. Le comparateur s’ouvre sur 2018–2025. Les sept intervalles annuels et 2021–2025 sont proposés dans le même menu. [Comparateur](../../../cases/benguerir-opera-history/output/optique/index.html) · [Dates et sources](../../../cases/benguerir-optique/scenes.json).

| Comparaison ajoutée | Surface comparable dans l’emprise | Surface au-dessus ou au seuil de 0,05 | Part dans l’emprise | Part dans le témoin |
| --- | ---: | ---: | ---: | ---: |
| 2018–2025 | 3 954,44 ha | 2 110,72 ha | 53,38 % | 20,71 % |
| 2018–2019 | 3 954,44 ha | 843,08 ha | 21,32 % | 9,47 % |
| 2019–2020 | 3 733,60 ha | 455,76 ha | 12,21 % | 3,65 % |
| 2020–2021 | 3 733,60 ha | 271,32 ha | 7,27 % | 2,14 % |

Entre 2018 et 2025, sur 13 832,76 ha comparables dans le témoin, 2 864,88 ha franchissent le seuil. L’écart de proportion entre l’emprise et le témoin atteint 32,67 points. Au seuil de 0,03 les proportions atteignent respectivement 73,51 % et 48,88 %. Au seuil de 0,07 elles atteignent 37,46 % et 7,18 %. Les deux acquisitions de contrôle (26 juillet 2018 et 31 juillet 2025) sont exploitables sur 2 050,52 ha des pixels signalés dans l’emprise. Sur 1 960,28 ha, elles retrouvent un changement au seuil principal et de direction spectrale concordante. [Dénominateurs et mesures](../../../cases/benguerir-opera-history/output/optique/surfaces.csv).

Ces surfaces décrivent une différence d’état entre deux étés. Une même cellule peut changer pendant plusieurs intervalles. L’emprise historique reste une géométrie de recherche et le témoin optique est géographiquement filtré, sans appariement sur le relief et la couverture du sol. La végétation, l’humidité et les conditions d’acquisition peuvent contribuer aux différences. La vérification de juillet repose sur le même capteur. Une extension à d’autres capteurs ou une attribution des surfaces à des opérations minières demanderait d’autres preuves.

## Exécution et contrôles

- Branche locale `feature/robustesse-benguerir`, départ `ee47940b46b9de060e2e7ec84cb36024fc885164`. Le commit `44b0ca2dadd4fd694945121bb9e34487e29bc7cd` contient le protocole 1.1.0, les scènes et le code du calcul. Le commit `9abf753610a7d140a5957f70acac93268776bd42` contient les cartes publiées et le vérificateur.
- Le calcul `S2-ef920fa68d4d18ae` contient 49 produits et un manifeste. Les 12 nouvelles acquisitions étendent la sélection historique sans renouveler les dates déjà publiées. Les témoins, les seuils, la saison et le calcul spectral sont ceux de la publication précédente. Les 26 cartes, les 20 fiches d’acquisition et les 30 lignes de mesures historiques ont été comparées à la publication Git précédente. Le protocole, les entrées, les sorties et les empreintes des découpes sont traçables. [Manifeste](../../../cases/benguerir-opera-history/output/optique/manifest.json).
- Le vérificateur indépendant du producteur recompte les surfaces des 54 combinaisons de période, de zone et de seuil et recalcule 4 608 distances pour 512 cellules. Pour le contrôle de juillet, le vérificateur teste les bornes des effectifs. Un second calcul entier vérifie, hors ligne, toutes les empreintes de sortie.
- Interface testée sur ordinateur, en français, depuis la vue d’ensemble. Les tests couvrent le menu des neuf périodes, les changements et le support, le curseur, le zoom et les liens vers les nouveaux GeoTIFF. [Contrôles et commandes](checks.json) · [Journal](commands.log).
- La publication précédente est toujours disponible au commit de départ. Une copie du dossier publié a aussi été conservée dans le cache local avant la permutation des répertoires. Les modifications antérieures liées au printemps 2023 (README, atlas, script, test et passation) ainsi que `.vscode/` restent hors de ces commits. Aucun envoi externe.

Pour refaire le calcul depuis la racine avec l’environnement du projet, exécuter successivement

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/fetch_optical_atlas.py
.\.venv\Scripts\python.exe -X utf8 scripts/run_optical_atlas.py
.\.venv\Scripts\python.exe -X utf8 scripts/verify_optical_atlas.py
```

Les images se téléchargent publiquement lors de la première exécution. Une fois les découpes présentes dans le cache, `fetch_optical_atlas.py --offline` permet de vérifier leurs empreintes.

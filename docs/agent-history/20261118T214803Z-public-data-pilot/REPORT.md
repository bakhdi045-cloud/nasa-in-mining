# Pilote public de Benguerir sur les archives de 2025

La demande de reprise directe est exécutée. Le cas `benguerir-public-pilot` est calculé sur des observations publiques et consultable dans l'application via **Pilote public 2025**. L'étude examine les variations de rétrodiffusion dans l'emprise cartographiée, avec des témoins, deux observations Sentinel‑2 et un contexte pluviométrique.

## Cadrage exécuté

Le [prompt de départ](../../research/2026-11-18-public-data/PROMPT_AGENT.md) proposait un pilote commun avec le cas NISAR du dépôt. La date de référence de la session est le 12 mars 2026. Les acquisitions NISAR de juin à novembre 2026 affichées dans le cas archivé sont hors de cette borne. Pour travailler sur une période historique, j'ai retenu **mai à octobre 2025** et plafonné la date de génération des produits au 12 mars 2026. Les identifiants de calcul utilisent l'horloge du poste, qui indique novembre 2026. Les deux séries ont des périodes disjointes et la comparaison temporelle entre radars reste à faire.

La [spécification du pilote](../../../cases/benguerir-public-pilot/protocol.json) a été écrite après examen des métadonnées et avant lecture des pixels. La sélection conserve Sentinel‑1C sur l'orbite T045, produit OPERA RTC-S1 v1.0, deux bursts IW2 et les polarisations VV et VH. Les masques dynamiques du produit excluent remplissage, ombre et repliement. Pour chaque pixel, le même burst fournit toutes les valeurs d'analyse. Les cinq premières acquisitions, du 25 mai au 12 juillet, forment une référence médiane par pixel. Une variation est dite persistante si les trois acquisitions des 4, 16 et 28 octobre dépassent toutes le même seuil signé par rapport à cette référence. Les seuils prédéfinis sont 1,5, 2 et 2,5 dB. [Guide du produit OPERA RTC-S1 (ASF)](https://hyp3-docs.asf.alaska.edu/guides/opera_rtc_product_guide/).

## Observations mesurées

Les **14 dates** passent le seuil de couverture. L'emprise d'étude et les deux scénarios de témoins comptent 100 % de centres de cellules valides sur le support commun de cette série. C'est une propriété de la grille et du masque employés. Les **84 recadrages**, soit deux bursts et trois fichiers par date, occupent 40,62 Mo. La lecture par plages à travers GDAL/Python a échoué sous Windows. Le téléchargement des petits GeoTIFF individuels a donc été utilisé, avec une limite de 12 Mio par fichier, pour 409,62 Mo reçus au total.

| Polarisation, seuil 2 dB | Zone d'étude | Témoin initial | Témoin filtré |
|---|---:|---:|---:|
| VV | 6,04 % · 2,39 km² | 8,30 % | 8,44 % |
| VH | 8,65 % · 3,42 km² | 8,82 % | 8,89 % |

Le filtre retire **8,13 km²** du témoin, dont **6,46 km²** recoupent directement les emprises minières historiques et le reste résulte de la marge de 90 m. À 2 dB le taux de persistance dans l'emprise est inférieur aux deux témoins pour VV et VH. La relation reste dans ce sens aux trois seuils en VV. En VH à 2,5 dB, elle s'inverse avec 5,43 % dans l'emprise contre 4,86 % pour le témoin filtré. Cette sensibilité limite la généralisation à d'autres polarisations et seuils. Les témoins couvrent des terrains de nature variable et la comparaison est descriptive. [Polygones Maus et al. 2022, imagerie principalement 2019, CC BY-SA 4.0](https://doi.pangaea.de/10.1594/PANGAEA.942325).

**Recoupement optique.** Les scènes du 11 juillet et du 1er novembre 2025 encadrent deux états proches des dates radar du 12 juillet et du 28 octobre, respectivement à un et quatre jours. La scène du 27 octobre avait seulement 19,49 % de pixels SCL clairs dans l'emprise et a été écartée. Sur 2 654 cellules VV persistantes avec support optique, la variation médiane de NDVI vaut +0,00041, contre −0,00024 sur les 41 284 autres cellules observées dans l'emprise. Les médianes quasi nulles laissent ouverte la possibilité de changements locaux et d'effets saisonniers. Ce recoupement mesure un indice de végétation sur deux scènes. Les opérations à l'origine des variations restent indéterminées. Contains modified Copernicus Sentinel data 2025. [Copernicus Sentinel‑2](https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2).

**Pluie.** Les 160 valeurs quotidiennes UTC IMERG de NASA POWER ont été récupérées. Les cumuls des trois jours UTC complets précédant les dates radar sont disponibles pour les 14 dates, allant de 0 à 4,57 mm. Aux trois dates terminales, ils sont de 0,00, 0,47 et 0,00 mm. L'estimation régionale et le faible éventail de cumuls observés limitent l'interprétation. L'arrosage, l'humidité locale, la végétation, la rugosité et les travaux restent des explications possibles. [Service NASA POWER et sources pluviométriques](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/).

## Livrables et reproductibilité

- [Sortie publiée localement](../../../cases/benguerir-public-pilot/output/summary.json) `20261118T214803755657Z`. [Manifeste](../../../cases/benguerir-public-pilot/output/manifest.json), 95 empreintes d'entrées, 43 fichiers de sorties vérifiés. Reproduction hors ligne `20261118T214829509699Z`, 42/43 sorties bit à bit identiques. Seul `summary.json` porte un identifiant distinct. Son contenu est identique une fois cet identifiant retiré. Les 18 proportions ont été recomptées à partir des GeoTIFF et des géométries publiées.
- [Téléchargement et géométrie](../../../scripts/fetch_public_pilot.py), [calcul](../../../scripts/run_public_pilot.py), [contrôle hors ligne](verify_public_pilot.py), GeoTIFF, CSV, GeoJSON et cartes PNG. Les recadrages d'entrée et les données tierces complètes sont dans les caches ignorés `.cache/public-pilot/` et `.cache/public-research/`. Le manifeste contient leur provenance et leurs empreintes. L'application peut servir les résultats déjà calculés sans les caches sources.
- Branche `feature/technical-closure`, HEAD initial et courant `c33ae08a6e8a1de5f1273235602f8cefc877763b`. Le code utilisé pour les deux calculs était local. Ses empreintes sont inscrites au manifeste. `.git` est en lecture seule dans cette session. Les changements sont livrés dans le dossier de travail, sans commit ni publication GitHub. La passation de recherche antérieure et les fichiers de l'équipe sont préservés. Vérification indépendante de 703/703 sorties du run historique `20261118T035545Z`.
- [Contrôles](checks.json) et [journal](commands.log). Build TypeScript/Vite, 22 tests Vitest, 4 régressions API et 24 parcours Playwright validés. Le parcours du pilote vérifie le téléchargement de la carte à la date choisie sur ordinateur et mobile, le passage en arabe et le retour à l'étude NISAR. La suite Playwright s'est terminée en 93 secondes, seule, avec port libre et aucun processus de test survivant. Les deux premiers essais cherchaient un nom de carte incorrect et sont conservés dans la trace. La suite Python complète et l'installation en clone vierge n'ont pas été rejouées.

## Lancer l'application et refaire le calcul

Depuis la racine du dépôt sous PowerShell, avec les dépendances locales déjà installées :

```powershell
npm.cmd --prefix web run build
.\.venv\Scripts\python.exe -m nasa_in_mining serve --port 8000
```

Ouvrir `http://127.0.0.1:8000/pilot?lang=fr`. La page propose les cartes de persistance, les variations par date, le support valide, la comparaison NDVI et les exports.

Avec les caches présents, lancer `python scripts/run_public_pilot.py` depuis la racine. Pour reconstruire les caches, exécuter `python scripts/fetch_public_pilot.py radar` et `python scripts/fetch_public_pilot.py context` avec les accès Earthdata existants pour ASF. Si le GeoPackage manque, le script `docs/research/2026-11-18-public-data/check_mining_polygons.py` le télécharge. L'option `--publish` sert à la première publication du cas uniquement. Les runs ultérieurs sont archivés séparément sous `cases/benguerir-public-pilot/runs/`.

## Décision sur l'extension historique

Le pilote justifie une étude historique **multiannée** avec comparaisons à saisons similaires. Le suivi de la seule orbite T045 est techniquement réalisable et les témoins affectent peu le résultat à 2 dB, tandis que la polarisation et le seuil changent l'interprétation. La suite scientifique devra inventorier les années manquantes (2021 et 2023), séparer les plateformes et les saisons, et choisir des témoins comparables en relief et en occupation du sol. L'acquisition d'une série multiannée doit suivre un protocole adapté et une vérification des changements de version. Ce dossier livre le pilote historique 2025. L'étude multiannée et la validation terrain restent hors de ses résultats.

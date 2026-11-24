# Inventaire OPERA RTC-S1 à Benguerir de 2020 à 2025

L’inventaire demandé est constitué. J’ai interrogé **2021 et 2023 en priorité**, puis actualisé les quatre années déjà sondées sur la même emprise. La série recommandée pour l’étude historique est **Sentinel‑1A, orbite descendante T154, de juin à août**, avec 46 dates candidates et un pas de 12 jours au sein de chaque été.

| Année | Granules NASA CMR | Dates UTC distinctes | Dates admissibles au filtre catalogue | Dates T154 retenues de juin à août |
|---|---:|---:|---:|---:|
| 2020 | 367 | 182 | 122 | 7 |
| **2021** | **358** | **179** | **120** | **8** |
| 2022 | 170 | 85 | 57 | 7 |
| **2023** | **186** | **90** | **60** | **8** |
| 2024 | 225 | 91 | 59 | 8 |
| 2025 | 306 | 148 | 98 | 8 |
| Total | **1 612** | **775** | **516** | **46** |

Les recensements de 2020, 2022, 2024 et 2025 retrouvent les effectifs de la [première recherche](../../research/2026-11-18-public-data/SOURCES.md). Les six requêtes ont chacune retourné le nombre exact de concepts annoncé par `CMR-Hits`. La réponse UMM de chaque année est conservée dans `catalogue/`, avec son empreinte dans le [résumé](tables/summary.json). La recherche porte sur la collection `C2777436413-ASF`, `OPERA_L2_RTC-S1_V1`, dans la boîte WGS84 `[-7.9136, 32.1641, -7.7416, 32.3480]`. Elle englobe la zone d’étude, le témoin initial et le témoin filtré du [pilote 2025](../20261118T214803Z-public-data-pilot/REPORT.md). [Documentation NASA CMR](https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html).

## Lire les tableaux

| Fichier | Usage |
|---|---|
| [Passages et couverture](tables/acquisitions.csv) | Date et heures UTC des bursts, orbite relative et absolue, sens du passage, satellite, versions, couverture des trois zones et identifiants des produits retenus. |
| [Saisons et cadence](tables/seasons.csv) | Dates par saison, première et dernière dates, mois représentés, intervalle maximal et volume de téléchargement annoncé. |
| [Sélection T154 été](tables/priority_summers.csv) | Les 46 dates recommandées, avec identifiants des deux bursts par date. |
| [Tous les granules](tables/granules.csv) | Une ligne par entrée CMR, avec date de génération, polarisations, tailles annoncées et liens ASF référencés au catalogue. |
| [Résumé annuel](tables/years.csv) et [détails JSON](tables/summary.json) | Totaux, combinaisons comparables et provenance. |

Les 1 612 granules sont répartis dans **780 lignes de passage par chaîne logicielle**, représentant **775 passages physiques**. Cet écart correspond à cinq passages 2024 listés sous deux chaînes logicielles. Dans une même chaîne, les générations multiples d’un burst sont dédoublonnées. Le choix privilégie un produit généré au plus tard le 12 mars 2026, puis la présence des trois liens d'assets attendus, puis la production la plus récente. La borne de génération reprend celle du pilote. Elle s’applique à la sélection, tandis que les lignes postérieures restent consultables dans l’inventaire.

La couverture est calculée en UTM 29N à partir de l’union des polygones des bursts sélectionnés. Le premier filtre demande **au moins 99 %** de chacune des trois zones, les fichiers VV, VH et masque référencés par ASF, et les versions identifiées. La résolution de la couverture par pixel, la validité des masques et la coïncidence du support se vérifieront sur les images. Le catalogue indique des liens vers le serveur Data Pool ASF et vers son service Earthdata Cloud. Le premier calcul limitait à tort la reconnaissance des liens au second domaine, ce qui excluait notamment des séries de 2022 et 2023. Le calcul final reconnaît les deux domaines référencés par ASF. [Guide de distribution OPERA RTC-S1](https://hyp3-docs.asf.alaska.edu/guides/opera_rtc_product_guide/).

## Choix de la série pour l’étude historique

J’ai présélectionné une saison lorsqu’une même combinaison **satellite, orbite, bursts, version produit et versions de traitement** fournit quatre dates admissibles ou plus, réparties sur les trois mois, avec au moins 45 jours entre première et dernière dates et aucun intervalle interne supérieur à 24 jours. Ces critères servent à planifier le travail. Décembre est rattaché à l’hiver de l’année suivante. Les saisons partielles aux bornes de l’inventaire restent dans la table.

Deux combinaisons passent ce filtre pour **les six étés 2020–2025**. Elles utilisent toutes deux Sentinel‑1A et les versions produit `1.0`, SAS `1.0.2`, ISCE3 `0.15.0` et S1Reader `0.2.4`.

| Série | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | Total | Plus grand intervalle pendant l’été |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **T154 descendante** | 7 | 8 | 7 | 8 | 8 | 8 | **46** | **12 jours** |
| T045 ascendante | 8 | 7 | 7 | 7 | 8 | 7 | 44 | 24 jours |

T154 couvre géométriquement 100 % des trois zones pour chacune des 46 dates et offre la cadence la plus régulière. Les deux bursts sont `T154-329517-IW3` et `T154-329518-IW3`. Le catalogue annonce environ **1,19 Go** pour les fichiers complets VV, VH et masque de cette sélection. T045 est un second angle de visée pour un contrôle de sensibilité. T052 couvre l'emprise d’étude dans le catalogue, avec au plus 98,93 % du témoin initial et 98,87 % du témoin filtré. Elle ne satisfait donc pas le filtre de 99 % sur les trois zones.

Le suffixe produit `v1.0` est commun à tout l’inventaire, mais SAS `1.0.1`, `1.0.2` et `1.0.4` coexistent sur plusieurs années. La sélection étale l’observation sur six étés en conservant le même triplet de versions logicielles. Les 14 dates du pilote 2025 sont retrouvées dans l’inventaire. Elles correspondent à Sentinel‑1C sur T045, une autre combinaison que la série historique retenue.

Pour la phase suivante, commencer par vérifier le masque et le support commun sur un petit échantillon T154 de 2020–2023. Le protocole pourra réserver **l’été 2024** pour l’évaluation et utiliser 2025 pour rapprocher les conclusions des résultats exploratoires du pilote. Le choix des témoins comparables reste à faire. Aucun raster radar n’a été téléchargé ni traité pendant cet inventaire.

## Passation et vérifications

- Branche `feature/technical-closure`, base et HEAD relevés à `c33ae08a6e8a1de5f1273235602f8cefc877763b`. Le dossier courant et son lien dans le README sont livrés localement, sans commit. Les changements préexistants restent dans le dossier de travail.
- [Script de collecte](fetch_metadata.py), [construction des tables](build_inventory.py), [vérificateur](verify_inventory.py) et [commandes](commands.log). La reproduction hors ligne donne **6/6 fichiers identiques**. Le vérificateur rapproche les **1 612 identifiants**, les 780 lignes et les **46 dates** des sorties. Il vérifie aussi **43/43 empreintes** du pilote publié.
- [Vérifications exécutées](checks.json) et journaux sous `logs/`. L’heure de la capture est celle de l’horloge du poste. Cet inventaire utilise les métadonnées de produits et ne constitue pas un nouveau calcul scientifique de changements de surface. Run antérieur concerné par la vérification d’intégrité `20261118T214803755657Z`.

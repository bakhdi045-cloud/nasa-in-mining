# Benguerir en images optiques, cinq étés de 2021 à 2025

Le propriétaire demandait si cinq années d’images publiques permettaient de suivre la mine par traitement d’image et a autorisé la réalisation. Les vingt acquisitions Sentinel‑2A L2A sélectionnées couvrent les cinq étés à Benguerir. Les images, leurs dates et les cartes sont consultables localement dans [le comparateur](../../../cases/benguerir-opera-history/output/optique/index.html), également accessible par **Vue d’ensemble → Comparateur optique de Benguerir**. Le projet conserve le site marocain et son emprise de recherche. [Cadrage sur les données publiques](../../research/2026-11-18-public-data/PLAN_ETUDE.md) · [Travaux précédents et inventaire](../20261124T200546Z-printemps-2023/REPORT.md).

## Mesure obtenue

| Seuil de distance en réflectance | Emprise, ha signalés | Emprise, % comparable | Témoin, % comparable |
| --- | ---: | ---: | ---: |
| 0,03 | 1 490,04 | 37,68 | 17,32 |
| 0,05 | 848,24 | 21,45 | 4,77 |
| 0,07 | 493,04 | 12,47 | 1,41 |

Entre les étés 2021 et 2025, la surface comparable atteint 3 954,44 ha dans l’emprise et 13 832,76 ha dans la zone témoin. Au seuil principal de 0,05, l’écart descriptif atteint **16,68 points de pourcentage**. La surface mesurée varie avec le seuil, tandis que la proportion demeure supérieure dans l’emprise aux trois seuils explorés. Sur les 848,24 ha signalés, les acquisitions distinctes du 30 juillet 2021 et du 31 juillet 2025 permettent de vérifier 734,48 ha. Le changement franchit aussi le seuil, dans une direction spectrale concordante, sur 497,32 ha. Les secteurs restants englobent à la fois des mesures discordantes et des observations manquantes. [Surfaces et dénominateurs des cinq comparaisons](../../../cases/benguerir-opera-history/output/optique/surfaces.csv).

## Images et méthode

- Quinze acquisitions forment cinq composites saisonniers, trois par été. Cinq acquisitions supplémentaires de la même tuile et du même capteur servent de comparaison distincte. L’aire nuageuse de la tuile sert à sélectionner la scène dans chaque fenêtre calendaire. Le masque local SCL et les valeurs valides des bandes déterminent ensuite les observations utilisables. [Scènes, dates et adresses publiques](../../../cases/benguerir-optique/scenes.json).
- Les couleurs naturelles utilisent la grille à 10 m et le même étirement pour chaque été. Le calcul de changement utilise la réflectance de surface sur une grille à 20 m. Il faut au moins deux dates claires par été, et deux étés observables pour chaque cellule comparée. Le score mesure la distance quadratique moyenne (racine) sur le rouge, le proche infrarouge et deux bandes infrarouges à ondes courtes. La géométrie vient du pilote antérieur. Toutes les intensités étudiées ici proviennent de l’optique. [Protocole rétrospectif 1.0.0 et règle de sélection](../../../cases/benguerir-optique/protocole.json).
- Le séparateur montre chaque été avec ses propres pixels manquants en gris. Le lecteur peut afficher la surface comparable, la carte des seuils franchis, les dates, les contours et agrandir les cartes jusqu’à 400 %. Il peut télécharger le raster de distances de chaque période pour l’ouvrir dans un SIG.

## Reproduire et vérifier

Depuis la racine du dépôt, avec les dépendances scientifiques du projet installées et PowerShell, exécuter successivement

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/fetch_optical_atlas.py
.\.venv\Scripts\python.exe -X utf8 scripts/run_optical_atlas.py
.\.venv\Scripts\python.exe -X utf8 docs/agent-history/20261124T224504Z-atlas-optique/verify.py
```

L’acquisition lit les bandes publiques pour la fenêtre du site. Les vingt découpes natives, d’un volume total de 412 286 578 octets, sont conservées dans le cache local ignoré par Git. L’option `--offline` vérifie ce cache. Le calcul reconstitue les produits dans un répertoire transitoire et compare les fichiers si une publication existe. Le vérificateur recompte toutes les surfaces dans les GeoTIFF pour les 30 combinaisons de période, de zone et de seuil, et refait le calcul spectral depuis les échantillons natifs sur 512 cellules de cinq paires. Les contrôles de répétition par date dans ce script sont bornés à la cohérence des effectifs. Le tableau de vérification et les journaux distinguent les contrôles effectivement exécutés. [Contrôles](checks.json) · [Commandes](commands.log).

## Traçabilité locale

Dépôt `nasa-in-mining`, branche `feature/robustesse-benguerir`, départ `84bd925f7f03462df6307dca7a2348ece6c5096b`. Sources, protocole et sélection détaillée dans `d4d43a9`. Intégration et code du calcul final dans `b24f95b6f923f1074ca7aa78ecb38c06e527d783`. Résultats versionnés dans `ea911176bef6bdb8af1a027170155aff4301a370`.

Le premier calcul `S2-0d7943f41386e226` a été conservé dans le cache. Le calcul publié localement `S2-d826e010f1664ee4` conserve 30 des 31 produits à l’identique. Seul le HTML a changé pour empêcher qu’une zone transparente de l’image de gauche laisse apparaître l’image de droite et pour légender les pixels sans observation. Le paquet publié contient le manifeste en plus des 31 produits. Le manifeste donne les empreintes SHA-256 du protocole, du code, des sources, des découpes et des produits. [Manifeste](../../../cases/benguerir-opera-history/output/optique/manifest.json).

Le test navigateur initial attendait la liste des vues par son libellé implicite exact et a expiré. Le parcours corrigé sélectionne la liste par son rôle et son nom accessible. Les quatre parcours ciblés sont passés avec libération autonome du port. Les tests du printemps s’appuient sur les fichiers antérieurs présents dans l’arbre de travail. Les modifications préexistantes du printemps, leur passation et `.vscode/` sont conservées séparément et restent hors des commits optiques. Publication locale uniquement.

## Interprétation et suite

Le résultat décrit une évolution de la réflectance sur un périmètre cartographié. Les témoins filtrés excluent les emprises minières publiques du découpage historique. Des différences de pente, de couverture du sol, de végétation, d’humidité et d’éclairage peuvent influer sur l’écart. Il reste impossible d’attribuer une surface excavée ou une production à partir de ces seules mesures. Le contrôle de juillet utilise le même capteur. L’emprise officielle et les observations de terrain demeurent inconnues. Une suite sur archives publiques pourrait d’abord apparier les témoins par couverture du sol et pente, puis tester la stabilité sur des images d’un autre capteur en tenant compte de sa résolution.

# Sources publiques pour l'étude étudiante de Benguerir

Recherche du 18 novembre 2026. « Disponible au catalogue », « fichier téléchargé » et « résultat scientifique calculé » sont des états différents. Aucune source interne OCP n'est nécessaire au nouveau périmètre. Les comptes gratuits éventuellement requis sont distingués d'un accès anonyme ; aucun compte n'a été créé pendant cette recherche.

## Sources prioritaires

| Source et accès officiel | Utilité proposée | Vérification et limites |
|---|---|---|
| [OPERA RTC-S1 — NASA/JPL, distribué par ASF](https://hyp3-docs.asf.alaska.edu/guides/opera_rtc_product_guide/) ; catalogue CMR `OPERA_L2_RTC-S1_V1` | Série historique de rétrodiffusion corrigée du relief. Acquisition Sentinel-1 européenne, traitement NASA/JPL ; grille 30 m. Première extension à développer. | Catalogues interrogés sur Benguerir, résultats ci-dessous. Aucun pixel RTC téléchargé ici. Téléchargement via les accès ASF/Earthdata disponibles ; la métadonnée seule est anonyme. Ne pas confondre satellite NASA et produit distribué par NASA. |
| [NISAR — guide de disponibilité ASF](https://nisar-docs.asf.alaska.edu/availability-overview/) | Conserver l'analyse L-band réelle de 2026 ; recouper séparément avec Sentinel-1. | Le guide annonce des collections validées depuis les acquisitions du 21 octobre 2026, publiées le 6 novembre. Quatre granules GCOV à quatre dates trouvés sur l'emprise, 25 octobre–8 novembre. Cela ne garantit pas une série homogène suffisante. La validation du produit ne valide pas l'interprétation minière. |
| [Sentinel-2 — Copernicus](https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2) ; catalogue Earth Search déjà utilisé | Images optiques, végétation, eau apparente et sols nus ; composites saisonniers et références visuelles datées | Échantillon public de trois produits L2A trouvé pour l'été 2018. Bandes à 10/20/60 m selon le canal. Une scène au catalogue peut être nuageuse ; la qualité se mesure localement. |
| [Landsat Collection 2 — USGS](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-reflectance) ; Planetary Computer | Contexte historique plus ancien et vérification d'une trajectoire pluriannuelle à 30 m | Trois produits L2 échantillonnés pour l'été 2015. Le dépôt utilise déjà l'accès anonyme temporaire Planetary Computer pour la QA ; les bandes optiques restent à lire selon le besoin. Ne pas compter HLS L30 comme une acquisition indépendante du Landsat source. |
| [IMERG — NASA GPM](https://gpm.nasa.gov/data/imerg) | Tester si les variations radar régionales coïncident avec des épisodes pluvieux ; cumuls avant acquisition | Documentation officielle consultée ; série locale non extraite. Les estimations de pluie sont un contexte spatialement grossier, pas une mesure d'arrosage de la mine. Gérer version, qualité et latence du produit. |
| [Polygones miniers Maus et al. 2022 — PANGAEA](https://doi.pangaea.de/10.1594/PANGAEA.942325) | Comparateur public d'emprise et exclusion de secteurs potentiellement miniers des témoins | GeoPackage téléchargé et intersection calculée : trois polygones dans l'emprise. Cartographie principalement fondée sur des images de 2019 ; licence CC BY-SA 4.0. Ni concession, ni confirmation OCP, ni vérité terrain sur un changement de 2026. |

Le guide ASF présente OPERA RTC-S1 à une échelle quasi mondiale et des possibilités historiques depuis 2016. La page JPL présente aussi les produits et leurs portées : [OPERA Products](https://www.jpl.nasa.gov/go/opera/products/). Les annonces générales n'établissent pas la disponibilité locale complète : les requêtes ci-dessous font foi pour les années effectivement sondées.

## Disponibilité localement vérifiée : métadonnées seulement

Emprise WGS84 : `[-7.9135, 32.1641, -7.7417, 32.3480]`, mine cartographiée et témoins. Requêtes, pagination, réponses compressées et empreintes : [catalogue_checks.json](catalogue_checks.json). Ces effectifs ne sont ni des pixels valides ni des groupes statistiquement indépendants ; orbites, bursts et versions doivent être séparés avant calcul.

| Collection / période | Granules uniques retournés | Dates UTC distinctes | Contrôle |
|---|---:|---:|---|
| OPERA RTC-S1, 2020 | 367 | 182 | effectif retourné égal à `CMR-Hits` |
| OPERA RTC-S1, 2022 | 170 | 85 | idem |
| OPERA RTC-S1, 2024 | 225 | 91 | idem |
| OPERA RTC-S1, 2025 | 306 | 148 | idem |
| OPERA RTC-S1, 1 janvier–17 novembre 2026 | 309 | 144 | idem |
| OPERA RTC-S1, 2018 | inconnu | inconnu | délai dépassé deux fois ; aucun constat d'absence |
| NISAR GCOV `NISAR_L2_GCOV_V1`, depuis le 21 octobre 2026 | 4 | 4 | quatre dates du 25 octobre au 8 novembre |

Les années 2021 et 2023 n'ont pas été interrogées ici. Un inventaire continu 2020–2025 reste à faire avant de définir le jeu d'analyse final. Trois exemples par collection ont aussi confirmé la présence de Sentinel-1 RTC sur Planetary Computer (2020), Sentinel-2 L2A sur Earth Search (2018) et Landsat L2 sur Planetary Computer (2015) : **échantillons, pas inventaires exhaustifs**.

L'ancien inventaire du dépôt recensait déjà 44 dates OPERA du 1 juin au 16 novembre 2026. Il était explicitement `metadata_only`. La nouvelle piste consiste à exploiter ces données, pas à les présenter comme déjà traitées.

## Information nouvelle sur l'emprise et les témoins

Source effectivement téléchargée : `global_mining_polygons_v2.gpkg`, 24 657 920 octets ; SHA-256 `6936e2743a21ba952b4de3e4b6f77099a0aa4479f7e2639d9d1b0787876a3ea1`. Le fichier est dans `.cache/public-research/`, ignoré par Git ; les résultats et le script sont conservés dans ce dossier.

L'intersection projetée en UTM 29N donne :

- Trois polygones publiés intersectant l'emprise de recherche ; leur union à l'intérieur de cette emprise couvre environ **66,64 km²**.
- Environ **99,31 %** du contour OSM d'étude se trouve dans cette union. C'est un taux de recouvrement, **pas une précision de 99 % du périmètre** ; les deux objets ne délimitent pas nécessairement les mêmes usages ni les mêmes dates.
- Environ **6,46 km²**, soit **4,41 %** du témoin géométrique actuel, intersectent ces polygones. Ce résultat justifie une sensibilité des témoins ; il ne mesure pas encore l'effet sur le taux radar, ni séparément sur les moitiés calibration/évaluation.

Preuve : [mining_polygons_check.json](mining_polygons_check.json). Aucune limite du cas publié n'a été remplacée. L'ancien résultat est conservé.

## Sources complémentaires, hors premier pilote

- [CHIRPS v3 — Climate Hazards Center, UCSB](https://www.chc.ucsb.edu/data/chirps3) : pluie depuis 1981, grille 0,05°. La série quotidienne `sat` utilise IMERG pour répartir les totaux ; elle ne constitue donc pas une validation entièrement indépendante d'IMERG. Les créneaux quotidiens ne correspondent pas à un même intervalle de mesure partout. Utiliser plutôt pour contexte saisonnier/sensibilité ; série locale non extraite ici.
- [ALOS/PALSAR et PALSAR-2 — JAXA](https://www.eorc.jaxa.jp/ALOS/en/dataset/fnf_e.htm) : mosaïques annuelles L-band à 25 m, périodes 2007–2010 et 2015–2025 annoncées. Source publique supplémentaire si un historique L-band est utile. Ni archive NASA instrumentale, ni observations instantanées ; vérifier les dates par pixel et l'accès réel avant usage. Aucune tuile de Benguerir n'a été téléchargée ici.
- [SRTM — USGS/NASA](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-digital-elevation-shuttle-radar-topography-mission-srtm-1/) : relief à environ 30 m, acquisition de 2000 ; utile pour le contexte topographique, pas pour mesurer un volume extrait aujourd'hui par soustraction naïve de modèles d'altitude.
- [ESA WorldCover](https://esa-worldcover.org/en/data-access) : occupation du sol à 10 m, millésimes 2020/2021 ; utile pour choisir des témoins comparables. Un sol nu n'est pas nécessairement minier ; ces classes ne servent pas de vérité terrain sur l'activité.

## Travail scientifique déjà publié sur Benguerir

[Loukili et al., 2025, *Monitoring land changes at an open mine site using remote sensing and multi-spectral indices*](https://doi.org/10.1016/j.heliyon.2025.e41845) étudie l'occupation du sol et des indices optiques sur 1984–2021. Le résumé public a été consulté ; l'accès direct au texte intégral a rencontré un contrôle d'accès, non contourné. Il fournit un point de comparaison bibliographique, pas des observations de terrain de notre période. La contribution proposée porte sur les séries radar, les effets de pluie, la persistance des variations et la reproductibilité ; aucune revendication de première étude sur Benguerir.

La page Resources du défi Space Apps mentionnée par le propriétaire a de nouveau renvoyé une erreur d'accès dans l'outil web. Son contenu n'est pas présenté comme vérifié ; les sources primaires ci-dessus sont utilisées directement.

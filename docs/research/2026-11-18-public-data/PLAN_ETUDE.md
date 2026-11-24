# Nouveau cadrage : étude étudiante autonome sur données publiques

Décision du 18 novembre 2026, à la suite de la précision du propriétaire : étudiant en fin de cycle ingénieur, sans accès opérateur OCP, objectif d'étude scientifique et de portfolio. Cette décision remplace les missions faisant de l'obtention de documents OCP une condition de livraison. Elle ne modifie pas les résultats ni les critères d'évaluation des runs historiques.

**Sujet proposé : « Changements persistants de surface à Benguerir : analyse reproductible des séries radar NISAR et Sentinel-1, confrontées à l'optique et aux précipitations publiques ».**

Question principale : les variations radar observées dans l'emprise minière cartographiée sont-elles plus persistantes et plus localisées que celles de témoins comparables, et comment leur interprétation évolue-t-elle lorsqu'on tient compte de la pluie et des observations optiques ?

## Ce qu'on peut terminer sans accès OCP

- Une application web de recherche qui montre les séries, dates, masques et incertitudes.
- Une étude rétrospective comparant les variations au sein de chaque capteur et leur concordance spatiale/temporelle entre capteurs.
- Une cartographie des secteurs persistants, des secteurs transitoires et des zones indéterminées, avec le support effectivement observé.
- Une analyse de sensibilité aux témoins, aux seuils, aux saisons, aux masques et au choix des produits.
- Un rapport et un dépôt reproductibles, avec résultats négatifs possibles et une distinction explicite entre observation et interprétation.

L'étude ne revendiquera pas un contour officiel, une validation OCP, une quantité produite, une teneur, un danger ou une opération datée. Ce sont des revendications différentes, exclues du nouveau périmètre. La science sur archives publiques reste possible sans elles.

## Trois lots de travail, dans cet ordre

### A. Étendre le cas 2026 avec les sources publiques déjà disponibles

1. Garder le run `20261118T035545Z` comme référence historique non modifiée.
2. Importer le comparateur Maus 2019 avec sa licence et sa provenance. Conserver OSM, aire d'étude choisie et emprises publiées comme objets distincts. Tester l'exclusion de l'union des emprises minières publiques des témoins, avec marges fixées ; mesurer l'effet séparément en calibration et en évaluation. Ne pas choisir le contour ou les témoins maximisant le signal radar.
3. Exploiter d'abord OPERA RTC-S1 sur la période couverte par NISAR. Inventorier les orbites/bursts/versions, vérifier la couverture par pixels et lire de petits recadrages. Un premier pilote homogène de l'ordre de 12 à 20 dates doit établir coût, validité des données et traitement avant téléchargement de l'archive entière.
4. Traiter VV/VH Sentinel-1 séparément de HH/HV NISAR. Comparer des anomalies ou des rangs par capteur, jamais soustraire directement des dB C-band à des dB L-band. Les accords sont une corroboration ; une divergence peut venir des sensibilités différentes.
5. Ajouter des cumuls de pluie IMERG avant chaque acquisition, avec version, qualité, unité et temps UTC. Comparer descriptivement réponses du site et des témoins. La pluie n'explique pas l'arrosage industriel inconnu ; sa maille ne permet pas de localiser l'humidité à 20 ou 30 m.

### B. Construire une étude historique 2020–2025, après le pilote

La présence d'OPERA est démontrée pour 2020, 2022, 2024 et 2025. Compléter 2021/2023 et la qualité des images avant de fixer définitivement la fenêtre. Sentinel-2 fournit l'optique principale ; Landsat sert au contexte plus ancien si utile. JAXA reste facultatif, pour éviter d'empiler les capteurs sans question précise.

- Fixer avant calcul une ou deux questions, les unités spatiales, les métriques de persistance, les saisons et les règles de non-observabilité.
- Préparer une séparation temporelle de développement et d'évaluation, par exemple 2020–2023 / 2024–2025 **si l'inventaire et la qualité le permettent**. Prévoir aussi des blocs spatiaux pour tenir compte de l'autocorrélation. Ne pas partager les mêmes acquisitions entre calibration et évaluation ; vérifier les supports des composites.
- Construire des composites optiques à saisons comparables, avec dates réelles, nombre d'observations valides et masque. Examiner NDVI, indices d'eau et sols nus sans assimiler automatiquement sol nu à mine.
- Comparer une référence simple radar seul à radar avec témoins et contexte pluviométrique. Une amélioration est une hypothèse à tester, pas un résultat attendu qu'il faut produire.
- Rapporter l'aire observée, les anomalies persistantes, les transitions optiques et leur incertitude. Utiliser des intervalles par blocs adaptés, pas des milliers de pixels corrélés traités comme échantillons indépendants.

Cette question historique n'est pas une relaxation silencieuse de la règle ±3 jours : les tests contemporains du protocole 1.2.0 gardent leur verdict insuffisant. Un composite saisonnier étaye une évolution saisonnière ou pluriannuelle, pas une opération entre deux acquisitions radar. Le nouveau protocole doit définir sa propre cible et être versionné avant le nouveau calcul. Il demeure une étude rétrospective, pas une préinscription indépendante.

### C. Évaluer et présenter honnêtement

Trois niveaux de preuve à distinguer dans le rapport et l'interface :

1. **Reproductibilité et robustesse interne** : mêmes entrées, mêmes sorties, contrôles négatifs, sensibilité et incertitudes. Réalisable sans tiers.
2. **Évaluation sur références publiques** : concordance entre capteurs distincts, images optiques datées, zones de comparaison publiées. Documenter les dépendances : OPERA et Sentinel-1 RTC distribué ailleurs viennent parfois des mêmes acquisitions ; HLS et son produit optique source ne constituent pas deux preuves indépendantes.
3. **Validation de l'interprétation minière** : exige une référence appropriée. Une relecture d'imagerie publique par un enseignant ou un autre étudiant peut renforcer l'étude sans accès OCP. Si l'auteur annote lui-même, déclarer ce rôle et le risque de biais ; ne pas inventer une indépendance ni une vérité terrain.

Ne pas annoncer précision, rappel ou F1 pour « activité minière réelle » sans labels adéquats. Des labels automatiques issus d'un autre capteur peuvent servir à une mesure d'accord avec une référence indirecte, explicitement nommée. Un résultat sans effet clair, correctement expliqué, est acceptable pour le projet.

## Développement concret dans l'application

Réutiliser l'API, les couches cartographiques, la qualité, les manifests et les exports existants. Ajouter progressivement :

- un panneau « sources publiques » distinguant organisme du capteur, producteur, distributeur et licence ;
- une série OPERA avec choix de l'orbite et de la polarisation ;
- des cartes de persistance avec dates et nombre d'observations ;
- le contexte de pluie et les courbes des témoins ;
- la comparaison des emprises OSM / publication scientifique, sans statut opérateur inventé ;
- les résultats du protocole historique dans un cas séparé du run existant.

Ces éléments sont proposés, pas encore développés dans cette mission de recherche. La première exécution doit livrer le pilote A ; les fonctions historiques sont conditionnées par sa qualité et son coût.

## Valeur pour le portfolio

Le projet doit démontrer télédétection SAR appliquée aux mines, jugement géoscientifique, traitements Python/SIG, statistiques temporelles, contrôle des biais, reproductibilité et restitution web. L'accent sur l'empreinte de surface, la végétation et le contexte hydrique est cohérent avec les enjeux environnementaux des ressources minérales, sans prétendre quantifier des métaux critiques ou un bénéfice carbone.

Formulation possible **après réalisation des extensions** : « Développement d'une application de télédétection pour l'analyse des changements de surface du bassin minier de Benguerir, à partir de données publiques NISAR/Sentinel-1, optiques et pluviométriques ; pipeline reproductible, analyse des incertitudes et tableau de bord cartographique. » Adapter le CV aux fonctionnalités effectivement terminées.

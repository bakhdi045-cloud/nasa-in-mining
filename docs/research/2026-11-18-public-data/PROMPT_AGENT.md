# Exécution : premier pilote étudiant sur sources publiques

Le propriétaire est étudiant en fin de cycle ingénieur, sans accès opérateur OCP. Il veut une étude scientifique et une application valorisables dans son portfolio. **Aucune information interne OCP, aucun contact opérateur ni confirmation du contour ne doit être une condition pour avancer.** Le site reste Benguerir uniquement. Une emprise de recherche n'est pas une concession officielle.

Lis `AGENTS.md`, `docs/AGENT_HANDOFF.md`, le README, puis `docs/research/2026-11-18-public-data/REPORT.md`, `SOURCES.md` et `PLAN_ETUDE.md`. Cette mission remplace le prompt de collecte OCP dans `docs/audit/2026-11-18-closure/PROMPT_AGENT.md`. Conserve l'historique.

Base vérifiée : branche `feature/technical-closure`, HEAD `c33ae08a6e8a1de5f1273235602f8cefc877763b`. Les fichiers de réception et de recherche peuvent être non commités : préserve-les. `.vscode/` appartient au propriétaire. `NASA_SAR` reste intact. Le run `20261118T035545Z`, les protocoles 1.x et le paquet `PK-61e8c6ff068319c9` ne doivent pas être écrasés.

## Résultat attendu de cette mission

Un **premier cas expérimental séparé**, calculé sur de vrais recadrages OPERA RTC-S1 à Benguerir, avec comparaison aux résultats NISAR existants et analyse des témoins ; une intégration minimale dans l'interface ; un rapport de ce qui est réellement observé et de ce qui reste indéterminé. La question est la persistance des variations de surface, pas la production minière.

## 1. Protocole et inventaire avant le calcul

- Crée une branche/cas isolé selon les possibilités Git. Écris un protocole de pilote, son empreinte et les règles de sélection avant de calculer les nouvelles variations. Déclare qu'il s'agit d'une extension rétrospective après des résultats antérieurs, sans préinscription indépendante.
- Exploite les réponses CMR conservées dans le dossier de recherche. La collection `OPERA_L2_RTC-S1_V1` comporte 144 dates dans l'emprise en 2026 jusqu'au 17 novembre ; l'ancien inventaire comptait 44 dates de juin à novembre. Ces nombres incluent différentes orbites et ne sont pas des observations valides garanties.
- Restreins d'abord à la période commune avec NISAR et à une série cohérente d'orbite/bursts/polarisation/version. Dédoublonne les versions et vérifie que les unions de bursts couvrent réellement l'étude et les témoins. La sélection se fait sur géométrie, dates et qualité, jamais sur l'intensité de changement souhaitée.
- Vise un pilote de 12 à 20 dates si disponibles et homogènes ; consigne l'effectif réel et la règle de choix. Télécharge seulement les fenêtres utiles et les métadonnées/masques, avec manifeste et cache. Utilise les accès gratuits déjà disponibles ; aucun achat, nouveau compte ou secret dans les traces. Un refus d'accès reste un état d'accès, pas un rejet scientifique.

## 2. Emprises et témoins publics

- Source disponible : `.cache/public-research/global_mining_polygons_v2.gpkg`, DOI `10.1594/PANGAEA.942325`, SHA-256 dans `mining_polygons_check.json`. Si le cache manque, le script fourni permet de le récupérer. Respecte CC BY-SA 4.0 et conserve dates/source/licence pour tout extrait.
- Vérification préalable : trois polygones intersectent l'emprise ; environ 6,46 km² du témoin géométrique actuel les recouvrent. Ce constat ne quantifie pas encore un biais radar.
- Construis un jeu de témoins excluant les emprises minières publiques et une marge justifiée ; contrôle leur comparabilité en occupation du sol et relief lorsque ces données sont disponibles. Conserve les anciens témoins en comparaison de sensibilité.
- Mesure les intersections des moitiés calibration/évaluation et compare les résultats avec/sans exclusion. Conserve le contour OSM, l'emprise publiée de 2019 et l'aire d'étude comme couches distinctes. Aucun statut `operator_confirmed` ni contour prétendument validé par une personne.

## 3. Calcul SAR et corroboration

- Lis la documentation officielle OPERA sur échelle linéaire, polarisation, version, qualité et géométrie. Ne prends pas la taille de pixel pour une résolution effective. Respecte les pixels communs valides et ne transforme pas l'absence de donnée en zéro.
- Calcule des variations et indicateurs robustes de persistance sur la série homogène. Fixe minimum d'observations et règles d'agrégation avant calcul. Fournis les variations descriptives même lorsqu'une référence manque ; aucun signalement sans référence suffisante selon le nouveau protocole.
- Compare OPERA VV/VH et NISAR HH/HV par anomalies ou rangs définis dans chaque capteur. **Jamais de soustraction directe de dB Sentinel-1 et NISAR.** Documente le support spatial commun et les différences de dates/fréquences ; ne présente pas l'un des radars comme une vérité terrain de l'autre.
- Utilise les images Sentinel-2 déjà présentes pour illustrer et mesurer la concordance optique lorsque les dates/masques le permettent. Les règles strictes ±3 jours de l'ancien cas restent inchangées. Une comparaison saisonnière appartient à une autre cible et ne prouve pas un événement court.
- Ajoute le contexte de pluie IMERG si un sous-ensemble local gratuit est accessible avec les accès existants ; consigne maille, latence, version, unité, temps UTC et cumuls. Si la lecture est techniquement inaccessible, documente la tentative et poursuis les analyses indépendantes ; CHIRPS peut servir de complément public documenté. Aucune conclusion sur l'arrosage de la mine.

## 4. Interface et rapport du pilote

Réutilise les composants existants. Ajoute le nouveau cas expérimental sans remplacer la démonstration historique : source et organisme du capteur visibles, carte de variation/persistance, choix des dates/orbite/polarisation, qualité, témoins et tableau d'accord entre capteurs. Affiche « étude sur archives publiques, sans validation terrain ». Le contexte pluviométrique ne doit pas masquer ses incertitudes ou faire croire à une précision spatiale qu'il n'a pas.

Le rapport doit comparer ancien/nouveau témoin, décrire les données réellement traitées, les résultats et les explications alternatives. Aucun indicateur de précision d'activité minière sans référence adéquate ; un accord entre capteurs est nommé comme tel. Une absence de changement clair est un résultat acceptable.

## 5. Vérifier, livrer, puis préparer l'historique

- Tests ciblés sur les nouvelles erreurs possibles : linéaire/dB, remplissage, support commun, versions/orbites, mosaïque de bursts, exclusion des témoins et dépendance des acquisitions. Ne réécris pas les tests des corrections déjà reçues sans nouveau défaut.
- Reproduction du pilote avec les mêmes données, contrôle d'intégrité et parcours web réel du nouveau cas. Ne qualifie pas une intervention manuelle de fermeture autonome.
- Conserve identifiants de runs, SHA du code, protocole, empreintes des entrées, résultats avant/après, commandes et limites dans `docs/agent-history/<UTC>-public-data-pilot/REPORT.md`, `checks.json` et `logs/`. Lie la passation depuis le README. Aucun push, PR, message externe ni annotation fictive.
- Termine par une décision fondée sur le pilote : étendre ou non à 2020–2025. Les catalogues confirment des données en 2020/2022/2024/2025 ; 2021/2023 restent à inventorier, 2018 a expiré deux fois et n'est pas un blocage. Ne télécharge pas tout l'historique avant d'avoir vérifié coût et qualité du pilote.

La mission est achevée lorsque le pilote est reproductible et correctement présenté, ou lorsque une limite de données précisément démontrée empêche son calcul et que les travaux indépendants sont livrés. Ne demande pas au propriétaire une information d'exploitation qu'il a explicitement déclaré ne pas posséder.

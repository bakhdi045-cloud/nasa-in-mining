# Recherche et recadrage : étude étudiante de Benguerir sur données publiques

18 novembre 2026. Ce dossier daté est la trace de la recherche, de ses vérifications et des décisions, liée depuis le README conformément à `docs/AGENT_HANDOFF.md`. Il complète la [réception technique](../../audit/2026-11-18-closure/REVIEW.md), sans remplacer ses preuves.

## Demande et décision

Le propriétaire précise être étudiant en dernière année de cycle ingénieur, option mines et ressources minérales pour la transition énergétique, et non opérateur OCP. Il n'a pas accès aux informations d'exploitation. Il demande des sources NASA historiques ou d'autres bases ouvertes pour développer une étude scientifique et son portfolio.

Les missions faisant de documents OCP une condition de poursuite sont remplacées par une étude rétrospective des **changements de surface et de leur persistance**, avec témoins, optique et pluie publics. Le site reste Benguerir. La détection d'une variation ne devient ni une opération minière connue ni une validation terrain. Les critères du lot strict historique restent inchangés.

Livrables : [sources vérifiées](SOURCES.md), [plan scientifique](PLAN_ETUDE.md), [prompt prêt pour le prochain agent](PROMPT_AGENT.md), [contrôles](checks.json), [journal des commandes](commands.log).

## État Git et périmètre des fichiers

- Dépôt : `nasa-in-mining`, branche `feature/technical-closure`, HEAD de départ et de revue `c33ae08a6e8a1de5f1273235602f8cefc877763b`.
- Aucun nouveau commit : les permissions de cette session donnent accès en lecture à `.git`. Le travail de recherche et de cadrage est livré en fichiers locaux non commités. Aucun push, PR, message, achat ou compte créé.
- À préserver : `.vscode/` est étranger à la mission ; `docs/audit/2026-11-18-closure/` et ses ajouts README proviennent de la réception précédente. Ils restent présents. Le dépôt voisin `NASA_SAR` n'est pas modifié.
- Modifications de cette mission : ce dossier `docs/research/2026-11-18-public-data/` ; orientation prioritaire dans `AGENTS.md` et `README.md` ; nouveau cadrage en tête de `docs/HUMAN_INPUTS_NEEDED.md`. Son contenu antérieur est conservé en annexe et dans [la copie avant recadrage](HUMAN_INPUTS_NEEDED_before.md).
- Pas de modification du pipeline, de l'API, de l'interface, des cas publiés, de leurs protocoles ou du paquet annotateur. Les nouvelles fonctionnalités décrites dans le plan sont **à développer**.

## Ce qui a réellement été exécuté

### Catalogues publics

Requêtes anonymes CMR NASA et STAC sur l'emprise de Benguerir. Le [script](probe_catalogues.py) conserve les réponses compressées, leurs empreintes, le nombre de résultats et la complétude. Il ne lit aucun jeton et ne télécharge pas les pixels radar/optique.

- OPERA RTC-S1 : présence vérifiée en 2020 (367 granules, 182 dates), 2022 (170, 85), 2024 (225, 91), 2025 (306, 148), 2026 jusqu'au 17 novembre (309, 144). Les effectifs retournés correspondent à `CMR-Hits` pour ces requêtes. Ils mélangent plusieurs géométries : ce ne sont pas des observations indépendantes ni une garantie de couverture valide.
- NISAR GCOV collection validée, période du 21 octobre au 18 novembre 2026 : quatre granules, quatre dates du 25 octobre au 8 novembre. Pas encore de test d'une série temporelle homogène sur ces produits.
- Échantillons STAC de trois éléments chacun : Sentinel-1 RTC en 2020, Sentinel-2 L2A en été 2018, Landsat L2 en été 2015. Échantillons de disponibilité, pas inventaires complets.
- OPERA 2018 : délai dépassé deux fois ; disponibilité non établie. 2021/2023 non interrogés. La proposition d'historique 2020–2025 reste conditionnée à cet inventaire et à la qualité locale.

La première tentative en environnement réseau restreint a donné dix `ConnectionError`. Elle est conservée. Une exécution autorisée avec accès réseau a réussi huit requêtes sur dix ; une relance des deux échecs a ajouté 2026. État final : **neuf requêtes réussies sur dix, une indéterminée**. Les scripts retournent actuellement 0 après avoir écrit les états détaillés : leur code de sortie seul n'est pas une preuve de succès de toutes les requêtes. Voir [résultats](catalogue_checks.json) et journaux.

### Emprises minières publiques : fichier téléchargé et mesure géométrique

Le GeoPackage Maus et al. 2022, DOI `10.1594/PANGAEA.942325`, a été téléchargé depuis PANGAEA sans compte, avec limite de taille et vérification SQLite. Licence CC BY-SA 4.0, base d'imagerie principalement 2019. Cache ignoré par Git : `.cache/public-research/global_mining_polygons_v2.gpkg`, 24 657 920 octets, SHA-256 dans [le résultat](mining_polygons_check.json).

Le [script d'intersection](check_mining_polygons.py) lit le GeoPackage en lecture seule, vérifie WGS84 et calcule les aires en UTM 29N. Trois polygones rencontrent l'emprise. Leur union dans l'emprise couvre 66,64 km². Elle contient 99,31 % du contour d'étude OSM, **ce qui ne mesure pas la précision du contour**.

Le témoin géométrique actuel recoupe ces polygones sur **6,46 km² / 146,46 km², soit 4,41 %**. C'est une nouvelle piste de biais à tester, pas une mesure de son effet sur les résultats radar. Le pilote devra examiner les moitiés calibration/évaluation et comparer avec/sans exclusion de ces zones. Aucun contour publié n'a été remplacé.

### Documentation primaire et littérature

Guides ASF/NASA/JPL, Copernicus, USGS, NASA GPM, UCSB, JAXA, ESA et fiche PANGAEA consultés ; liens et limites d'accès dans [SOURCES.md](SOURCES.md). Le résumé public d'une étude optique de Benguerir publiée dans Heliyon en 2025 est inclus pour situer la contribution. Le texte intégral et la page Resources de Space Apps n'ont pas été vérifiés avec succès ; aucun contrôle d'accès n'a été contourné.

IMERG, CHIRPS, JAXA, WorldCover et SRTM sont des pistes documentées, pas de nouveaux jeux locaux calculés. Aucun résultat de pluie, de persistance ou de concordance intercapteurs n'est annoncé ici.

## Calcul historique et vérifications

Le calcul publié reste `20261118T035545Z`, code `4052c5abf51402aec2a6b1198eb169e2ece681c9`, protocole d'étude 1.2.0 ; le protocole 1.3.1 concerne l'inventaire optique. Paquet conservé : `PK-61e8c6ff068319c9`. Aucun nouveau run scientifique, aucune annotation, aucune revue humaine, aucune validation n'est créé par cette recherche.

Le contrôle hors ligne [verify_research.py](verify_research.py) vérifie les réponses conservées, leurs empreintes et comptages, l'empreinte du GeoPackage si le cache est présent, la syntaxe des scripts, les liens de la recherche et les sorties du run publié contre son manifeste. Il vérifie aussi que `study.json` reste identique à celui du run archivé. Résultats réellement observés et codes de sortie : [checks.json](checks.json), [journal](logs/verification.log).

Résultat final observé : **9 réponses de catalogue vérifiées ; empreinte du GeoPackage conforme ; 703/703 sorties publiées conformes ; `study.json` identique au run archivé ; contrôle des espaces du diff réussi.** L'échec d'accès OPERA 2018 reste explicitement consigné, indépendamment du succès de ces contrôles d'intégrité.

Les suites Python/Web/Playwright n'ont pas été relancées pour cette mission documentaire et de faisabilité : le code applicatif n'a pas changé. Leurs résultats de réception appartiennent au rapport précédent. Les scripts de contrôle ne démontrent pas la qualité scientifique des futurs résultats.

## Prochaines étapes et limites restantes

1. Exécuter le [prompt du pilote](PROMPT_AGENT.md) : cas séparé, protocole versionné avant les nouveaux calculs, 12–20 dates OPERA homogènes si disponibles, contrôle des emprises et témoins, confrontation NISAR, pluie publique si accessible.
2. Vérifier le support des pixels et le coût réel avant d'étendre 2020–2025. Les fichiers SAR et pluie proposés n'ont pas été téléchargés dans cette mission.
3. Évaluer les changements sur des références publiques avec une cible adaptée (persistance/évolution saisonnière). Des composites optiques ne satisfont pas rétroactivement le critère ±3 jours de l'ancien lot strict.
4. Livrer une application et un rapport traçables, même si certains résultats restent indéterminés. Une relecture pédagogique peut renforcer le travail ; aucun contact OCP n'est un prérequis de l'étude ainsi définie.

L'accès aux catalogues n'assure ni continuité des archives, ni homogénéité de traitement, ni qualité pixel. La cartographie de 2019 n'est pas une concession officielle en 2026. La pluie satellitaire ne décrit pas l'arrosage industriel. Les instruments C-band et L-band ne s'interprètent pas par soustraction directe de leurs dB. Ces limites sont intégrées au plan et au prompt, sans affaiblir les critères historiques pour forcer un verdict favorable.

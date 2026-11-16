# Prompt du prochain agent — fiabiliser l'évaluation de Benguerir

Tu travailles dans `C:\Users\Elite\Desktop\EMINES\nasa\codetw2\nasa-in-mining`. Le site est **Benguerir OCP uniquement**. Applique `AGENTS.md` et `docs/AGENT_HANDOFF.md`.

Lis d'abord :

- `docs/audit/2026-11-16-followup/REVIEW.md`, `evidence.json` et `checks.json` ;
- `docs/audit/2026-11-16/PROMPT_AGENT.md` pour l'objectif initial ;
- `docs/SURFACE_STUDY.md`, `docs/NEXT_STEPS.md` et le protocole/configuration de `cases/benguerir-surface-study/`.

Le point de départ audité est `feature/benguerir-surface-study`, commit `b5a6386d0dc9a18bf5f3ad9cabb8272999eba401`. Vérifie l'état réel, conserve les changements de l'équipe et travaille sur une branche dédiée, par exemple `fix/benguerir-validation-foundations`, si les permissions Git le permettent. Si Git est indisponible, travaille dans le périmètre autorisé et laisse la trace des fichiers non commitées. Ne recommence pas le projet depuis zéro.

## Objectif et limites de la mission

Corriger les défauts méthodologiques et logiciels vérifiés, recalculer les résultats, préparer une véritable évaluation indépendante et une passation vérifiable. La réalisation actuelle est utile : 21 acquisitions GCOV réelles, 18 fenêtres dont 16 calculées, cartes, qualité, provenance, rapport et API/interface FR/EN/AR. Conserve ces acquis et les sorties historiques v2.

L'étude n'est pas validée : contour OSM 2020, aucune annotation indépendante. Ne fabrique jamais une validation humaine, une confirmation OCP, une précision, un contour officiel ou un changement minier démontré. Les tests synthétiques restent dans les tests. Termine tout le travail réalisable avant de signaler les preuves humaines manquantes ; ces dépendances ne bloquent pas les corrections et la préparation du dossier.

## 0. Établir la trace dès le départ

Crée `docs/agent-history/<UTC>-validation-foundations/REPORT.md`, `checks.json` et `logs/`. Note le SHA de départ, l'état Git initial, les décisions et les commandes au fil du travail. Référence cette revue. Le rapport doit décrire la réalisation effective, pas reprendre le plan au futur.

Retrouve l'exécution publiée `20261116T131850Z` et le recalcul de revue `20261116T142048Z` si son cache existe. La revue a retrouvé 507/508 fichiers identiques ; seule la date d'exécution dans le HTML et son empreinte diffèrent. Conserve cette publication comme point de comparaison avant toute nouvelle publication.

## 1. Référence temporelle et qualité des différences

1. Amende et versionne le protocole avant le nouveau calcul. Le gel déclaré à 14:00 UTC est incohérent avec la publication à 13:20:21 ; le protocole est déjà présent dans `0b90f3f` à 11:59:51. Ajoute un erratum avec ces preuves Git, le SHA/empreinte de la version de référence et une date réelle pour l'amendement. Ne prétends pas à un pré-enregistrement indépendant démontré par un horodatage saisi manuellement.
2. Pour la **nouvelle référence principale**, sélectionne des paires homogènes sans acquisition partagée avec la cible **ni entre elles**, avec une règle déterministe indépendante de leurs valeurs et au moins trois paires, y compris au niveau des cellules. Conserve la méthode précédente comme comparaison explicitement nommée. La revue démontre que les cinq fenêtres descendantes HH auparavant signalées n'offrent que deux paires mutuellement disjointes : elles doivent pouvoir devenir `insufficient_baseline` sans perdre leur delta descriptif. Ne baisse pas le minimum pour maintenir des résultats. Documente la sensibilité au choix des paires, la dépendance temporelle restante et le caractère rétrospectif des références contenant des dates futures. Sans acquisitions partagées ne signifie pas automatiquement indépendance statistique.
3. Corrige l'agrégation 10→20 m : pour une différence temporelle, moyenner en puissance linéaire sur les **mêmes sous-pixels natifs valides aux deux dates**, puis imposer la couverture commune. Conserver les motifs de qualité et le traitement du bruit par canal. Le contre-exemple `[[1,1],[1,100]]` inchangé avec un sous-pixel différent masqué par date produit aujourd'hui +15,315 dB ; il doit devenir non observable si seuls 2/4 sous-pixels sont communs. Ajouter aussi un cas où 3/4 sont communs et donnent la différence attendue. Vérifier HH et HV. La revue n'a trouvé aucun impact de ce défaut sur les cellules HH valides actuellement publiées ; ne prétends pas qu'il explique les anomalies actuelles.
4. Vérifie l'alignement des rasters associés, la cohérence entre masque, carte et statistiques et les cas aux limites. Maintiens la séparation collection/CRID/orbite/géométrie/polarisation/durée. N'invente aucun masque de layover, aucune calibration et aucune précision de localisation absents des produits.

## 2. Construire un échantillon d'évaluation admissible

Corrige `surface/study.py:_references` et `surface/references.py` :

- Utiliser réellement `ctrl_eval` : chaque unité témoin doit être entièrement hors calibration ; documenter les exclusions aux frontières et toute marge spatiale retenue. Actuellement, 40/73 unités touchent la calibration, dont 34 entièrement.
- Identifier les données de développement, leurs scènes optiques communes, les réutilisations spatiales et temporelles. 46 tâches actuelles viennent directement des fenêtres de développement. Les séparer d'une évaluation réservée ; ne pas revendiquer un holdout temporel si les données ont déjà servi aux choix ou à la référence de traitement.
- Séparer comparaisons strictes et exploratoires jusque dans les métriques. Aujourd'hui, 71 tâches strictes et 117 exploratoires sont mélangées. Un décalage optique de huit jours ne constitue pas une vérité du changement durant la fenêtre radar de douze jours. Définir la quantité réellement évaluée et afficher les intervalles et décalages de chaque référence.
- Définir les groupes de dépendance à partir des scènes partagées, pas seulement de l'identité exacte du couple. Conserver l'identité des lieux réutilisés et expliquer leur traitement statistique. Aucune duplication des mêmes images ne peut augmenter artificiellement le nombre de preuves.
- Documenter l'univers évalué, la règle 60 m, les unités exclues/partiellement observées, les probabilités de tirage et les effectifs par strate/groupe. Les performances d'unités homogènes retenues ne sont pas un rappel sur toute la mine.

Produis un tableau d'éligibilité : chaque candidat, motif d'inclusion/exclusion, calibration/développement, dates, dépendances, couverture et effectif. Si le plan réservé ne satisfait pas les effectifs/groupes requis, reste `insufficient_reference`/`awaiting_annotations` et précise les acquisitions ou observations supplémentaires nécessaires. Préparer un lot exploratoire distinct reste possible ; ne le convertir pas en validation de réserve par changement de nom.

## 3. Réparer le paquet aveugle et les critères de validation

1. Remplacer tous les identifiants publics par des identifiants opaques stables, sans strate, indicateur radar, score ni convention permettant de les décoder ; mélanger l'ordre indépendamment des strates. Garder les correspondances et probabilités dans un dossier analyste séparé. Rechercher les fuites dans les noms de fichiers, GeoJSON, CSV, métadonnées et consignes. Le paquet actuel fuit pour 188/188 tâches.
2. Livrer un dossier/une archive **annotateur** autonome contenant uniquement ses images optiques datées, unités, consignes et formulaire ; un autre dossier contient la table analyste. Ne pas envoyer ce paquet à qui que ce soit sans instruction de l'utilisateur. Déclarer le paquet initial impropre à l'aveugle ; ne pas réutiliser des annotations faites après exposition au radar comme aveugles.
3. Rendre l'unité de 60 m identifiable sur les images de contexte avec un repère neutre, une échelle, les dates et la résolution/grille effectives. Ne pas confondre le pas natif Sentinel-2 avec la grille réellement présentée.
4. Dans `evaluate`, compter seulement les groupes qui contribuent aux métriques d'unités radar évaluables. Le cas synthétique avec deux groupes évaluables plus un groupe uniquement `not_observable` doit être refusé au seuil trois.
5. Typer et valider strictement les métadonnées : `reviewer_independent: "false"` ne doit jamais devenir vrai ; rejeter les valeurs ambiguës. Contrôler les auteurs, dates, sources, étiquettes, doublons et attestations d'aveugle. Les propositions `agent`/`automated` ne peuvent pas satisfaire la revue humaine. Documenter la dépendance aux déclarations humaines que le logiciel ne peut vérifier lui-même.
6. Revoir pondérations, traitement des réponses manquantes/indéterminées et incertitudes en fonction de l'échantillon réellement éligible. Afficher les effectifs et la portée exacte de chaque métrique ; ne pas promouvoir l'étude par un simple statut ou booléen.

Ajouter des tests avec un paquet **non vide**, au moins deux strates et des scènes optiques effectivement présentes dans la fixture synthétique de test. Le test actuel « blind_packet_hides_radar » ne couvre pas ce cas. Tester aussi l'absence de calibration dans toutes les cellules d'une unité, le retrait des groupes de développement, les scènes partagées, strict/exploratoire, les deux contournements de validation et l'absence d'annotations.

## 4. Recalculer, comparer et terminer les contrôles logiciels

- Relancer sans publication, vérifier entrées/sorties et produire un diff scientifique avec `20261116T131850Z` : fenêtres calculables, références, couverture, deltas, surfaces signalées, ratios/incertitudes, Z1/N1–N4, effectifs d'évaluation et conclusions. Expliquer chaque changement. Ne pas maintenir un ancien chiffre dans l'interface ou le rapport s'il n'est plus justifié.
- Conserver les motifs de rejet et les deltas descriptifs disponibles même lorsque le signalement est indisponible. Le manque de référence n'est pas une absence de changement.
- Corriger la fermeture du serveur Playwright sous Windows. La revue a vu 22 parcours réussir puis rester bloqués ; un arrêt manuel du serveur a été nécessaire. Le nouveau contrôle doit retourner seul, avec code 0 et sans processus/port résiduel, dans un délai borné. Ne jamais arrêter des processus étrangers au test.
- Exécuter la suite Python, Vitest, build/types/contrat pertinents, puis E2E FR/EN/AR bureau et 390 px contre l'API réelle. Capturer commandes, journaux, durée, codes de sortie et interventions. Corriger les échecs ; ne pas recopier les anciens résultats.
- Effectuer une seconde exécution pour vérifier la reproductibilité, en séparant les identifiants/horodatages/empreintes dérivées des différences scientifiques. Vérifier un démarrage depuis une copie propre sans cache de données ni jeton pour consulter les sorties publiées, si les dépendances sont disponibles.
- Publier localement la nouvelle sortie seulement après validation des fichiers et du contrat ; préserver le point de comparaison historique. Mettre à jour documentation, API, types et UI ensemble. Pas de push/PR automatique sans autorisation dans la session.

## 5. Préparer la validation externe et la passation finale

Préparer le dossier de revue du périmètre sur imagerie contemporaine datée : contour actuel de travail, images et sources, classes visibles à relever, secteurs incertains, grille de décision et formulaire de revue. Une proposition dessinée par l'agent doit rester une proposition. Garder `historical_map` ou un état de proposition tant qu'aucune revue indépendante réelle n'est disponible ; `operator_confirmed` exige une confirmation écrite réelle. Corriger les prochaines étapes pour que personne ne reçoive l'ancien paquet défectueux.

N'ajoute pas OPERA, un modèle de classification, de la LOS, du volume ou des alertes de danger dans cette mission. Les acquisitions supplémentaires nécessaires à un plan de référence admissible peuvent être inventoriées et préparées en documentant leur besoin ; aucune donnée ne doit être inventée pour atteindre un effectif.

La tâche est terminée lorsque les corrections et leurs tests sont réalisés, le calcul/comparatif est livré, l'interface correspond aux nouvelles preuves, et les dépendances externes restantes sont précisément préparées. Elle n'exige pas de déclarer l'étude « validée » en l'absence des personnes et observations nécessaires.

**Trace finale obligatoire :** rapport daté, `checks.json`, logs utiles sans secrets, SHA de départ et commits disponibles, identifiants des calculs et protocoles, tableau avant/après, résultats réellement observés, défauts ouverts et prochaines actions. Ajouter un lien dans le README. Si GitHub a été utilisé avec autorisation, fournir le lien et vérifier le SHA distant ; sinon dire explicitement que la livraison est locale. Dans ta réponse finale, donner ces liens afin que l'agent coordinateur puisse reprendre sans accéder à ta conversation.

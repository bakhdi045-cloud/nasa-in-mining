# Mission suivante : dossier scientifique et campagne de validation

Travaille dans `nasa-in-mining`, **Benguerir OCP uniquement**. Lis `AGENTS.md`, `docs/AGENT_HANDOFF.md`, le README et `docs/audit/2026-11-18-closure/REVIEW.md`.

La clôture technique est reçue dans le périmètre contrôlé. Point de départ vérifié : branche `feature/technical-closure`, HEAD `c33ae08a6e8a1de5f1273235602f8cefc877763b`, run `20261118T035545Z`, code `4052c5a`, paquet `PK-61e8c6ff068319c9`. Vérifie l'état réel à ta reprise, préserve les travaux de l'équipe et `.vscode/`, laisse `NASA_SAR` intact.

**Objectif : livrer un dossier scientifique examinable et une demande de preuves précise.** Il reste zéro annotation, aucun contour confirmé par OCP et aucun lot strict suffisant. Ne transforme pas cette mission en refonte du projet ou en nouvelle boucle de corrections sans défaut identifié.

## 1. Rédiger le livrable scientifique avec les résultats existants

Crée `docs/study-delivery/benguerir/REPORT_SCIENTIFIQUE.md` et une version HTML autonome imprimable, avec figures locales et liens de provenance. Réutilise les cartes et exports du run publié. Aucune image synthétique ne doit servir d'observation. Le titre et la première page doivent dire **étude exploratoire de changements de surface, non validée**.

Le rapport doit traiter explicitement les cinq demandes initiales :

1. Localisation et périmètre : carte datée, source OSM, statut `historical_map`, limites de la délimitation, dossier de revue disponible. Ne présente pas ce contour comme concession ou limite d'exploitation confirmée.
2. Changements radar : cartes lisibles à l'intérieur et autour du site, légendes, unités, témoins, dates. Distingue variation mesurée, signalement avec référence suffisante et non-observabilité ; ne transforme pas un écart de rétrodiffusion en volume, activité certaine ou déplacement.
3. Données et qualité : produits NISAR utilisés, identifiants, acquisitions UTC, statut des produits, masques et motifs d'exclusion, échelle effective, limites de calibration. Les sources optiques sont identifiées séparément.
4. Comparaison optique : ce qui est réellement observé, rôle développement/exploratoire/réserve, indépendance des acquisitions. Présente clairement les bornes d'inventaire 4/2/1 sous le protocole 1.3.1 et leurs limites. Un candidat confirmé par les règles de qualité n'est pas une vérité terrain.
5. Conclusion : résultats étayés, interprétations possibles et indéterminations. Prépare un tableau « observation / preuve / explications alternatives / information nécessaire ». N'attribue aucune opération minière sans preuve.

Le run et le paquet restent sous le protocole 1.2.0 ; les versions 1.3.x concernent l'inventaire optique. Mentionne ce découpage et le caractère rétrospectif de l'analyse. Cite les fichiers et sources primaires déjà établis, vérifie toute nouvelle affirmation externe. Aucun recalcul radar n'est nécessaire pour éditer ce rapport.

## 2. Préparer une collecte de preuves utilisable par le porteur

Crée `docs/study-delivery/benguerir/PLAN_COLLECTE.md` avec une table dérivée des acquisitions réelles, sans dates inventées : fenêtre radar, dates des deux acquisitions, créneau optique admissible avant `[t0 − 3 jours, t0]`, après `[t1, t1 + 3 jours]`, emprise nécessaire, données déjà disponibles, motif du manque et priorité.

Le but est d'obtenir **trois groupes admissibles au total**, sans acquisitions partagées ni données de développement réutilisées. Il manque deux groupes par rapport au candidat confirmé, un même dans le scénario favorable ; l'emploi de sources à 30 m reste à qualifier. Ne demande pas mécaniquement trois nouvelles paires si des références existantes pourront être utilisées. Propose un ordre de demande et une solution de repli si elles ne sont pas retenues.

Décris aussi ce qu'une observation de site doit contenir pour être exploitable : date/heure et incertitude, localisation/emprise, nature de l'observation, auteur et provenance, droits d'usage. Une déclaration générale sans ancrage temporel et spatial ne remplace pas une référence.

Réutilise et précise les brouillons existants pour préparer, **sans envoi** :

- une demande OCP/UM6P portant sur contour géoréférencé daté, images/observations aux créneaux identifiés et calendrier d'opérations/pluie/arrosage ;
- une demande ASF/NISAR listant les produits réellement utilisés et les informations de RCID/calibration manquantes ;
- une invitation de relecteur expliquant la tâche, le statut exploratoire du paquet actuel, les formulaires et les pièces à recevoir. Ne mets aucun résultat radar dans le matériel aveugle.

Ne demande pas au propriétaire de choisir arbitrairement le masque le plus favorable ou une résolution pour atteindre le résultat. Conserve les désaccords et explique quelle justification scientifique serait nécessaire. Même avec deux groupes, la validation reste impossible selon les critères actuels.

## 3. Organiser une passation sans compromettre l'annotation

Crée un index des livrables destiné au porteur, avec chemin, usage, destinataire prévu, version/empreinte et état « prêt / à fournir / non envoyé ». Référence le paquet figé actuel et le dossier de revue du périmètre ; ne les modifie pas pour les besoins de présentation.

Sépare le dossier scientifique du paquet aveugle. Le futur annotateur ne reçoit ni rapport radar, ni strates, ni cartes de signalement. Le paquet actuel permet une évaluation exploratoire ; aucun simple remplissage de ses réponses ne peut créer le lot strict de réserve absent.

Prévois le mode de réception : préserver les fichiers reçus et leur provenance, contrôler identifiants et empreintes, signaler les données manquantes, rattacher une réponse à son paquet. Réutilise les mécanismes du dépôt. Ne crée aucune réponse fictive et ne déclare ni indépendance humaine ni confirmation OCP à la place de la personne concernée.

## Vérification et fin de mission

Vérifie les chiffres contre `study.json` et l'inventaire, les liens, les dates, la présence des figures et la lisibilité de l'HTML imprimable. Les 108 couches/rasters comprennent **104 radar et 4 fonds RGB optiques**. Préserve les artefacts publiés et le paquet ; vérifie leurs empreintes après livraison. Ne relance pas toute la batterie pour des documents seuls ; teste les seuls composants techniques que tu aurais dû modifier.

Laisse un rapport daté dans `docs/agent-history/`, `checks.json`, les commandes réellement exécutées, résultats et limites. Fournis les références Git disponibles et les chemins des livrables ; mets à jour le README et `HUMAN_INPUTS_NEEDED.md` sans supprimer l'historique. Les nouveaux fichiers de réception peuvent être intégrés à des commits thématiques si le contexte le permet.

Ne fais aucun push, PR, achat, nouveau compte ni message à un tiers. Termine avec les documents prêts à examiner et la liste courte des seuls actes humains nécessaires. La mission est terminée quand ce dossier est complet et vérifié ; elle ne doit pas prétendre terminer la validation scientifique en l'absence des preuves demandées.

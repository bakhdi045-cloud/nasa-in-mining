# Mission suivante — références indépendantes et paquet d'annotation figé

Tu travailles dans `C:\Users\Elite\Desktop\EMINES\nasa\codetw2\nasa-in-mining`, sur **Benguerir OCP uniquement**. Respecte `AGENTS.md` et `docs/AGENT_HANDOFF.md`. Lis :

1. `docs/audit/2026-11-18/REVIEW.md`, `evidence.json`, `checks.json` ;
2. `docs/agent-history/20261116T145009Z-validation-foundations/REPORT.md` et sa comparaison ;
3. `docs/generated/optical_needs.md`, `docs/NEXT_STEPS.md`, le protocole 1.1.0, `src/nasa_in_mining/surface/{references,packet}.py`.

Base auditée : branche locale `fix/benguerir-validation-foundations`, commit `e4a05bec41edb3cf52d225abbbe8acd940e16478`. Publication locale : `20261116T151130Z`, code `3f83a4a`. Recalcul indépendant : `20261118T010429Z`, 700/701 sorties identiques, seul le run ID du HTML diffère. Inspecte l'état courant ; préserve les changements de l'équipe, `.vscode/`, les résultats historiques et les audits. Utilise une branche dédiée si permis ; ne recommence pas la refonte du projet.

**Objectif :** rendre la collecte des références sûre et traçable, déterminer quelles observations réelles peuvent soutenir l'évaluation de réserve, et préparer la revue humaine du périmètre. L'étude demeure exploratoire. Ne simule aucune annotation, aucun avis humain, aucune confirmation OCP. Termine les travaux indépendants des personnes avant de signaler les dépendances externes restantes.

## 1. Corriger la définition de l'unité avant toute annotation

Le protocole annonce des unités de 60 m homogènes et entièrement observées. Le code retient des blocs signalés avec au moins 5/9 cellules valides et au moins la moitié des cellules valides signalées ; 72 des 84 unités signalées du paquet actuel sont mixtes (toutes sont observées ici).

Décision du coordinateur : **conserver cette règle majoritaire nominale**, l'écrire exactement dans le protocole amendé, les contrats, les consignes analyste, les métriques et les rapports. Retirer les affirmations d'homogénéité totale. Ne pas changer les cartes radar pour corriger un problème de définition d'annotation. Une analyse sur blocs entièrement homogènes, si nécessaire, reste distincte et ne remplace pas discrètement le plan nominal.

Enregistrer par unité analyste : nombre de cellules observées, nombre signalé, fractions correspondantes, règle et motifs d'éligibilité. Prévoir l'identification explicite des unités partiellement observées et leur portée statistique, sans révéler de catégorie radar à l'annotateur. Les métriques portent sur cet univers de blocs, pas sur toute la mine. Tester les limites 4/9, 5/9, 9/9 valides, majorité atteinte/non atteinte, bloc mixte et bloc entièrement signalé. Conserver le refus des références humaines insuffisantes.

## 2. Figer et identifier chaque livraison d'annotation

Aujourd'hui l'identifiant opaque dépend de lot/groupe/strate/position mais pas des scènes, dates ou fenêtre. Un ancien formulaire peut donc rester syntaxiquement compatible avec une nouvelle affectation d'images. L'import ne vérifie aucune identité de paquet.

- Construire un **manifest de livraison immuable** : version du protocole et du plan, identité des unités/géométries, acquisitions d'origine et dates, traitement/grille, images affichées et leurs empreintes. Définir un `packet_id` et une empreinte canonique sans boucle de hachage de l'archive contenant sa propre empreinte.
- Exiger l'identité du paquet dans les réponses et vérifier chaque unité contre le manifest de cette livraison. Refuser sans promotion scientifique les réponses d'un autre paquet, les scènes remplacées, dates changées, images altérées, unités inconnues/dupliquées et fichiers de métadonnées incohérents.
- Conserver la table analyste séparément. Les identifiants publics doivent rester opaques ; ne pas y ajouter les dates radar ou les strates en clair. Ne pas présenter une clé dérivée d'une graine publique comme un secret. Utiliser une correspondance stable figée ou une méthode dont les limites sont exactes et documentées.
- La reconstruction identique d'un paquet doit conserver son identité ; une modification de contenu scientifique doit changer sa version/empreinte. Conserver les paquets déjà remis et ne jamais réaffecter leurs réponses.
- Préparer une migration explicite du paquet `151130Z`, qui n'a aucune annotation. Le paquet `131850Z` reste impropre à l'aveugle. Ne fabriquer aucune réponse pour démontrer une réussite : les données synthétiques restent dans les tests.

Critères d'acceptation : un paquet non vide passe le contrôle de fuites et l'import de sa fixture de réponses ; une ancienne réponse échoue lorsque seule une date/scène/image change, même si lot/groupe/strate/position sont identiques ; le recalcul d'un paquet inchangé est reproductible.

## 3. Inventorier réellement les références disponibles

Le lot strict de réserve est vide. Les 287 unités actuelles sont réparties dans deux lots remplis (155 exploratoires de réserve, 132 strictes de développement), plus ce lot vide. Les annoter ne suffit pas à créer une validation de réserve.

Commencer par un inventaire indépendant des valeurs radar :

- Reprendre toutes les fenêtres radar HH ayant une référence suffisante hors développement, leurs heures UTC exactes et les raisons d'échec actuelles. Consulter les catalogues officiels/partenaires disponibles, avec pagination, identifiants, date de requête et provenance des réponses ; ne pas conclure à une absence globale à partir du cache local.
- Examiner d'abord Sentinel-2 L2A. Distinguer images absentes du cache, scènes absentes du catalogue, couverture insuffisante, nuages/ombres, critères temporels non satisfaits et accès refusé. Respecter l'encadrement avant/après utilisé par le protocole, pas seulement une différence de dates arrondie. Ne pas arrondir 3,2 jours à trois jours pour gagner une fenêtre.
- Au besoin, examiner Landsat 8/9 Collection 2 ou NASA HLS. Consulter leurs guides officiels ; vérifier accès, bandes, facteurs radiométriques, qualité et résolution. HLS S30 issu d'une scène Sentinel-2 déjà utilisée ne compte pas comme une observation indépendante. Identifier les acquisitions physiques d'origine à travers les différents distributeurs/produits, y compris les scènes de développement.
- Évaluer les groupes par partage des acquisitions et les réutilisations spatiales. Trois produits commerciaux ou trois dérivés d'une même acquisition ne sont pas trois groupes. Maintenir le minimum existant et documenter la fragilité des intervalles avec peu de groupes.
- Ne pas déduire la qualité locale du seul pourcentage nuageux d'une tuile. Recalculer les masques sur les régions/unités pertinentes. Si une méthode d'évaluation sur les seules unités localement claires est proposée, l'amender **avant** toute sélection par résultat, garder l'analyse nominale distincte et mesurer le changement d'univers ; ne pas baisser silencieusement les exigences globales.
- Pour une lecture humaine plus détaillée, vérifier la disponibilité des bandes visibles Sentinel-2 natives utiles, sans prétendre qu'agrandir une image de 20 m apporte du détail. L'introduction de produits à 30 m exige de justifier la taille des unités et la comparaison avec le radar ; aucun rééchantillonnage ne crée une meilleure résolution.

Livrer une table exploitable JSON/CSV/Markdown : fenêtre, source, acquisition d'origine, identifiant de produit, UTC, décalages, résolution, couverture, masque qualité, rôle développement/réserve, groupe, admissibilité, raison, accès, empreintes et chemins téléchargés. Conserver aussi les rejets. Calculer le nombre maximal de groupes stricts admissibles réellement disponibles.

Télécharger seulement les bandes et emprises nécessaires des candidats pertinents ; protéger les jetons et rester dans les accès déjà autorisés. Ne pas ajouter d'achat d'imagerie ou de compte payant. Si l'accès manque, conserver l'inventaire et les tâches exactes qui nécessitent une intervention, tout en terminant les autres étapes.

Sources de départ vérifiées par le coordinateur : https://hls.gsfc.nasa.gov/ ; https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-reflectance . Ces documents décrivent les produits ; ils ne prouvent pas la disponibilité d'images claires sur Benguerir aux dates voulues.

## 4. Préparer une collecte et une revue de périmètre réalisables

Si au moins trois groupes stricts de réserve et les effectifs requis sont admissibles, préparer une livraison d'annotation figée avec sources et dates vérifiées, consignes de changement visible/indéterminé et protocole d'indépendance. Définir avant collecte la gestion des désaccords et de la non-réponse ; ne pas transformer les seules réponses favorables en score sur tout l'échantillon. L'annotation est une référence d'imagerie datée, pas une confirmation de la cause minière ni de la limite administrative.

Sinon, publier un **constat d'insuffisance étayé** : nombre de groupes réellement obtenus, verrous précis et observations datées nécessaires. Un lot exploratoire peut servir à tester le dispositif, clairement séparé ; ne pas l'appeler réserve stricte et ne pas élargir le seuil de trois jours pour atteindre le nombre attendu.

Poursuivre le dossier `boundary/review_packet/` indépendamment de ce résultat : sources récentes datées, secteurs douteux, grille de revue, classes à tracer et informations à demander à OCP/UM6P. Une proposition dessinée par l'agent reste une proposition documentée. `remote_sensing_reviewed` nécessite une revue réelle ; `operator_confirmed` une confirmation réelle. Ne pas présenter le contour OSM 2020 comme une concession officielle.

Préparer la liste exacte des éléments à fournir par le porteur du projet et les fichiers qu'un relecteur recevrait, avec séparation annotateur/analyste. **Ne rien transmettre et ne contacter personne sans instruction explicite du propriétaire.** L'absence de relecteur ne doit pas interrompre les corrections, l'inventaire ou la préparation des livrables.

## 5. Corriger la robustesse observée du lanceur et vérifier la livraison

Le 18 novembre : en environnement Windows restreint, inspection des processus refusée, un parcours FR a échoué sur une attente de cinq secondes, puis le délai annoncé de 180 s n'a pas terminé le test ; intervention à 250 s, sortie 4. Reprise avec les droits nécessaires, sans calcul scientifique concurrent : 22/22, 84 s, fermeture autonome. Ne pas annoncer que le premier échec n'a pas eu lieu ; sa cause de latence exacte reste indéterminée.

- Distinguer port libre, occupé et état inconnu lorsque l'inspection échoue. Examiner les codes/erreurs des sous-processus et borner les commandes d'inspection/terminaison. Une absence de sortie après « accès refusé » n'est pas une preuve d'absence de serveur.
- N'arrêter que les processus dont l'appartenance au test est prouvée (PID/filiation), jamais un serveur étranger reconnu seulement par son texte de commande. Ne pas garantir une terminaison que l'environnement empêche ; signaler immédiatement la limite et un statut d'échec sans faux succès.
- Ajouter des contrôles ciblés du port étranger, de l'inspection refusée, de l'arrêt qui échoue et d'un processus de test qui ne termine pas. Diagnostiquer l'attente du KPI à partir du chargement réel ; ne pas masquer les échecs en supprimant les assertions ou par des relances infinies.
- Exécuter tests scientifiques pertinents, suite Python, Vitest, contrat/types/build, puis E2E dans l'environnement documenté. Ne pas lancer simultanément le recalcul lourd si cela rend la mesure de fermeture ambiguë.
- Si les sorties scientifiques ou les paquets changent, recalculer sans publication, vérifier le manifest et comparer avec `151130Z`, puis publier localement seulement après les contrôles. Si seules les métadonnées de définition changent, démontrer les invariants radar. Conserver les deux publications comme références traçables.

## 6. Passation obligatoire

Créer dès le début `docs/agent-history/<UTC>-independent-reference-readiness/REPORT.md`, `checks.json` et les journaux utiles. Fournir le SHA de départ, commits disponibles, code de chaque calcul, protocoles/empreintes, références de catalogues, commandes et résultats réellement observés, échecs et reprises, diff scientifique, paquets figés et statut des preuves humaines. Ajouter un lien dans le README en distinguant clairement les anciennes revues de l'état courant.

Ne pas ajouter OPERA, classification minière, volumes, teneur, LOS ou alertes de danger à cette mission. Pas de push/PR automatique sans autorisation. La tâche est achevée lorsque les corrections, l'inventaire et les dossiers vérifiables sont livrés, même si une référence indépendante n'est pas encore disponible. **Ne jamais confondre livraison technique terminée et étude validée.**

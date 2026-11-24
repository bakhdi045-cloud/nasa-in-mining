# Réception de la clôture technique

18 novembre 2026 — Benguerir OCP uniquement.

**Décision : accepter les trois corrections techniques dans le périmètre contrôlé et passer à la préparation de la revue scientifique externe.** Cette réception ne constitue pas une validation scientifique. Aucun nouveau défaut bloquant n'a été mis en évidence par les contrôles ci-dessous ; les tests du lanceur ont une réserve d'environnement précisément documentée.

Demande : évaluer le [compte rendu de clôture](../../agent-history/20261118T034500Z-technical-closure/REPORT.md) et définir la prochaine mission. Départ : [revue précédente](../2026-11-18-readiness/REVIEW.md). Livraison : [prochain prompt](PROMPT_AGENT.md), [checks.json](checks.json), [preuves](evidence.json), [script de contrôle](verify_reception.py) et [commandes](commands.log).

## Références et modifications de cette réception

- Branche reçue : `feature/technical-closure`.
- HEAD vérifié : `c33ae08a6e8a1de5f1273235602f8cefc877763b`.
- Run publié : `20261118T035545Z`, code `4052c5abf51402aec2a6b1198eb169e2ece681c9`.
- Paquet : `PK-61e8c6ff068319c9`, inchangé, aucune réponse.
- Avant cette revue : seul `.vscode/` non suivi, préservé.
- Cette réception ajoute ce dossier et son lien dans le README. Aucun changement de traitement, seuil, donnée publiée, protocole ou paquet ; aucun nouveau run scientifique. Travaux locaux non commités, `.git` en lecture seule dans ce contexte. Aucun push, PR ou envoi ; `NASA_SAR` non modifié.

## Contrôles observés dans cette réception

| Contrôle | Résultat |
|---|---|
| Python relancé | **148/148**, 306,593 s, code 0 |
| Vitest relancé | **22/22**, code 0 |
| Recalcul optique hors ligne | **84/84** recadrages, 9 paires, bornes **4 / 2 / 1**, code 0 |
| Liens entre produits mesurés, CSV et paires | cohérents ; aucune qualité manquante pour les produits des créneaux stricts hors développement examinés |
| Délais UTC et optimisation indépendante du nombre de groupes | cohérents ; 4 catalogue, 2 possibles, 1 confirmé |
| Réponses brutes des quatre catalogues conservés | empreintes et effectifs conformes |
| Entrées et sorties déclarées du run publié | **286/286** et **703/703** conformes |
| Contrat et `verify_run` | aucune erreur |
| Paquet figé | aucune erreur d'intégrité, zéro annotation |
| Couches et rasters comparés au run `20261118T020728Z` | **108/108 identiques**, dont **104 radar et 4 fonds RGB optiques** |
| Reproduction déjà conservée `20261118T035801Z` | **702/703 identiques** ; HTML identique après neutralisation du run id |
| Lanceur, environnement restreint | **10/14**, code 1 ; retour autonome en 30,799 s, sans intervention |
| Lanceur, hors restriction | **14/14**, code 0, retour autonome en 13,875 s |

La reproduction a été comparée sur disque : elle n'a pas été recalculée pendant cette réception. Les deux parcours Playwright complets, le build, le typecheck et le clone vierge sont documentés dans la passation de l'agent, mais **non rejoués ici**. Les vérifications d'empreintes portent sur les fichiers déclarés et ne prouvent pas à elles seules leur exhaustivité, leur authenticité distante ou une validation indépendante.

## Évaluation des trois corrections

### Inventaire optique : correction reçue

Les 84 produits ont leurs propres recadrages QA et leurs propres statuts. Le calcul hors ligne retrouve 34 produits acceptés, 20 rejetés pour qualité et 30 rejetés pour couverture. Les produits hors couverture ne sont plus traités comme un désaccord de qualité avec le produit couvrant la zone.

Le contrôle de réception ajoute au vérificateur livré : correspondance des statuts entre produits, lignes CSV et paires ; contrôle des créneaux avec les instants UTC non arrondis ; vérification des réponses brutes conservées ; optimisation du nombre de groupes avec une autre implémentation. Aucune divergence observée.

**Conclusion recevable, avec sa portée :** selon les règles de l'inventaire 1.3.1, les instantanés de catalogues du 18 novembre, l'emprise et la période examinées, le maximum possible est de deux groupes stricts hors développement, contre trois requis. Le groupe confirmé est un candidat d'inventaire à 30 m ; ce n'est ni un lot annoté ni une référence scientifiquement validée.

Les protocoles ont deux périmètres : le run radar et le paquet restent sous **1.2.0**, l'inventaire optique est amendé en **1.3.1**. Cela explique que le paquet soit inchangé. Les amendements sont postérieurs à l'observation de résultats : ils ne constituent pas une préinscription indépendante.

Le désaccord du 16 octobre doit rester explicite. Inutile de demander au propriétaire de choisir immédiatement un masque pour « gagner » un groupe : même une décision favorable laisse le total à deux. Les politiques des produits sont différentes ; une décision future doit reposer sur une justification scientifique et conserver la comparaison, pas sur la valeur souhaitée du résultat.

### Lanceur : défaut de blocage corrigé, réserve de test conservée

L'orchestration possède maintenant une fin indépendante de la sortie de l'enfant. Le test qui lance réellement `run_e2e.mjs` avec arrêt refusé passe, rapporte le code 6 et rend la main. La précédente intervention manuelle n'a pas été nécessaire.

Dans l'environnement restreint, quatre tests échouent parce que leurs assertions attendent un arrêt réellement réussi, y compris le nettoyage final d'un scénario qui simule un refus. Les résultats observés sont correctement non nuls et les survivants ne sont pas présentés comme nettoyés. Les processus factices ont une minuterie interne ; la suite se termine seule. Hors restriction, les quatorze tests passent.

**Ne pas annoncer « 14/14 dans tous les environnements ».** Cette réserve n'établit pas un retour du défaut d'attente indéfinie. Aucun test Playwright complet réellement bloqué en environnement restreint n'a été exécuté ici. Il n'est pas nécessaire de relancer une mission entière sur le lanceur pour préparer le dossier scientifique ; conserver les deux résultats dans sa trace.

### Paquet historique : correction reçue

Le test de non-régression figure dans les 148 tests exécutés. Le code sépare le contexte historique (unités, éligibilité, tailles de sondage, graine et identifiant) du contexte courant. Une réponse à un ancien paquet n'est plus comptée parmi les réponses courantes et ne produit pas de preuve pour l'étude courante. La correction répond au défaut reproduit par l'agent.

L'étude réelle conserve `awaiting_annotations` et zéro réponse. Les essais synthétiques ne sont pas des observations humaines.

## Où en sont les cinq objectifs initiaux ?

| Objectif | État réel | Ce qui manque |
|---|---|---|
| Périmètre vérifié | contour OSM 2020, `historical_map`, revue en attente | revue géoréférencée datée ; confirmation écrite OCP pour l'état opérateur confirmé |
| Carte de changements radar dans et autour du site | variations de rétrodiffusion et signalements calculés ; 8 fenêtres avec référence temporelle suffisante | interprétation indépendante ; le signal radar n'identifie pas seul une opération minière |
| Dates et masque de qualité | disponibles et traçables dans le run | vérifier la calibration applicable aux produits lorsque les RCID sont obtenus |
| Comparaison indépendante | comparaisons optiques disponibles ; aucun lot strict de réserve suffisant ni annotation | données complémentaires admissibles et évaluation indépendante |
| Conclusion expliquant changements et indéterminations | conclusions exploratoires et limites disponibles | attribution causale étayée, si les observations futures la permettent |

## Décisions pour la suite

1. Garder `20261118T035545Z` comme référence de livraison. Aucune refonte, modification de seuil ou nouveau calcul radar demandé sans donnée ou défaut nouveau.
2. Préparer un dossier scientifique lisible, rattaché aux sorties existantes, et une campagne de collecte avec des dates UTC exactes. Réutiliser les paquets existants ; ne pas refaire leur contenu pour produire artificiellement une nouvelle livraison.
3. Séparer trois usages : dossier scientifique complet pour le porteur, paquet aveugle d'annotation exploratoire, paquet de revue du périmètre. L'annotation du paquet actuel ne suffit pas à valider l'étude.
4. Conserver le 30 m comme source complémentaire candidate et le désaccord de masque comme non résolu. Ces choix ne débloquent pas les trois groupes ; ils n'exigent donc pas une décision immédiate du propriétaire.
5. Réserver les demandes au propriétaire à ce qu'il peut effectivement fournir : choix/autorisation de contact du relecteur et des organismes, puis documents ou observations. Aucun envoi sans instruction explicite.

Le prochain agent doit produire les documents et demandes exactes prêts à examiner, puis s'arrêter au point où de vraies preuves externes sont nécessaires. Il ne doit ni inventer des réponses ni relancer un cycle de corrections sans défaut nouveau.

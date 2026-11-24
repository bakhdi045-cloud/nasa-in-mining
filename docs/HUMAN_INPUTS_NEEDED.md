# Passation courante : étude étudiante sur données publiques

**Décision du propriétaire du 18 novembre 2026 : aucune donnée interne, autorisation de transmission ou confirmation OCP n'est nécessaire pour poursuivre le nouveau projet.** Le propriétaire est étudiant, sans accès opérateur. Les demandes ci-dessous sont conservées comme archive de la clôture précédente ; elles ne sont plus une liste de prérequis de livraison.

Suivre le [nouveau plan scientifique](research/2026-11-18-public-data/PLAN_ETUDE.md) et le [prompt du pilote](research/2026-11-18-public-data/PROMPT_AGENT.md). Les [sources publiques et leurs preuves d'accès](research/2026-11-18-public-data/SOURCES.md) permettent d'étudier les changements de surface et leur persistance. Aucun seuil du protocole historique n'est modifié ; son lot strict reste insuffisant.

## Ce qui reste à faire dans ce périmètre

- **Travail technique autonome :** exploiter les recadrages OPERA/Sentinel-1 disponibles au catalogue, éprouver les témoins face aux emprises minières publiées, extraire un contexte pluviométrique, puis étendre l'analyse historique si le pilote le permet. Les dates, géométries, versions, licences et masques conditionnent l'utilisation réelle des données.
- **Choix méthodologiques à documenter par l'agent :** résolution et taille des unités adaptées, masque par produit, critères de persistance, contrôle des dépendances temporelles et spatiales. Ce sont des décisions à justifier dans un nouveau protocole, pas des questions imposant une décision arbitraire du propriétaire ni une relaxation du protocole ancien.
- **Relecture pédagogique facultative :** un enseignant ou un autre étudiant peut relire les interprétations ou annoter de l'imagerie publique. Si l'auteur réalise l'annotation, déclarer son rôle et les biais possibles. Aucune indépendance ne sera supposée.
- **Limites à maintenir :** absence de contour officiel et de calendrier d'exploitation, activité précise indéterminée, pas de validation terrain. Les désaccords de masques et RCID inconnus restent des limites des produits concernés ; on peut choisir des séries publiques mieux documentées sans attendre une réponse d'OCP ou d'un support.

L'étude peut livrer reproductibilité, sensibilité et corroboration entre capteurs sans preuves privées. La qualité scientifique de ces résultats doit être évaluée pour ce qu'ils mesurent ; elle n'implique aucune validation par OCP. Aucun contact, message ni nouveau compte n'est autorisé par ce document.

---

# Archive : passation de clôture avant le nouveau cadrage

**Le contenu suivant décrit l'ancien objectif de validation contemporaine. Ses demandes à OCP et à des tiers ne gouvernent plus la nouvelle étude étudiante.** Une copie intégrale de l'état antérieur est aussi conservée dans `research/2026-11-18-public-data/HUMAN_INPUTS_NEEDED_before.md`.

Site : **Benguerir OCP uniquement**. L'étude reste **exploratoire** : aucune annotation, aucune revue humaine, aucune confirmation OCP, aucune validation. Rien de ce qui suit n'a été envoyé, demandé ni simulé (aucun message, achat, compte, push ou PR).
Dernière mise à jour : 18 novembre 2026, mission « technical-closure » ([rapport](agent-history/20261118T034500Z-technical-closure/REPORT.md)).

## 1. Travail technique achevé (rien à demander à quelqu'un)

| Sujet | État vérifié |
|---|---|
| Règle des unités (majoritaire), paquet figé et identifié, réponses liées au paquet, images, dates, empreintes | fait (mission précédente), vérifié en clone vierge |
| Séparation d'une évaluation **historique** et de l'étude courante | défaut confirmé sur cas synthétique (la nouvelle exécution rapportait les groupes, fenêtres et tailles de sondage de **sa** trame pour des réponses liées à un ancien paquet), corrigé : l'ancienne évaluation garde ses unités, son éligibilité, ses tailles et son identifiant, et n'étaye jamais l'étude courante |
| Inventaire optique : qualité **mesurée par produit** (Sentinel-2 SCL, HLS S30 et L30 Fmask, Landsat C2 QA_PIXEL), 84 produits, recadrages QA et empreintes conservés, recalcul hors ligne | fait ; sources primaires NASA consultées (tableau des bits du Fmask lu en texte, plus de blocage documentaire) |
| Bornes de groupes stricts de réserve : catalogue **4**, possibles **2**, confirmés **1** (3 requis) | calculées et recalculables (`scripts/verify_optical_quality.py`) ; aucun seuil assoupli |
| Lanceur E2E : fin bornée même si Windows refuse l'arrêt, survivants et état du port rapportés, aucun processus de test oublié | corrigé et testé (14 tests déterministes) ; un vrai parcours E2E : 22/22, fin autonome |
| Dossier de revue du périmètre (aveugle au radar) et brouillon de demande à OCP | prêts, **non envoyés** |

## 2. Accès réellement manquants (techniques, sans acte humain d'évaluation)

- Aucun accès bloquant pour l'inventaire : les produits mesurés l'ont été avec des accès publics ou gratuits sans compte (Earth Search, jeton Earthdata déjà configuré pour LP DAAC, Planetary Computer avec jeton anonyme temporaire).
- Limite de portée : **seules** les archives consultées (Earth Search S2 et Landsat C2, CMR HLSS30 et HLSL30), la période du 9 juin au 23 octobre 2026 et l'emprise de l'étude. D'autres archives (imagerie commerciale, drones, observations du site) ne sont pas explorées : voir B.
- Aucun accès au détail des RCID des acquisitions GCOV (calibration d'environ 1 dB avant le 12 novembre 2026) : à demander au support ASF/NISAR (B).

## 3. Décisions du porteur du projet

1. Autoriser (ou non) la transmission du **paquet annotateur** (`cases/benguerir-surface-study/output/annotation/annotator_package.zip`, identifiant dans `PACKET_MANIFEST.json`) à une personne indépendante, et choisir cette personne. Rappel : un paquet fait de lots exploratoires ou de développement ne devient pas un lot de validation par sa simple annotation.
2. Décider si des produits **à 30 m** (HLS, Landsat) sont acceptables pour des unités de 60 m (2 × 2 pixels) : justification dans le protocole 1.3.1 ; l'emploi reste votre décision.
3. Trancher quel masque fait référence quand deux produits d'une même acquisition divergent (HLS Fmask contre Landsat QA_PIXEL, p. ex. le 16 octobre) : sans cette décision le groupe de la fenêtre 3–15 octobre reste « possible », non « confirmé » ; même tranchée en faveur de l'utilisabilité elle ne donne que 2 groupes sur 3.
4. Autoriser l'envoi du brouillon `cases/benguerir-surface-study/boundary/review_packet/REQUESTS_TO_OPERATOR.md` à OCP / UM6P, ou le modifier.

## 4. Éléments à obtenir de personnes extérieures (et pourquoi)

| Besoin | De qui | Pourquoi | Fichier de référence |
|---|---|---|---|
| Relecteur indépendant et aveugle (≥ 30 unités déterminées par classe, ≥ 3 groupes) | personne extérieure à l'équipe | seule voie vers une référence | `output/annotation/annotator/` |
| Imagerie ou observations **datées à ≤ 3,0 jours de deux acquisitions radar**, pour au moins **trois** fenêtres hors développement sans acquisition partagée (il en manque 2 au minimum selon la borne confirmée, 1 selon la borne possible) | OCP / UM6P ou fournisseur (sans achat sans accord) | constituer un lot strict de réserve | `optical_inventory/INVENTORY.md` |
| Contour autorisé ou confirmation écrite du contour | contact habilité OCP / UM6P | `operator_confirmed` | `boundary/review_packet/` |
| Revue du contour sur imagerie datée | relecteur indépendant | `remote_sensing_reviewed` | `boundary/review_packet/REVIEWER_PACKAGE.json` |
| Calendrier des opérations, pluie et arrosage aux dates radar | OCP | explications alternatives | `REQUESTS_TO_OPERATOR.md` |
| RCID des acquisitions GCOV | support ASF / NISAR | calibration | `docs/SURFACE_STUDY.md` |

## 5. Contrôles non rejoués ou à faire par une personne

- `npm ci` et un parcours Playwright dans un clone vierge ; test avec un lecteur d'écran.
- Le lanceur n'a pas été éprouvé sur un blocage réel d'un environnement restreint : son comportement avec arrêt refusé est vérifié par simulation déterministe et par un processus réel du lanceur dont l'arrêt est refusé.

## 6. Fichiers qu'un relecteur recevrait

- **Annotation** : le contenu de `annotator_package.zip` seulement. Jamais `analyst/`, ni `study.json`, ni une carte radar.
- **Périmètre** : les fichiers listés dans `boundary/review_packet/REVIEWER_PACKAGE.json` ; jamais de résultat radar ni de zone signalée.

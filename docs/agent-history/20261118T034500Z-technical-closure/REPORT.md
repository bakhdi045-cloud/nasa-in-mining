# Rapport de passation — clôture technique avant la collecte humaine (18 novembre 2026)

Site : **Benguerir OCP uniquement**. Livraison **locale** : aucun push, aucune PR, aucun message à un tiers, aucun achat ni compte créé. Le projet reste une **étude exploratoire non validée** : aucune annotation, aucune revue humaine, aucune confirmation OCP ; aucune validation scientifique n'est déclarée.

## 1. Demande et décisions

- Demande : exécuter [PROMPT_AGENT.md](../../audit/2026-11-18-readiness/PROMPT_AGENT.md) après lecture de [REVIEW.md](../../audit/2026-11-18-readiness/REVIEW.md) : (1) achever l'inventaire optique et en rendre les conclusions exactes, (2) garantir la fin du lanceur même si Windows refuse l'arrêt, (3) vérifier la séparation d'une évaluation historique et du run courant, puis tracer ([AGENTS.md](../../../AGENTS.md), [AGENT_HANDOFF.md](../../AGENT_HANDOFF.md)).
- Non rouvert : les 130 tests, les 703 sorties, les 104 couches radar, les 287 unités et les compteurs 84/72/28 confirmés par la revue. Seuils inchangés (3,0 j, 0,90 / 0,80, 3 groupes, 30 unités par classe). Ni OPERA, ni classification, volume, teneur, LOS ou danger.
- `NASA_SAR` non touché. `.vscode/` (non suivi, étranger à la mission) non touché et non commité. Aucun secret dans Git, les réponses ou les journaux (jeton Earthdata utilisé sans affichage ; jeton SAS anonyme de Planetary Computer gardé en mémoire, jamais écrit).

## 2. Dépôt et références Git

- Branche **`feature/technical-closure`** (locale, non poussée), créée à partir de `feature/independent-reference-readiness`. **SHA de départ : `fde51cd67c16f6f7f4fd04b87125ff9f02fbbe6f`** (HEAD reçu).
- Commits (du plus ancien au plus récent) : `8821cbf` fichiers d'équipe de la revue (aussi sur `feature/independent-reference-readiness`, qui pointe dessus) · `be7b2d2` protocole 1.3.0 (avant le nouveau calcul d'inventaire) · `731d6ac` protocole 1.3.1 (erratum) et sorties du premier calcul · `3b21899` inventaire par produit, recadrages QA, script de vérification, tests · `54f3c7a` lanceur, évaluation historique, texte de limite, contrat · `4052c5a` documentation, comparaisons, instantané de l'ancien run · `8652134` sortie publiée · le commit qui contient ce rapport suit (`git log -1 -- docs/agent-history/20261118T034500Z-technical-closure/REPORT.md`).
- Protocoles : 1.2.0 `e6cd4ff8…` (inchangé), 1.3.0 `006f6adf…`, 1.3.1 `c3172502…` (SHA-256 complets dans `checks.json`).

## 3. Calculs et identifiants

| Exécution | Code | Statut |
|---|---|---|
| `20261118T020728Z` | `8c254d2` | publiée précédemment ; conservée (commit `9e7ff34`, instantané `baseline/study_20261118T020728Z.json`) |
| **`20261118T035545Z`** | `4052c5a`, arbre propre (`code_dirty: false`) | **publiée** : `cases/benguerir-surface-study/output/` ; 703 sorties conformes au manifeste |
| `20261118T035801Z` | `4052c5a` | reproduction non publiée : 702/703 sorties identiques (le rapport HTML porte l'identifiant du run) |
| Inventaire optique run 1 (1.3.0) / run 2 et 3 (1.3.1) | scripts du dépôt | run 1 conservé (`comparison/inventory_run1_protocol_1_3_0/`), runs 2 et 3 : sorties versionnées dans `cases/benguerir-surface-study/optical_inventory/` |
| Paquet | — | **PK-61e8c6ff068319c9** (identité inchangée, gelé, 0 réponse, remis à personne) |

Pourquoi un nouveau run : le texte de limite publié affirmait « aucun lot strict constructible… au plus 1 groupe » et le contrat gagne `scope` / `packet_id` sur les lots. Contenu radar, fenêtres, conclusions et évidence : **identiques** (108/108 couches et rasters radar identiques). Les deux runs précédents du jour (`20261118T020728Z`, `…020950Z`) ne sont pas modifiés.

## 4. Ce qui a été fait

1. **Inventaire optique** ([INVENTORY.md](../../../cases/benguerir-surface-study/optical_inventory/INVENTORY.md), [protocole 1.3.1](../../../cases/benguerir-surface-study/protocol_v1.3.1.json)).
   - Sources primaires consultées le 18 novembre 2026 : tutoriel NASA HLS (« Quality Filtering », dernière modification indiquée 17 septembre 2024, sans identifiant de révision) et page des algorithmes HLS (mise à jour indiquée 10 avril 2026). Le tableau des bits du Fmask est lu en texte ; plus de blocage documentaire.
   - **84 produits mesurés** sur leur propre bande QA : Sentinel-2 SCL (29SPR et autres tuiles), HLS S30 et L30 Fmask (tuiles 29SPR et 29SNR), Landsat C2 QA_PIXEL (lu sur le produit, accès anonyme gratuit par Planetary Computer ; l'URI Earth Search est un stockage à la charge du demandeur, non utilisé). Recadrages QA (84 GeoTIFF, 1,7 Mo), SHA-256, CRS, transformations, fenêtres de lecture, instants UTC, fractions et **bits causes** conservés ; `scripts/verify_optical_quality.py` recalcule tout hors ligne.
   - Statuts distincts : accepté, rejeté (qualité), ne couvre pas la zone, inconnu (non lu / accès refusé / erreur de lecture). Un refus d'accès n'est pas un rejet de qualité (aucun refus rencontré ; une erreur 429 reprise avec attente). Chaque produit garde sa provenance ; le HLS L30 n'est plus présenté comme la mesure du QA_PIXEL Landsat. HLS S30 et Sentinel-2 L2A d'un même datatake restent **une** acquisition pour l'indépendance.
   - Politique écrite : nuage, voisinage (dilatation de 150 m), ombre, neige/glace, aérosol élevé, fill exclus ; eau et aérosol faible/moyen non exclus ; support à 30 m justifié (unité de 60 m = 2 × 2 pixels, pas de détail créé) et laissé à la décision du porteur du projet.
   - **Résultat** : groupes stricts de réserve catalogue **4**, possibles **2**, confirmés **1** (3 requis). Confirmé : fenêtre 29 juin–11 juillet (Landsat, acquisitions du 26 juin et du 12 juillet, HLS L30 et QA_PIXEL concordants). Possible : fenêtre 3–15 octobre, dont l'acquisition du 16 octobre donne un **désaccord** entre HLS L30 (aérosol élevé 16 % et voisinage de nuage 10 % sur le témoin) et QA_PIXEL (1–2 %). Sentinel-2 : 0 ; les paires du 9 et 24 juillet, du 7 septembre et du 2 octobre échouent à la qualité mesurée ; la fenêtre 28 août–9 septembre n'a physiquement aucune scène « après » à ≤ 3,0 j.
   - **Déficit exact** : 2 groupes manquants contre la borne confirmée, 1 même dans le cas le plus favorable. Conclusion délimitée : aucun lot strict à trois groupes n'est constitué, et il ne peut pas l'être **avec ces catalogues, cette période (9 juin–23 octobre 2026) et cette emprise**. Aucun nouveau lot ni paquet n'a été préparé (la condition « trois groupes admissibles » n'est pas remplie). L'inventaire 1.2.0 est conservé pour comparaison.
   - Corrigés : états inconnu/rejeté/accepté, intitulés « S2 » qui désignaient aussi Landsat, rapport généré contradictoire (« aucun bit interprété » ; « qualité Landsat non évaluée » avec six fractions).
2. **Lanceur** (`web/scripts/run_e2e.mjs`, `e2e_guard.mjs`). L'orchestration (`orchestrate`) rend la main dans un délai borné (attente de la sortie ou de la limite, arrêt tenté, grâce bornée, vérifications finales bornées) **sans dépendre de l'événement de sortie** de l'enfant. Un arrêt refusé, un survivant ou des vérifications qui dépassent leur borne donnent un code non nul (6 ou 8), un rapport final, la liste des PID possédés encore vivants et l'état du port (vérifié ou « unknown ») ; aucun nettoyage n'est revendiqué si un enfant survit ; seuls les processus lancés par le lanceur ou décrits par un enregistrement écrit **pendant cette exécution** sont arrêtés (aucun processus étranger). Le test du processus factice ne laisse plus rien vivant (minuterie interne, non référencé, nettoyage garanti). 14 tests déterministes et bornés, dont le **processus réel** `run_e2e.mjs` avec enfant persistant et arrêt refusé (code 6 en ≈ 1 s, rapport écrit).
3. **Évaluation historique** (`surface/packet.py`). Défaut **confirmé** sur cas synthétique : pour des réponses liées à un ancien paquet figé, une nouvelle exécution rapportait les groupes, fenêtres, tailles de trame et décalages de **sa** trame (2 groupes affichés comme 3, tailles 34 → 22), et comptait les réponses dans l'état courant (194 unités). Corrigé : l'évaluation historique garde ses unités, son éligibilité, ses tailles, sa graine et son identifiant (`scope: historical`, `packet_id` sur chaque lot, ancien paquet jamais `can_support_validation`) ; l'étude courante reste en attente et ne reçoit aucune preuve. Documenté dans `docs/SURFACE_STUDY.md` et DEC-38. Aucun fichier d'annotation synthétique n'entre dans le cas réel.

## 5. Vérifications réellement exécutées

Détail dans [checks.json](checks.json), journaux dans `logs/`, commandes dans [commands.log](commands.log).
Python 148 tests OK (dépôt, puis **clone vierge** de `8652134`) ; Vitest 22/22 ; contrat, typecheck, build : 0 ; `npm run test:launcher` 14/14 (aussi dans le clone) ; `npm run e2e` : 22/22, code 0, fin autonome, **deux fois** (76 s avant publication, 87 s après) ; `scripts/verify_optical_quality.py` OK (aussi dans le clone) ; `verify_run` du run publié : 0 problème ; reproduction 702/703.

## 6. Limites restantes

- **Aucune annotation, aucune revue humaine, aucune confirmation opérateur, aucune validation.**
- Bornes valables pour les catalogues, la période et l'emprise examinés ; rien sur d'autres archives, imagerie commerciale, drones ou observations de site.
- Le désaccord HLS Fmask / QA_PIXEL du 16 octobre n'est pas tranché (ni ne doit l'être par moi) : décision du porteur du projet ; même tranchée au mieux, 2 groupes sur 3.
- Support à 30 m pour des unités de 60 m : justifié, non décidé ; les images du paquet actuel viennent de Sentinel-2 à 20 m.
- Les protocoles 1.3.0 et 1.3.1 sont écrits après la revue et après avoir vu des résultats (1.3.1 après le premier calcul) : pas des préinscriptions. La date saisie dans 1.3.0 (03:50 Z) est postérieure à l'heure réelle de son commit (03:31 Z) : l'heure du commit fait foi (métadonnée locale).
- Le HLS L30 ne couvre pas la zone sur la tuile 29SNR et Landsat C2 sur la ligne 037 : ces produits sont « ne couvre pas la zone », ignorés pour l'acquisition (erratum 1.3.1, qui ne peut que relever la borne confirmée).
- Sur Windows, libuv place les enfants dans un objet de travail qui les tue à la sortie du lanceur : un survivant rapporté peut disparaître ensuite ; le rapport décrit l'état au moment de son écriture. Le lanceur n'a pas été éprouvé sur un vrai blocage d'environnement restreint (simulation déterministe et processus réel à arrêt refusé).
- Non rejoués : `npm ci` et Playwright dans le clone vierge (le clone partage le `.venv` du dépôt ; les tests du lanceur n'ont besoin que de Node) ; l'échec à 5 s du KPI du 18 novembre reste de cause indéterminée.
- Calibration provisoire des produits NISAR (résidu d'environ 1 dB avant le 12 novembre 2026) et contour OSM 2020 : inchangés.

## 7. Passation courte (voir [HUMAN_INPUTS_NEEDED.md](../../HUMAN_INPUTS_NEEDED.md))

Technique : achevé. Accès manquants : aucun pour ce qui précède. À fournir : par le **porteur du projet**, autorisation de transmettre le paquet et choix du relecteur, décision sur le 30 m et sur le masque de référence ; par un **relecteur indépendant**, les réponses d'annotation ; par **OCP / UM6P**, imagerie ou observations datées (≥ 3 fenêtres hors développement, ≤ 3,0 j), contour confirmé, calendrier d'opérations ; par le **support ASF/NISAR**, les RCID. Rien n'a été envoyé.

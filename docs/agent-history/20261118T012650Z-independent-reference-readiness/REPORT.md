# Rapport de passation — références indépendantes prêtes pour une collecte sûre (18 novembre 2026)

Site : **Benguerir OCP uniquement**. Livraison **locale** : aucun push, aucune PR, aucun message à un tiers. Le projet reste une **étude exploratoire non validée** : aucune annotation, aucune revue humaine, aucune confirmation OCP n'existe ni n'a été simulée.

## 1. Demande, périmètre, décisions

- Demande : exécuter [PROMPT_AGENT.md](../../audit/2026-11-18/PROMPT_AGENT.md) (revue [REVIEW.md](../../audit/2026-11-18/REVIEW.md), `evidence.json`, `checks.json`), base `fix/benguerir-validation-foundations` @ `e4a05bec41edb3cf52d225abbbe8acd940e16478`.
- Décisions du coordinateur appliquées : règle majoritaire conservée comme définition **nominale** des unités et écrite exactement partout ; aucune carte radar modifiée ; seuils inchangés (3,0 jours strict, 3 groupes, 30 unités/classe) ; ni OPERA, ni classification, ni volume, ni teneur, ni LOS, ni danger ; aucun achat ni compte payant ; jetons protégés (aucun secret dans Git ni dans les journaux).
- `NASA_SAR` non touché. `.vscode/` (non suivi, étranger à la mission) non touché et non commité. Fichiers d'équipe (audit du 18 novembre, README) conservés (`4c28a80`).

## 2. Dépôt et références Git

- Branche locale **`feature/independent-reference-readiness`** (non poussée). SHA de départ : `e4a05bec41edb3cf52d225abbbe8acd940e16478`.
- Commits (du plus ancien au plus récent) : `4c28a80` fichiers d'équipe · `cda6189` protocole 1.2.0 (avant tout recalcul et toute annotation) · `55afab4` règle majoritaire, paquet immuable, réponses liées · `ba8de37` inventaire optique · `5cc2d21` lanceur, interface, rapport, dossier de revue du périmètre · `8c254d2` publication avec reprise sur verrou Windows · `9e7ff34` sortie publiée, comparaison, documentation, journaux · le commit qui contient ce rapport suit (`git log -1 -- docs/agent-history/20261118T012650Z-independent-reference-readiness/REPORT.md`).
- **SHA du code du calcul publié : `8c254d2432359774b87e4aa80390146c4db7af04`** (`code_commit` du manifeste ; seuls les fichiers de données, de documentation et de test ont changé ensuite).

## 3. Calculs réels (identifiants)

| Exécution | Protocole / contrat | Code | Statut |
|---|---|---|---|
| `20261116T151130Z` | 1.1.0 / 3.1 | mission précédente | publiée précédemment, point de comparaison (instantané `baseline/study_20261116T151130Z.json`) |
| `20261118T020024Z` | 1.2.0 / 3.1 | `5cc2d21` | non publiée (recalcul et invariants) ; `logs/study_run_nopublish.log` |
| première publication (même jour, ~02:02Z) | 1.2.0 / 3.1 | `5cc2d21` | **échec** `PermissionError WinError 5` lors du remplacement du dossier ; journal `logs/study_run_publish.log`. J'ai restauré à la main l'ancienne sortie (`output.previous` → `output`) puis corrigé (`_replace_retry`, restauration si l'échange échoue) |
| **`20261118T020728Z`** | 1.2.0 / 3.1 | `8c254d2` | **publiée** : `cases/benguerir-surface-study/output/` ; `logs/study_run_publish_retry.log` |
| `20261118T020950Z` | 1.2.0 / 3.1 | `8c254d2` | non publiée, reproduction : 702/703 sorties identiques (le rapport HTML porte l'identifiant de l'exécution) ; `logs/reproducibility.log` |

Les dossiers `runs/` des exécutions non publiées ne sont plus présents (non versionnés) ; la preuve est dans les journaux et dans la comparaison. `20261118T010429Z` et `20261116T142048Z` dans `runs/` sont des recalculs antérieurs d'autres acteurs, non modifiés.

## 4. Ce qui a été fait, par priorité

1. **Règle majoritaire (priorité 1).** Texte exact dans le protocole [1.2.0](../../../cases/benguerir-surface-study/protocol_v1.2.0.json), le contrat, les consignes analyste, les métriques, le rapport et l'interface ; erratum sur « homogène ». Le code compte, par unité, les cellules valides et signalées et marque les unités **mixtes** et **partiellement observées** (côté analyste ; l'annotateur ne reçoit aucune catégorie). Mesure : sur 84 unités signalées, 72 mixtes et 28 partiellement observées (la clarté optique est comptée ; 14 `exploratory_reserve`, 14 `strict_development`). Cartes radar inchangées : 104/104 rasters et couches radar identiques à `20261116T151130Z`.
2. **Paquet figé (priorité 2).** `packet_id` PK-61e8c6ff068319c9 dérivé de tout le contenu, empreinte par unité, manifestes public et analyste séparés, réponses refusées si paquet, empreinte, scène, date ou image diffèrent, archive déterministe, copie gelée sous [`packets/PK-61e8c6ff068319c9/`](../../../cases/benguerir-surface-study/packets/PK-61e8c6ff068319c9/). Remise à personne ; 0 réponse. Les paquets précédents restent inutilisables (`131850Z` : strate lisible ; `151130Z` : jamais remis, remplacé).
3. **Inventaire optique (priorité 3).** [INVENTORY.md](../../../cases/benguerir-surface-study/optical_inventory/INVENTORY.md) : Sentinel-2 L2A, HLS S30/L30, Landsat C2 ; requêtes paginées, réponses brutes conservées ; cadre strict exact ; acquisitions physiques ; qualité locale recalculée. **Aucun lot strict de réserve constructible** avec les archives publiques (S2 : 0 groupe ; Landsat/HLS L30 : au plus 1 groupe, 30 m, Fmask non vérifié officiellement ; 3 requis). Rien n'a été assoupli.
4. **Périmètre (priorité 4).** [Dossier de revue](../../../cases/benguerir-surface-study/boundary/review_packet/) : `REVIEWER_PACKAGE.json` (ce qu'un relecteur recevrait, aveugle au radar) et `REQUESTS_TO_OPERATOR.md` (brouillon **non envoyé**). État du contour : `historical_map`.
5. **Lanceur Windows (priorité 5).** Sonde TCP du port (occupé/libre/inconnu), propriété par fichiers PID écrits par le serveur du test lui-même, commandes bornées et vérifiées, échec de terminaison = échec, codes 0/2/3/4/5/6/7 ; 6 tests de branches. E2E : 22/22, sortie autonome (code 0, 85 s), aucun processus résiduel.

## 5. Avant / après (`comparison/COMPARISON.md`)

Fenêtres avec référence suffisante 8 → 8 ; rapports, fractions et surfaces identiques ; 287 unités ; lots 155 / 132 / 0 ; preuve optique inchangée ; sorties 701 → 703 (116 identiques, 11 modifiées, 574 retirées et 576 ajoutées = images, manifestes et fichiers du paquet renommés par la nouvelle identité).

## 6. Vérifications réellement exécutées

Détail et codes dans [checks.json](checks.json) ; journaux dans `logs/`.
Python 130 tests OK (dans le dépôt, puis **dans un clone vierge** du SHA `9e7ff34` : 130 OK, manifeste 703/703 sans écart, paquet figé 287 unités sans écart) ; `npm run contract`, `typecheck`, `build`, `test:launcher` : 0 ; `npm test` : 22/22 au troisième essai (deux échecs corrigés et consignés : périmètre de Vitest, texte d'assertion) ; E2E 22/22 ; KPI mesuré (1,4 s au repos, 2,1–3,1 s cœurs saturés).

## 7. Limites restantes (à ne pas masquer)

- **Aucune annotation, aucune revue humaine, aucune confirmation opérateur.** Aucune métrique de précision n'existe ; il n'y a pas de validation.
- Lot strict de réserve non constructible ; « réserve » n'est pas un lot de test temporel.
- Fmask HLS : disposition des bits lue sur un miroir tiers ; l'installation d'un lecteur PDF pour lire le Guide HLS a été refusée par l'environnement et **non contournée**. Landsat C2 L2 sur AWS (à la charge du demandeur) non utilisé : métadonnées seulement.
- Unités partiellement observées : la définition inclut la clarté optique ; la variante entièrement homogène serait une analyse distincte, non faite.
- Identifiants d'unités opaques mais **dérivables** : pas un secret ; l'aveugle repose sur l'absence de la table analyste, pas sur le secret des identifiants.
- Lanceur : non exercé sur un vrai blocage d'environnement restreint ; échec du KPI à 5 s du 18 novembre non reproduit, cause indéterminée (marge bornée à 10 s).
- Clone vierge : l'environnement Python est partagé (`.venv` du dépôt) et `npm ci`/Vitest/Playwright n'ont pas été rejoués dans le clone.
- Calibration provisoire des produits NISAR (résidu d'environ 1 dB avant le 12 novembre 2026), contour OSM 2020 : inchangés.

## 8. Ce qu'il faut maintenant (voir [HUMAN_INPUTS_NEEDED.md](../../HUMAN_INPUTS_NEEDED.md))

Décisions du porteur du projet (transmission du paquet, produits 30 m, envoi de la demande OCP) ; relecteur indépendant ; imagerie datée à ≤ 3,0 jours pour trois fenêtres hors développement ; contour confirmé ; calendrier d'opérations. Rien n'a été envoyé.

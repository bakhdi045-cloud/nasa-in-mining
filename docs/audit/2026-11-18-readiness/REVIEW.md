# Réception de la mission « independent-reference-readiness »

Date : 18 novembre 2026. Site : **Benguerir OCP uniquement**.

La mission apporte des corrections vérifiables. L'étude reste exploratoire, sans annotation ni revue humaine. La conclusion « il ne reste que des preuves humaines » est prématurée : l'inventaire optique ne sépare pas correctement qualité inconnue et inadmissibilité, et la terminaison du lanceur n'est pas garantie lorsque l'arrêt de son enfant échoue.

Cette réception répond à la demande d'évaluer le travail de l'agent et de préparer sa prochaine mission. Elle ne modifie ni le traitement ni les résultats publiés. [Prochain prompt](PROMPT_AGENT.md), [contrôles](checks.json), [preuves recalculées](evidence.json), [script reproductible](verify_review.py).

## État Git et périmètre

- Branche vérifiée : `feature/independent-reference-readiness`.
- HEAD reçu : `fde51cd67c16f6f7f4fd04b87125ff9f02fbbe6f`.
- Calcul publié : `20261118T020728Z`, code `8c254d2432359774b87e4aa80390146c4db7af04`.
- Protocole 1.2.0 : `e6cd4ff859dc3bd8037dd4e0ce9bfebc022b1d915fc86b78afc155f26358c5ea`.
- Avant la revue : seul `.vscode/` était non suivi ; il est laissé intact.
- Travaux de cette revue : ce dossier et un lien de réception dans le README. Livrés localement, non commités ; `.git` est en lecture seule dans ce contexte. Aucun push, PR, message à un tiers, annotation, nouveau calcul scientifique ni publication.
- Le dépôt voisin `NASA_SAR` n'a pas été modifié. Les rapports historiques sont conservés.

Point de départ : [rapport de l'agent](../../agent-history/20261118T012650Z-independent-reference-readiness/REPORT.md) et [précédente revue](../2026-11-18/REVIEW.md).

## Résultats effectivement vérifiés

| Contrôle de cette réception | Résultat |
|---|---|
| Empreintes des entrées déclarées | 286/286 conformes |
| Empreintes des sorties déclarées | 703/703 conformes |
| Rasters et couches radar comparés au manifest de `20261116T151130Z` | 104/104 identiques |
| Fenêtres HH avec référence suffisante | 8 |
| Intégrité du paquet figé `PK-61e8c6ff068319c9` | aucune erreur, 287 unités |
| Recompte sur rasters des 84 unités signalées | 72 mixtes, 28 partiellement observées ; aucun écart avec le paquet |
| Python, relancé | 130 tests OK en 215 s |
| Vitest, relancé | 22 tests OK |
| Tests du lanceur, environnement restreint | 5/6 ; processus factice survivant, intervention nécessaire |
| Mêmes tests, hors restriction | 6/6, sortie autonome, code 0 |

L'égalité des fichiers est vérifiée par rapport au manifest historique conservé ; elle ne constitue pas un nouveau recalcul du run historique. Le run de reproduction `20261118T020950Z` (702/703, différence HTML) et les 22 parcours Playwright, le build, le typecheck et le clone vierge sont documentés par l'agent, **non rejoués dans cette réception**. Les contrôles d'empreintes ne prouvent ni l'exhaustivité du manifest ni une validation indépendante.

## 1. Inventaire optique : terminer les mesures avant de conclure à l'impossibilité

Constats vérifiables dans `scripts/inventory_optical_references.py` :

- Ligne 235 : seuls les produits Sentinel-2 L2A reçoivent initialement une qualité. Les HLS S30 n'ont ensuite aucune mesure locale : les **60 lignes HLS S30 de l'inventaire**, correspondant à 53 produits dans les fenêtres examinées, sont `not_assessed`.
- Lignes 238–284 : six Fmask HLS L30 sont lus et interprétés. La qualité obtenue est recopiée sur les produits Landsat C2 de la même acquisition avec le statut `ok`, alors que leur propre masque n'est pas lu. Cela doit être nommé comme un diagnostic HLS ou un indicateur indirect ; l'identité de l'acquisition ne rend pas identiques les masques et grilles des produits.
- Ligne 271 : le masque utilise effectivement les bits 1, 2 et 3 et exclut 255. La phrase « aucun bit de Fmask n'a donc été interprété » dans le rapport généré est fausse. Le même rapport affirme que la qualité Landsat n'a pas été évaluée puis présente six fractions mesurées.
- `report_optical_inventory.py` appelle « Paires S2 utilisables » un compteur qui inclut aussi les paires Landsat. Le nom interne `usable_nominal_sentinel2` est également utilisé pour toutes les familles.
- Les fractions HLS sont conservées, mais les recadrages Fmask et leurs empreintes ne figurent pas dans les preuves locales de cet inventaire. Il faut pouvoir reproduire les fractions sans relire une ressource distante susceptible de changer.

Les valeurs stockées établissent actuellement : zéro groupe nominal Sentinel-2 L2A retenu, un groupe Landsat/HLS L30 au diagnostic partiellement documenté. Elles donnent aussi **quatre groupes au maximum au catalogue, sans condition de qualité**, toutes familles confondues. Cette dernière valeur n'est pas une preuve de quatre groupes exploitables. Réciproquement, des produits non évalués ne prouvent pas leur inutilisabilité.

Conclusion autorisée : **aucun lot strict de réserve suffisant n'est constitué à ce jour**. Conclusion non démontrée : **aucun lot strict n'est constructible avec les archives publiques**. La recherche est limitée aux catalogues, période et emprise consignés. Il faut calculer séparément les groupes confirmés utilisables et les groupes encore possibles compte tenu des qualités inconnues, sans assouplir les critères ni compter deux distributions d'une même acquisition comme indépendantes.

### Source officielle qui lève le blocage documentaire Fmask

Consultée le 18 novembre 2026 : la section « Quality Filtering » du [tutoriel NASA HLS](https://github.com/nasa/HLS-Data-Resources/blob/main/r/HLS_Tutorial.Rmd) fournit le tableau en texte : bit 1 nuage, 2 voisinage de nuage/ombre, 3 ombre, 4 neige/glace, 5 eau, bits 6–7 aérosols, bit 0 réservé. Aucun lecteur PDF supplémentaire n'est nécessaire.

La [documentation officielle des algorithmes HLS](https://hls.gsfc.nasa.gov/algorithms/) décrit Fmask, la dilatation de 150 m, le rééchantillonnage et le traitement des aérosols. Elle justifie de ne pas assimiler automatiquement qualité HLS et qualité du produit source. La consultation confirme la signification des bits employés ; elle ne valide pas à elle seule le choix des exclusions, les fractions calculées ou l'admissibilité scientifique des images à 30 m.

## 2. Lanceur : l'échec d'arrêt laisse encore la commande attendre

Le nouveau contrôle TCP et les verdicts explicites sont utiles. Le défaut restant est visible dans `web/scripts/run_e2e.mjs` : la fonction de délai appelle `terminateOwned(child.pid)` et mémorise son échec, mais l'écriture du rapport final et `process.exit(...)` n'arrivent que dans `child.on("exit", ...)`. Si l'enfant ne se termine pas, il n'y a pas de sortie finale indépendante de cet événement.

Observation réelle, limitée à `npm run test:launcher` dans l'environnement restreint : le test de processus persistant échoue (`still alive ... status=1`), puis son enfant `setInterval` maintient la commande ouverte. Le test n'a pas de nettoyage garanti après l'assertion. Le journal finit à 183 s seulement après intervention. Il ne faut pas qualifier ce résultat de fermeture autonome.

La filiation et la commande du seul processus factice ont été vérifiées avant son arrêt hors restriction : enfant PID 38904, parent 21340, exécution du test courant. Les autres processus n'ont pas été visés. Le même jeu de six tests, relancé hors restriction, passe en environ 2 s. Cela distingue bien un cas normal réussi d'une branche d'échec non maîtrisée.

À corriger : délai global indépendant de la sortie de l'enfant, rapport d'échec final même si le nettoyage échoue, indication explicite des processus survivants et propriété démontrée avant tout arrêt. Prévoir un test déterministe du lanceur complet avec arrêt refusé ; un simple test de `verdict` n'exerce pas cette orchestration. Les tests eux-mêmes doivent rendre la main sans intervention, même si l'environnement interdit l'arrêt de leur enfant.

## 3. Ancien paquet : point à vérifier avant import de réponses

**Risque identifié par lecture de code, non reproduit avec un lot suffisant.** Dans `surface/packet.py`, les réponses d'un paquet historique sont correctement résolues vers ses unités (`eval_units`, ligne 400). Cependant, l'éligibilité, les tailles de bases de sondage et les liens de géométrie restent ceux du paquet courant (lignes 404–446). Le chemin de référence fourni à `to_reference_evidence` reste `annotation/annotator/units.geojson`, produit courant.

Le test existant autorise volontairement un ancien paquet figé quand les dates optiques changent, mais ne vérifie pas la séparation d'une évaluation historique suffisante et de l'étude courante. Ajouter un cas synthétique portant sur cette séparation, puis corriger seulement si nécessaire. Aucune annotation réelle n'existe actuellement : aucune fausse validation publiée n'a été observée.

## Erratum de ma précédente revue

Le chiffre « zéro unité partiellement observée » dans `docs/audit/2026-11-18/` était incorrect. Mon script utilisait `flags != src.nodata` alors que le GeoTIFF déclare `nodata=None` et encode la non-observabilité par la catégorie **255**. Il comptait donc cette catégorie comme valide, et même comme signalée avec `flags != 0`.

Le nouveau contrôle utilise `codes != 255`, les catégories signalées 1/2 et les SCL des scènes exactes de chaque unité. Résultat : **28 unités partiellement observées**, 14 dans chaque lot non vide ; 72 unités mixtes, sur 84 signalées. Les compteurs de l'agent sont corrects. L'ancien rapport est conservé pour l'historique ; son chiffre zéro est remplacé par cet erratum, pas par une modification des données de l'étude.

## Décision de passation

Prochaine mission : clore l'inventaire technique et la branche d'échec du lanceur, vérifier la séparation des paquets historiques, puis produire une demande humaine limitée aux besoins réellement restants. Il n'est pas justifié de refaire l'architecture ou d'ajuster les seuils pour obtenir trois groupes.

Les vrais besoins humains demeurent : réponses d'un relecteur indépendant, revue du périmètre, confirmation opérateur pour un contour qualifié `operator_confirmed`, et éventuellement observations/imagerie supplémentaires si l'inventaire corrigé reste insuffisant. Un paquet composé uniquement de lots exploratoires ou de développement ne devient pas un lot de validation par sa simple annotation. Le contour demeure `historical_map`, les produits GCOV provisoires, et la réserve n'est pas un holdout temporel prospectif.

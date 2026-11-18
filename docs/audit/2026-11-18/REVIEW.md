# Réception de la correction des fondations — 18 novembre 2026

**Décision : conserver la réalisation et passer à la préparation des références indépendantes, après deux corrections ciblées du paquet d'annotation.** Le recalcul et les corrections principales sont confirmés. L'étude reste exploratoire ; aucun contour récent relu ni aucune annotation humaine n'existe.

Cette revue répond à la passation transmise par le propriétaire. Elle examine le dépôt et réexécute les contrôles ; elle ne réalise pas une validation humaine ou une confirmation OCP. Site : Benguerir OCP uniquement.

## Traçabilité retrouvée

- Branche locale : `fix/benguerir-validation-foundations`, HEAD `e4a05bec41edb3cf52d225abbbe8acd940e16478`.
- Neuf commits depuis `b5a6386d0dc9a18bf5f3ad9cabb8272999eba401`, dont `e2de34d` conserve les fichiers de notre revue précédente. Aucun fichier de `src/` n'a changé depuis le code du calcul publié, `3f83a4ae2643a6b9f26c5718cfe29af2fc9127a1`.
- La passation annoncée existe : [REPORT.md](../../agent-history/20261116T145009Z-validation-foundations/REPORT.md), [checks.json](../../agent-history/20261116T145009Z-validation-foundations/checks.json), journaux et comparaison avant/après. Elle explicite utilement les essais non réalisés et les limitations du clone. Le lecteur peut reprendre sans la conversation de l'agent.
- Publication locale étudiée : `20261116T151130Z`, protocole 1.1.0, contrat 3.1. Les résultats historiques `cases/benguerir/output/` restent inchangés depuis `b5a6386`.
- `.vscode/` était déjà non suivi au début de cette revue et reste intact. Aucun push, PR ou contact externe n'a été effectué par cette revue. La déclaration de l'agent « local seulement » n'a pas été réauditée sur le serveur distant.

## Bilan des corrections demandées

| Point précédent | Réception |
|---|---|
| R1 identifiants révélant les strates | Corrigé pour les fuites littérales vérifiées : identifiants opaques, ordre mélangé, dossier analyste séparé, archive présente et cohérente avec ses fichiers. Il reste à lier les réponses à une version immuable du paquet |
| R2 calibration et mélange des références | Zéro unité témoin échantillonnée ne touche la calibration, marge de 20 m incluse ; zéro site dupliqué dans un lot. Lots et scènes partagées séparés. Réserve stricte vide, sans promotion abusive actuelle |
| R3 référence temporelle | Les huit références HH suffisantes n'ont aucune acquisition partagée avec la cible ni entre leurs paires ; méthodes précédentes conservées sous un nom distinct |
| R4 groupes non évaluables et booléen `"false"` | Corrections dans le code et tests de régression présents ; le statut reste en attente sans annotations |
| R5 support natif | Contre-exemple de deux sous-pixels communs sur quatre désormais non observable. Les 16 rasters delta et les 36 rasters qualité sont identiques à la publication 1.0.0 |
| R6 protocole et fermeture E2E | Erratum et amendement correctement distingués d'un pré-enregistrement. Fermeture normale confirmée avec les droits Windows nécessaires ; comportement sous restrictions encore à corriger |

Les 287 unités ne constituent pas trois lots remplis : **155 unités exploratoires de réserve + 132 unités strictes de développement + un lot strict de réserve vide**. C'est conforme aux fichiers ; cette distinction doit rester visible lors de l'organisation de l'annotation.

## Contrôles refaits pendant cette revue

| Contrôle | Résultat observé |
|---|---|
| Python | 122 tests réussis, sortie 0, 107,226 s |
| Vitest | 22 tests réussis, sortie 0 |
| Construction TypeScript/Vite | Réussie, sortie 0 |
| Manifest publié | 286/286 entrées déclarées et 701/701 sorties déclarées correspondent aux empreintes locales |
| Nouveau recalcul réel, sans publication | `20261118T010429Z`, terminé : 18 fenêtres, 16 calculées ; 700/701 sorties identiques |
| Différence de reproduction | Seulement `report/report.html` après changement de run ID. Dans `study.json`, hors manifeste : `run_id` et l'empreinte du rapport changent |
| E2E en environnement restreint | 21 parcours réussis, un échec de délai sur le KPI du cas historique FR bureau. Fermeture bloquée malgré la limite 180 s ; intervention ciblée nécessaire à 250 s, sortie 4 |
| E2E rejoué avec accès aux processus Windows, sans calcul concurrent | 22/22 réussis, sortie 0, fermeture autonome en 84 s, zéro serveur résiduel déclaré |

Le second essai ne gomme pas le premier. L'échec du KPI n'est pas reproduit ; la cause exacte du délai n'est pas établie, plusieurs conditions ayant changé entre essais. Le test en environnement restreint prouve une limite du lanceur, détaillée ci-dessous. Pas de nouvelle installation complète dans un clone ni de test avec lecteur d'écran pendant cette revue.

Preuves : [evidence.json](evidence.json), [checks.json](checks.json), [reproduce_review.py](reproduce_review.py). Le contrôle d'empreintes concerne les fichiers déclarés ; il ne prouve pas l'exhaustivité du manifest ni une validation indépendante.

## Résultats scientifiques confirmés

- Huit fenêtres HH conservent un signalement, contre treize auparavant. Les cinq fenêtres descendantes deviennent `insufficient_baseline` ; elles gardent leur delta descriptif.
- Rapport de fractions signalées mine/témoin : **1,286 à 2,028**, médiane **1,581** ; borne basse de l'intervalle supérieure à 1 dans **3/8 fenêtres**. Ces intervalles restent conditionnels au protocole.
- La correction du support natif ne modifie pas les rasters delta/qualité publiés ; elle corrige un risque de calcul sur d'autres données.
- Le lot strict de réserve contient zéro fenêtre, zéro unité et zéro groupe. Augmenter le nombre d'annotations sur les deux lots existants ne résout pas ce manque de références admissibles.
- Z1 et les zones retenues restent des pistes issues des résultats. Un appui optique sur les fenêtres de développement n'est pas une évaluation de réserve ni une preuve d'excavation.

## Deux points à corriger avant la collecte humaine

### F1 — Définition « homogène » incompatible avec l'échantillon réel

Le protocole 1.1.0, `references.py`, `packet.py` et le contrat publié présentent des unités entièrement observées et homogènes, sans mélange de cellules signalées/non signalées. Le code `references.frame` garde pourtant la règle antérieure : au moins 5/9 cellules valides, dont au moins la moitié signalée. Une unité de cinq cellules valides dont trois signalées est acceptée par un contre-exemple synthétique.

Sur les **84 unités signalées publiées**, **72 sont mixtes**, avec cinq à huit cellules signalées sur neuf. Elles sont toutes entièrement observées dans ce paquet réel ; la possibilité d'unités partiellement observées est ici un défaut latent. Ces constats n'invalident pas les cartes radar. Ils changent ce que mesurera la future évaluation de blocs de 60 m.

**Décision pour la suite : conserver la règle majoritaire existante comme définition nominale, l'écrire exactement et supprimer les affirmations d'homogénéité totale.** Versionner cette clarification du protocole avant annotation, publier pour chaque unité analyste ses nombres de cellules valides/signalées, distinguer les unités partiellement observées et garder les métriques limitées à cet univers. Ne pas durcir après coup la règle pour obtenir de meilleurs scores ; une variante entièrement homogène serait une analyse distincte.

### F2 — Les réponses ne sont pas liées à un paquet immuable

`references.opaque_ids` calcule l'identifiant à partir de `lot:groupe:strate:ligne_colonne`. Les groupes sont nommés G1, G2, etc. Le nom de fenêtre et les dates/images optiques ne participent pas à l'identité ; l'import d'annotations ne demande ni identifiant de paquet ni empreinte du manifest de livraison.

Un contre-exemple modifie la fenêtre et les dates d'une unité tout en gardant son identifiant public. Si un prochain calcul réattribue une unité à d'autres images tout en conservant lot/groupe/strate/position, d'anciennes réponses pourraient être acceptées pour de nouvelles images. **Aucune contamination de ce type n'est observée aujourd'hui : il n'y a aucune annotation.** L'ajout d'imagerie rend toutefois ce point nécessaire avant collecte.

Décision : créer une version immuable du paquet et un manifest de contenu (unités, géométries, scènes/dates, images, protocole, plan de tirage et empreintes). Exiger son identité dans les réponses, comparer avant import et refuser tout décalage. Les identifiants restent opaques pour l'annotateur. Documenter également que la clé actuelle dérive d'une graine présente dans la configuration publique : l'opacité ne constitue pas un secret cryptographique.

## Robustesse logicielle restante

Le lanceur `web/scripts/run_e2e.mjs` traite une sortie vide de `Get-NetTCPConnection`/`Get-CimInstance` comme une absence de serveur, sans vérifier les erreurs ; `killTree` ignore aussi le résultat de `taskkill`. Dans l'environnement restreint de cette revue, l'inspection renvoie « Accès refusé » et le délai de 180 s n'a pas suffi à terminer le processus. Le code doit distinguer **inconnu/accès refusé**, **port libre** et **port occupé**, et ne pas annoncer une garantie de fermeture lorsque son moyen de terminaison échoue.

Cette limite n'invalide pas les résultats du calcul. Corriger les états d'erreur et tester les branches « permission refusée », « processus qui ne termine pas », « port étranger ». L'identité d'un processus appartenant au test doit reposer sur la filiation/PID réellement lancé, pas seulement sur une expression régulière de commande. Le journal doit conserver tous les essais, sans présenter une reprise réussie comme l'absence de premier échec.

## Prochaine étape retenue

Pas de reconstruction générale ni de nouveaux indicateurs miniers. La mission suivante comprend les deux corrections de collecte, puis un **audit de faisabilité des références optiques et du périmètre** : inventaire exhaustif des scènes candidates, datation exacte, couverture locale et qualité, séparation du développement, plan d'annotation réaliste et dossier humain précis.

La table `optical_needs.md` démontre les manques de la sélection actuelle, pas l'absence de toute observation possible dans les catalogues. Vérifier d'abord Sentinel-2 et ses données natives utiles ; explorer Landsat/HLS uniquement si cela apporte des acquisitions distinctes admissibles. HLS harmonise des observations Landsat et Sentinel-2 à 30 m : une version HLS d'une scène Sentinel-2 déjà utilisée ne devient pas une preuve indépendante. Une revisite globale annoncée n'assure ni image locale sans nuages ni trois groupes admissibles. Sources officielles consultées : [NASA HLS](https://hls.gsfc.nasa.gov/), [USGS Landsat Collection 2](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-reflectance).

La revue humaine du périmètre peut être préparée en parallèle de cet inventaire ; elle ne dépend pas d'un nombre de groupes optiques. Si les données ne suffisent pas, produire un constat traçable et les observations datées à obtenir, sans relâcher les seuils pour afficher « validé ».

## Livraison de cette revue

Le [prompt suivant](PROMPT_AGENT.md) est prêt à transmettre. Cette revue n'a changé ni le pipeline ni le résultat publié : seulement ce dossier d'audit et son lien dans le README. Les logs et `checks.json` consignent les commandes, le recalcul, la première intervention E2E et la reprise réussie. Aucun commit ni push de cette revue ; fichiers livrés localement. Aucun paquet n'a été envoyé à un annotateur ou à un tiers.

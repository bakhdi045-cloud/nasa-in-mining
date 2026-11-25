# Frises de dates à la place des sélecteurs de dates

**Mission (25 novembre 2026, 11:09Z)** : repérer les sélecteurs de dates dans chaque vue et les remplacer par une frise. La frise doit se parcourir à la souris, au clavier ou en lecture automatique. Vérifier que la carte, sa légende et ses mesures suivent la date affichée. Livraison locale : rien n’est poussé.

## Sélecteurs repérés et remplacés

| Vue | Ancien sélecteur | Frise | Ce qui suit la date |
|---|---|---|---|
| Étude NISAR `/` | liste « Fenêtre », groupée par orbite | 2 séries (montante, descendante) de fenêtres [avant, après] ; fenêtres rejetées en pointillés ocre | couche MapLibre, dates de la légende, surface signalée, ligne du tableau, URL `?pair=` |
| Cas v2 `/?view=case` | liste « Paire affichée » | 2 séries (une par orbite) ; paires écartées grisées et sautées | couche MapLibre, légende, indicateurs (surface sous le seuil…), URL |
| Pilote 2025 `/pilot` (couche « Variation à une date ») | liste « Date UTC » | 14 passages ; dates de référence (ocre) et du test de persistance (bleu‑vert) | couche MapLibre, légende, **nouveau** bloc « Mesures du jour » (médianes par zone, pluie) et ligne surlignée de la série |
| Images optiques `/optique` | liste « Période » | 3 séries : étés consécutifs, écart de 7 ans, écart de 4 ans | images avant/après, légende, surfaces mesurées, fichiers |
| Atlas `/historique/` | liste « Période » (étés et comparaison) | 6 étés et un bouton « Comparaison 2020–2025 » | image, titre, légende, dates de l’été, tableau des zones, GeoTIFF |

- **Composant commun** [DateTimeline.tsx](../../../web/src/components/DateTimeline.tsx). L’atlas reçoit le même comportement en JavaScript sans framework, dans [atlas_zoom.js](../../../cases/benguerir-opera-history/atlas_zoom.js).
- **Souris** : clic sur un repère ; les repères écartés ne sont pas sélectionnables.
- **Clavier** : la frise est un seul contrôle ARIA `slider`.
  - ← → : date précédente ou suivante.
  - ↑ ↓ : série voisine, à la date la plus proche.
  - Début et Fin : première et dernière date ; Page préc./suiv. : trois pas.
  - Espace : lance ou arrête la lecture automatique.
- **Lecture automatique** : un pas toutes les 2 s (2,2 s dans l’atlas), arrêt à la dernière date, reprise depuis le début si on la relance en fin de série.
  - Toute action manuelle met la lecture en pause, de même que le passage de l’onglet en arrière‑plan.
  - L’annonce vocale de la date est coupée pendant la lecture.
- **Atlas** : changer d’été conserve désormais la carte choisie (persistance, qualité). Auparavant, le code archivé revenait à « Variation » à chaque changement d’été.
  - La liste d’origine reste dans la page, masquée : elle demeure la source de vérité du code archivé, qui n’a pas été modifié.
- **Témoin de la carte** : les cartes MapLibre exposent la couche réellement chargée (`data-result`, `data-basemap`). Les tests vérifient donc la carte elle‑même, pas seulement l’état de l’interface.

## Non modifié, volontairement

- **Comparateur optique autonome** `/historique/optique/index.html` : il garde sa liste « Période ». C’est une sortie publiée, scellée par l’empreinte SHA‑256 du manifeste de l’exécution optique ; la modifier casserait la vérification d’intégrité. Dans l’application, la vue `/optique` le remplace.
- **Atlas scientifique archivé** (`output/index.html`) : inchangé. Seul le script d’interface injecté évolue.
- **Fichiers de l’autre agent** : le lien du printemps dans `render_opera_viewer.py`, `README.md` et le test du printemps dans `portfolio.spec.ts` ne sont pas commités par cette mission.
  - Dans `portfolio.spec.ts`, seule ma ligne (Période → frise) est commitée.
  - `atlas-interactif.html` est commité sans le lien du printemps, qui reste dans l’arbre de travail.

## Vérifications

Voir [checks.json](checks.json) et [commands.log](commands.log).

- **Vitest 28/28**, dont 5 nouveaux tests ([timeline.test.tsx](../../../web/src/test/timeline.test.tsx)) : clavier, dates écartées, changement de série, clic, lecture automatique, pause.
- **E2E 22/22**, avec fin autonome et port libéré, dont 5 nouveaux parcours ([frise.spec.ts](../../../web/e2e/frise.spec.ts)), un par vue.
  - Chaque vue est pilotée à la souris, au clavier et en lecture automatique.
  - À chaque pas, le test vérifie la couche chargée par la carte, la légende et les mesures, recalculées depuis les fichiers publiés.
  - Un audit axe est limité à la frise.
  - Les tests existants ont été adaptés : atlas, optique, pilote, étude, cas v2, portfolio, robustesse.
- **Accessibilité** : un premier passage a échoué sur `nested-interactive`, car les repères étaient des boutons à l’intérieur du slider. Ils sont devenus des repères non interactifs, avec un clic délégué à la frise.
- **Intégrité** : atlas 81/81, pilote 43/43, optique 49/49 sorties identiques à leurs manifestes ; vérificateur de robustesse OK.
- **Captures** : [étude](captures/etude-nisar.png), [cas v2](captures/cas-v2.png), [pilote](captures/pilote.png), [optique](captures/optique.png), [atlas](captures/atlas.png).

## Limites

- La lecture automatique avance à pas fixe ; elle n’attend pas que l’image de la carte soit décodée. Sur une machine lente, la couche peut s’afficher avec un léger retard sur la date annoncée. La légende et les mesures, elles, changent en même temps que la date.
- Dans le pilote, la frise n’apparaît que pour la couche « Variation à une date », comme l’ancien sélecteur : les autres couches ne dépendent pas d’une date unique.
- La suite Python complète n’a pas été relancée : aucun code Python n’a changé.

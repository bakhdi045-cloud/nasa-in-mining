# Outil de suivi des travaux pour la planification minière à long terme

**Demande (28 novembre 2026).** Intégrer le suivi des surfaces à l'application pour les ingénieurs de planification minière à long terme. L'outil doit donner une vue globale des travaux sur le site et ajouter toutes les cartes d'évolution ainsi que des courbes de suivi. La navigation doit être simple et concrète. Livraison locale : rien n'est poussé.

## Ce qui change pour l'utilisateur

- **L'application s'ouvre sur l'outil** « Suivi des travaux miniers à Benguerir » (`/`).
  - L'étude NISAR passe à `/etude`.
  - Les anciennes adresses (`/?pair=…`, `/?view=case`, `/?lang=…`) ouvrent toujours l'étude, et `/suivi` reste valable.
- **Navigation à deux niveaux.**
  - Un bouton principal « Suivi des travaux ».
  - Une seconde ligne, plus discrète, « Études et données » : vue d'ensemble, étude NISAR, pilote, cartes radar, images optiques, volumes.
- **Quatre onglets**, accessibles au clavier (flèches, Début, Fin). L'onglet et la carte affichés restent dans l'adresse, pour partager un lien.
  1. **Vue générale.** Quatre indicateurs, pour le dernier été :
     - surface exploitée cumulée ;
     - rythme moyen d'ouverture ;
     - surface de résidus et sa tendance ;
     - part de l'empreinte couverte de résidus.

     S'y ajoutent la carte d'avancement 2018–2025 (cliquable vers les cartes), la courbe de l'empreinte avec sa tendance linéaire et l'histogramme des ouvertures annuelles.
  2. **Cartes d'évolution.** Cinq cartes au choix :
     - état du site par été ;
     - changements de l'année, une case par type avec sa surface ;
     - année d'ouverture de chaque secteur ;
     - année d'apparition des résidus ;
     - comparaison de deux étés au rideau.

     Elles s'accompagnent d'une frise des étés (souris, clavier, lecture automatique), d'un agrandissement à 100, 200 ou 300 %, et d'une légende avec les mesures de l'été affiché.
  3. **Courbes de suivi** :
     - empreinte cumulée et tendance ;
     - surfaces ouvertes pour la première fois ;
     - surfaces par type, avec moyenne sur 3 ans des résidus ;
     - changements entre étés consécutifs ;
     - part de l'empreinte couverte de résidus.

     Chaque courbe a une note de lecture.
  4. **Données et méthode** : tableaux des surfaces et des changements, fiabilité du modèle, méthode, limites, et tous les fichiers GeoTIFF, CSV et GeoJSON à charger dans un SIG.

## Cartes d'évolution (calculées)

- **Amendement 1.0.2**, commité avant le calcul (`8be1b01`, puis couleurs `4e8073b`, `f4a75f3`, `41a0b6a`) : [amendement-1.0.2.json](../../../cases/benguerir-suivi-surfaces/amendement-1.0.2.json).
- **Script** : [render_suivi_evolution.py](../../../scripts/render_suivi_evolution.py), dans `cases/benguerir-suivi-surfaces/output/evolution/`. Ses 63 fichiers sont dérivés des cartes de classes publiées (`20261128T132411882248Z`), sans nouvel apprentissage. Ils ont leur propre manifeste, qui cite les cartes sources par SHA‑256.
- **Contrôle de cohérence intégré au script** : la carte d'année d'ouverture redonne exactement les surfaces publiées. On retrouve l'empreinte initiale de 4 628,7 ha et, pour chaque année, la nouvelle surface exploitée.
- **Couleurs** : une couleur par grandeur, identique dans les courbes et sur les cartes de changements. Exploitée et ouverture en bleu, résidus et mise en résidus en orange, surface lisse et nivellement en bleu‑vert, installations en violet. La palette du skill dataviz est validée par graphique en thème clair et sombre ; les combinaisons à quatre teintes chaudes avaient échoué. La rampe des années est en bleus, lisible sur le sol ocre.
- **Surfaces des changements entre étés consécutifs (ha)** :

| Intervalle | Ouverture | Mise en résidus | Nivellement | Retour hors exploitation | Installations nouvelles |
|---|---:|---:|---:|---:|---:|
| 2018 → 2019 | 426 | 246 | 305 | 88 | 321 |
| 2019 → 2020 | 55 | 293 | 156 | 559 | 667 |
| 2020 → 2021 | 623 | 128 | 326 | 11 | 281 |
| 2021 → 2022 | 92 | 149 | 626 | 288 | 358 |
| 2022 → 2023 | 187 | 609 | 293 | 178 | 363 |
| 2023 → 2024 | 336 | 572 | 189 | 63 | 858 |
| 2024 → 2025 | 161 | 271 | 282 | 159 | 443 |

« Retour » et « installations nouvelles » sont les types les plus exposés aux erreurs de classement (classe « installations » : F1 0,48). Ils sont masqués par défaut sur la carte.

## Vérifications

Voir [checks.json](checks.json) et [commands.log](commands.log).

- **Vitest 41/41.** Six tests de l'outil couvrent les formats, la vue générale, les onglets au clavier, l'URL, les changements, le rideau, l'échec de chargement, la tendance et la moyenne glissante. Un test de l'application a été déplacé sur `/etude`.
- **E2E 26/26**, avec fin autonome et port libre. Trois parcours [suivi.spec.ts](../../../web/e2e/suivi.spec.ts) :
  - accueil, indicateurs recalculés depuis les fichiers publiés, onglets au clavier, anciennes adresses ;
  - chaque couche de carte confrontée aux fichiers, frise à la souris, au clavier et en lecture automatique, rideau au clavier, agrandissement ;
  - courbes, tableaux, téléchargements, navigation vers les études.
  - Contrôle axe sans violation grave dans les trois parcours.
- **Deux défauts corrigés en cours de route.**
  - L'adresse partagée n'incluait l'été que s'il avait été choisi ; elle porte désormais toujours l'été affiché.
  - Un test supposait l'été de droite du rideau.
- **Python `tests.test_resultats`** : 7/7. Typecheck et build OK.
- **Captures** : [vue générale](captures/vue-generale.png), [année d'ouverture](captures/annee-ouverture.png), [comparaison](captures/comparer.png), [courbes](captures/courbes.png).

## Limites

- **Cartes provisoires** : les étiquettes d'apprentissage sont celles de l'agent. Une relecture par l'équipe et un nouveau calcul (`run_suivi_surfaces.py --publish`, puis `render_suivi_evolution.py`) sont nécessaires avant un usage en planification.
- **Pas de surfaces corrigées** des erreurs de classement, faute d'échantillon de référence indépendant.
- **Bruit annuel des résidus** (2020 ; 2022 observé à 89 %) : la moyenne sur 3 ans est proposée pour lire la tendance.
- **Tendance linéaire** : elle décrit 2018–2025 et n'est pas une prévision.
- **Hors de portée de ces cartes** : volumes, tonnages et réserves.

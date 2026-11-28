# Onglet « Secteurs à reconnaître » : choisir cinq secteurs pour une campagne de reconnaissance des verses

**Demande (28 novembre 2026).** Développer, exécuter et tester un nouvel onglet de l'outil « Suivi des travaux miniers à Benguerir ». Il doit proposer cinq secteurs à examiner, en documentant à la fois des dépôts anciens persistants, des extensions récentes et des transitions difficiles. La méthode est comparée à deux références (la plus grande surface de verses, le hasard), avec un test rétrospectif. Scénario étudiant sur données publiques. Livraison locale : rien n'est poussé.

## Point de départ

- **Dépôt** : branche `feature/robustesse-benguerir`, SHA de départ `66faa23`.
- **Modifications étrangères laissées intactes** : README (paragraphe du printemps 2023), `atlas-interactif.html`, `render_opera_viewer.py`, `portfolio.spec.ts`, `.vscode/`, dossiers non suivis du printemps.
- **Calcul de classes utilisé** : la version publiée `20261128T190229003129Z` (amendements 1.0.5 et 1.0.6 ; étiquettes agent-3), plus récente que la référence `20261128T163659827801Z`.
- **Différences entre ces deux calculs sur 2018–2025**, mesurées avant l'usage ([logs/difference-calculs.log](logs/difference-calculs.log)) :
  - accord pixel à pixel de 94,7 à 95,6 % ;
  - indice de Jaccard de la classe « verses » de 0,84 à 0,91 ;
  - la version publiée classe de 0,5 à 9 % de verses en plus.
- **Raisons de ce choix** : la version publiée est celle que l'application affiche, et l'onglet doit rester cohérent avec les autres. La référence sert d'analyse de sensibilité.
- **Rôle de 2015–2017** : historique indicatif seulement (autre catalogue, raccord 2018 signalé, surface lisse masquée).

## Protocole gelé avant le classement

[protocole.json](../../../cases/benguerir-secteurs-reconnaissance/protocole.json), version 1.0.0, commité avant toute exécution (`c7ad1aa`). Il est présenté comme le **gel des règles d'un essai rétrospectif**, puisque la série avait déjà été explorée.

| Élément | Décision |
|---|---|
| Grille | Pas de 500 m (50 pixels), alignée sur le raster des classes. Origine au coin nord-ouest (x 602 280, y 3 579 580, EPSG:32629). Identifiant stable `S500-L{ligne}-C{colonne}`. |
| Surfaces de chaque maille | Surface totale, surface dans le domaine, surface observable par été. |
| Données manquantes | Un pixel est observé s'il est dans le domaine et a une classe non nulle. Un pixel‑été non observé ne compte ni comme changement ni comme stabilité ; les transitions ne portent que sur les pixels observés aux deux dates. |
| Éligibilité | Au moins 12,5 ha dans le domaine ; au moins 6 étés sur 8 observés à 80 % ou plus, dont les deux derniers ; au moins 1 ha de verses lors d'au moins un été. La première règle non satisfaite est enregistrée en clair. |
| **P** — dépôt ancien persistant | Au moins 5 ha de pixels classés verses en 2018 et lors d'au moins 80 % des étés observés suivants (au moins 5 étés observés). |
| **E** — extension récente | Au moins 2 ha de pixels classés verses pour la première fois en 2023 ou 2024, encore classés verses en 2025, et observés hors verses au moins deux étés avant leur apparition. |
| **T** — transition difficile | Au moins 2 ha de pixels qui passent au moins trois fois entre « verses » et « autre classe » (au moins 6 étés observés), soit au moins 10 % de la surface observable. La classe partenaire la plus fréquente est publiée avec ses interprétations possibles, ainsi que la part des alternances qui impliquent les classes peu fiables (surface lisse, installations). |
| Sélection A | Tours dans l'ordre P, E, T, P, E. À chaque tour, le meilleur score parmi les secteurs non contigus aux secteurs déjà choisis (distance de Tchebychev d'au moins 2 : ni côté ni coin commun). Départage : score, puis verses 2025, puis identifiant. Si un tour n'a aucun candidat, il est sauté et la raison est publiée. |
| Références | **B** : les cinq plus grandes surfaces de verses en 2025. **C** : 10 000 tirages au hasard, graine 20261128. |
| Métriques | Situations couvertes (un secteur « relève » d'une situation s'il en remplit la condition, quel que soit le motif de son choix) ; paires contiguës ; distance au plus proche voisin ; hectares (verses 2025 et scores P, E, T). |

**Vocabulaire des fiches.** Elles parlent de la stabilité du **classement** satellitaire, jamais de la stabilité physique, et écrivent « déjà visible en 2018 ». Pour un secteur T, elles disent que le classement est instable et que cela ne renseigne pas sur le terrain.

## Calcul réel

**Calcul `20261128T195551431314Z`**, code `0cd0b98` (`code_dirty: false`), sortie dans [cases/benguerir-secteurs-reconnaissance/output/](../../../cases/benguerir-secteurs-reconnaissance/output/). Fichiers produits :
- `secteurs.json`, `secteurs.csv`, `secteurs.geojson` ;
- `relecture-aveugle.csv` ;
- `test-retrospectif/*.png` ;
- `manifest.json` (12 / 12 fichiers conformes, empreintes des entrées).

Deux exécutions antérieures, faites pendant le développement, ont été écrasées par la suivante :
- `20261128T194920408303Z` : code non commité ;
- `20261128T195122174359Z` : même sélection, exports plus lourds.

**Contrôles intégrés au calcul** ([logs/verifications.log](logs/verifications.log)) :
- **Bilan des surfaces** : la grille redonne exactement la surface du raster (33 162,24 ha) et celle du domaine (15 779,77 ha). Elle redonne aussi, chaque été, la surface observable et les verses de `resume.json` (par exemple 4 666,45 ha de verses en 2025 ; 2022 observé sur 14 078,73 ha seulement).
- **Identifiants** : uniques.
- **Reproductibilité** : un second calcul donne les mêmes sélections A et B.
- **Indépendance du test rétrospectif** : la sélection à la coupure 2024 ne change pas si la carte de 2025 est remplacée par du bruit.

**Effectifs.** Sur les 1 353 mailles, 350 sont admissibles. Les 1 003 autres sont exclues :
- 725 parce que moins de la moitié de la maille est dans le domaine ;
- 278 parce qu'aucun été ne compte au moins 1 ha de verses.

Parmi les admissibles, 180 relèvent de P, 14 de E et 213 de T. Les exports gardent les 706 mailles qui touchent le domaine.

### Secteurs retenus (méthode A)

| Rang | Secteur | Situation retenue | Justification issue des valeurs |
|---|---|---|---|
| 1 | S500-L09-C10 | Dépôt ancien persistant | Déjà visible en 2018 : 24,9 ha classés verses en 2018 et lors d'au moins 80 % des étés suivants (persistance du classement 100 %) ; 25,0 ha en 2025. Ce sont les verses en terrasses du lobe nord. |
| 2 | S500-L22-C17 | Extension récente | 3,3 ha classés verses pour la première fois en 2023–2024 et encore en 2025. Il relève aussi de P (13,3 ha) et de T (4,7 ha d'alternance avec « hors exploitation »), désaccord affiché. |
| 3 | S500-L13-C12 | Transition difficile | 18,2 ha alternent au moins trois fois entre verses et surface lisse (73 % de la surface observable). 99 % de ces alternances impliquent une classe peu fiable. |
| 4 | S500-L15-C14 | Dépôt ancien persistant | 24,9 ha persistants depuis 2018 (persistance 98 %) ; 22,9 ha en 2025. Ce sont des cordons en rangées. |
| 5 | S500-L19-C17 | Extension récente | 3,0 ha nouveaux en 2023–2024. Désaccord affiché : 50 % des passages 2024→2025 viennent de la « surface lisse » (changement de texture possible plutôt que nouveau dépôt). |

### Comparaison des méthodes (350 secteurs admissibles, cinq secteurs)

| Méthode | Situations couvertes | Paires contiguës | Verses 2025 (ha) | Persistant (ha) | Extension (ha) | Transition (ha) |
|---|---:|---:|---:|---:|---:|---:|
| A — méthode proposée | **3** | **0** | 94 | 73 | 6,3 | 29 |
| B — plus grande surface | 1 | 1 | **125** | **117** | 0,1 | 3 |
| C — hasard, médiane (quartiles) | 2 (2–2) | 0 (0–0) | 66 (53–80) | 39 (28–52) | 1,4 (0,6–2,5) | 22 (16–28) |

Lecture :
- **Diversité contre volume.** A couvre les trois situations sans contiguïté, mais représente 31 ha de verses de moins que B. B concentre cinq dépôts pleins (P seulement), dont deux secteurs contigus.
- **Hasard.** 17 % des tirages couvrent les trois situations.
- **Quand le tri le plus simple suffit.** Si la campagne vise seulement les grands dépôts anciens, B suffit et représente davantage d'hectares. La méthode A n'apporte de valeur que si l'on veut aussi documenter des extensions et des transitions.

### Sensibilité

| Variante | Admissibles | A (situations · paires contiguës · verses) | B | Hasard : 3 situations |
|---|---:|---|---|---:|
| 500 m | 350 | 3 · 0 · 94 ha | 1 · 1 · 125 ha | 17 % |
| 400 m | 541 | 3 · 0 · 58 ha | 1 · 6 · 80 ha | 19 % |
| 750 m | 165 | 3 · 0 · 229 ha | 1 · 1 · 281 ha | 9 % |
| 500 m, modèle de référence 1.0.3 | 334 | 3 · 0 · 96 ha | 1 · 1 · 125 ha | 20 % |

- **Classement relatif stable** : A couvre toujours les trois situations et B une seule, quelle que soit la maille ou la version du modèle.
- **Choix précis sensibles au modèle** : avec le modèle de référence, A garde 3 secteurs sur 5 (S500-L09-C10, S500-L15-C14 et S500-L19-C17). Les secteurs E et T changent (S500-L25-C24 et S500-L32-C14 au lieu de S500-L22-C17 et S500-L13-C12).
- **Peu de candidats E** : 3 à 22 selon la maille. C'est la situation la plus fragile.

### Test rétrospectif (coupure 2024)

Indicateurs recalculés avec 2018–2024 seulement. Les seuls fichiers lus pour la sélection sont `classes-2018.tif` à `classes-2024.tif` et `domaine.geojson`.

- **A à la coupure ne retient que 4 secteurs.** Au 5ᵉ tour, aucun secteur E admissible et non contigu ne restait. Ces 4 secteurs couvrent 3 situations, sans contiguïté.
- **B à la coupure** couvre 2 situations, avec 2 paires contiguës.
- **Hasard à la coupure** : 2,7 % des tirages couvrent les trois situations.
- **Recouvrement avec la sélection complète** : 3 secteurs sur 4 (S500-L09-C10, S500-L15-C14, S500-L19-C17).

Devenir en 2025, d'après les classes de 2025 et l'examen visuel des composites 2024 et 2025 au même cadrage ([test-retrospectif/](../../../cases/benguerir-secteurs-reconnaissance/output/test-retrospectif/), examen par l'agent, **non à l'aveugle**) :

| Secteur (situation à la coupure) | Verses 2024 → 2025 | Constat |
|---|---|---|
| S500-L09-C10 (P) | 25,0 → 25,0 ha, 100 % encore verses | Terrasses inchangées sur les deux images. |
| S500-L19-C17 (E) | 23,3 → 21,3 ha, extension encore verses à 73 % | En 2025, une bande claire et lisse apparaît à l'ouest de la maille et passe en « surface lisse » ; l'alternance continue (17 %). |
| S500-L25-C20 (T) | 24,3 → 20,1 ha | 21 % des pixels en alternance changent encore entre 2024 et 2025. Plages claires visibles en 2025 : l'instabilité du classement se poursuit. |
| S500-L15-C14 (P) | 24,7 → 22,9 ha, 92 % encore verses | Une bande claire (classée lisse) apparaît en bordure sud-ouest en 2025. La persistance du classement commence à se rompre. |

**Limites du test** :
- il est **rétrospectif** : le modèle a appris sur des étiquettes de 2025 et de 2018, et sur trois lieux 2015–2017 ;
- il ne constitue pas une prévision indépendante ;
- la **relecture humaine à l'aveugle n'est pas réalisée**. Une feuille sans mention des méthodes est fournie (`relecture-aveugle.csv`, 9 secteurs A ∪ B) ; la correspondance est dans `secteurs.json`.

## Intégration à l'application

- **Chemin** : Suivi des travaux (page d'accueil `/`), onglet **« Secteurs à reconnaître »** (`/?vue=secteurs`). Lien direct vers une fiche : `/?vue=secteurs&secteur=S500-L13-C12`.
- **À l'ouverture** :
  - un scénario expliqué ;
  - « Commencer par S500-L09-C10 » avec sa justification ;
  - la carte (composite 2025, classes, domaine) avec les cinq mailles numérotées et colorées par situation ;
  - la fiche du premier secteur.
- **Accès aux fiches** : clic sur la carte, touche Entrée sur une maille de la carte, ou liste au clavier. Tout secteur admissible peut aussi s'ouvrir par lien direct.
- **Options d'affichage** : montrer la sélection B et tous les secteurs admissibles.
- **Contenu de la fiche** :
  - identifiant, situation, justification ;
  - hectares, dates, première observation, qualité d'observation, historique indicatif 2015–2017 ;
  - **deux vues datées au même cadrage** (maille et une maille de contexte), avec dates des scènes et superposition des classes à la demande ;
  - indices qui se contredisent, interprétations possibles ;
  - **question à vérifier sur le terrain** ;
  - lien direct.
- **Sous la carte** :
  - tableau « Comparer les méthodes » ;
  - sensibilité ;
  - test rétrospectif ;
  - exports CSV, GeoJSON (longitude/latitude WGS84, surfaces calculées en EPSG:32629), JSON, manifeste et feuille de relecture.
- **Code** : [Secteurs.tsx](../../../web/src/suivi/Secteurs.tsx) ; [mapParts.tsx](../../../web/src/suivi/mapParts.tsx) (carte et fonds partagés, extraits de SuiviSurfaces) ; route `/api/secteurs/{path}` dans [api.py](../../../src/nasa_in_mining/api.py), confinée au dossier de sortie.
- **Captures** : [carte et première fiche](captures/onglet-secteurs.png), [fiche S500-L19-C17 avec désaccord](captures/fiche-S500-L19-C17.png).

## Vérifications

Voir [checks.json](checks.json) et [commands.log](commands.log).

- **Python** (`tests.test_secteurs`, `test_resultats`, `test_cumul`) : 18 / 18.
  - Tests synthétiques : été non observé, extension, alternance, persistance, bilan des surfaces avec mailles de bord, raison d'exclusion, ordre des tours, non‑contiguïté, départage, graine.
  - Test du calcul publié : carte, fiches et exports concordent ; GeoJSON en longitude/latitude.
- **Vitest** : 46 / 46.
- **E2E** : 28 / 28, dont deux nouveaux parcours :
  - ouverture, souris, clavier sur la carte et dans la liste, lien direct, secteur non retenu, contrôle axe ;
  - comparaison et exports (lignes CSV, rangs A, coordonnées GeoJSON, liens servis, chemin hors dossier refusé).
- **Typecheck et build** : OK.
- **Navigateur** : vérification visuelle à 1440 px de large.

## Commits

| Commit | Contenu |
|---|---|
| `c7ad1aa` | Protocole gelé |
| `6a399cb` | Calcul et tests |
| `0cd0b98` | Exports limités au domaine |
| Commit suivant | Sortie du calcul, route, onglet, tests E2E et passation |

## Limites

- **Classes et étiquettes** : les classes viennent d'un modèle entraîné sur des étiquettes de l'agent, non relues. Les classes « surface lisse » et « installations » sont peu fiables, ce qui touche surtout la situation T.
- **Ce qui n'est pas mesuré** : rien sur la composition des matériaux, la stabilité géotechnique ni l'aptitude à la réhabilitation. Aucune validation terrain.
- **Petites extensions** : les situations E sont faibles (3 ha) et peu nombreuses ; leur choix dépend de la version du modèle.
- **Test rétrospectif** : sans prévision indépendante. Relecture à l'aveugle à obtenir.
- **Seuils** : choisis par l'agent avant le classement (5 ha, 2 ha, 10 %, 80 %) ; non optimisés, mais non validés.
- **Inventaire** : l'onglet n'est pas encore listé dans la vue d'ensemble `/resultats`.

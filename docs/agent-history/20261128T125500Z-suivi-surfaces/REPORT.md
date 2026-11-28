# Outil de suivi des surfaces de résidus et d'exploitation à Benguerir

**Demande (28 novembre 2026).** Le propriétaire veut réorienter l'étude vers un outil de suivi de deux grandeurs, année par année :
- l'évolution de la surface de résidus (m² de résidus cumulés sur tout le site) ;
- l'évolution de la surface exploitée (m² d'où le phosphate est extrait).

Le calcul doit reposer sur un traitement d'images par IA. Il me revenait de choisir entre l'optique et le radar SAR selon la faisabilité technique. Livraison locale : rien n'est poussé.

## Décision : images optiques Sentinel‑2

| Critère | Optique Sentinel‑2 | Radar OPERA RTC‑S1 |
|---|---|---|
| Résolution | 10 m (bleu, vert, rouge, PIR), 20 m (SWIR) | 30 m |
| Ce que le capteur distingue | Nature du matériau : stériles, phosphate mis à nu, sol naturel, végétation, bâti | Rugosité et humidité ; dans les études radar du projet, le signal mêle dépôts, excavations, rugosité et humidité |
| Étiquettes d'apprentissage | Se tracent directement sur l'image | Exigent de toute façon l'optique pour être tracées |
| Archive à Benguerir | Étés sans nuages ; 32 scènes 2018–2025 déjà en cache et vérifiées ; Landsat possible avant 2015 | Étés 2020–2025 (T154) ; 2018–2019 absents de l'archive exploitée |
| Géométrie | Pas d'effet de pente | Repliement et ombre sur les talus des fosses |

Le radar reste utile comme contrôle indépendant futur, car il est insensible aux nuages et à l'éclairement. Il n'entre pas dans ce calcul. La décision est inscrite dans le [protocole](../../../cases/benguerir-suivi-surfaces/protocole.json), commité (`4c567cb`) avant toute étiquette et tout calcul.

## Méthode

- **Composites** : pour chaque été 2018–2025, médiane de trois scènes Sentinel‑2 L2A sur une grille de 10 m, en ne gardant que les observations claires (SCL 4, 5 et 6).
- **Variables par pixel (16)** :
  - les six bandes ;
  - les indices NDVI, SWIR/PIR, rapport des SWIR, rouge/bleu et brillance ;
  - la texture en fenêtres 3×3 et 9×9, la moyenne locale et le gradient ;
  - l'instabilité intra‑été.
- **IA** : forêt aléatoire (scikit‑learn, 300 arbres, classes équilibrées, graine fixe). Un seul modèle est appliqué aux huit étés, suivi d'un filtre majoritaire 3×3.
- **Classes** :
  - hors exploitation ;
  - surface remaniée claire et lisse ;
  - résidus (stériles en cordons et verses) ;
  - installations et stocks.
- **Amendement 1.0.1** (avant tout calcul) : à 10 m, un fond de fosse et un remblai nivelé sont tous deux clairs et lisses. Ils sont donc réunis dans la classe 2, au lieu d'une classe « fosse active ». [Amendement](../../../cases/benguerir-suivi-surfaces/amendement-1.0.1.json).
- **Domaine de comptage** : polygones miniers de Maus et al. (2022), élargis de 1,5 km (15 780 ha).
- **Indicateurs** :
  - résidus de l'année = classe 3 ;
  - surface exploitée cumulée = pixels classés 2 ou 3 au moins une fois depuis 2018 ;
  - nouvelle surface exploitée = accroissement annuel de cette empreinte.

### Étiquettes d'apprentissage

**Aucune donnée publique ne cartographie les résidus.** OpenStreetMap ne contient dans le site qu'une carrière, un bassin de rétention et un réservoir. Les étiquettes sont donc des rectangles tracés par **l'agent de programmation**, par photo‑interprétation des composites à 10 m. **Aucune personne ne les a vérifiés.**
- **Version `agent-1`** : 41 rectangles, dont un retiré avant le calcul.
- **Version `agent-2`** : après le calcul exploratoire, 16 rectangles ajoutés, surtout des sols naturels sombres et des installations. Trois recouvrements de la version 1 ont été corrigés, dont un conflit de classes entre b22 et b25. Le script refuse désormais tout recouvrement.

Fichiers : [etiquettes.json](../../../cases/benguerir-suivi-surfaces/etiquettes.json) et [etiquettes-agent-1.json](../../../cases/benguerir-suivi-surfaces/etiquettes-agent-1.json).

## Résultat publié : exécution `20261128T132411882248Z`

| Été | Résidus (ha) | Exploitée cumulée (ha) | Nouvelle exploitée (ha) | Domaine observé |
|---|---:|---:|---:|---:|
| 2018 | 4 083 | 4 629 | — | 100 % |
| 2019 | 4 329 | 5 110 | 481 | 100 % |
| 2020 | 3 630 | 5 176 | 66 | 98 % |
| 2021 | 4 294 | 5 378 | 202 | 100 % |
| 2022 | 3 152 | 5 454 | 76 | 89 % |
| 2023 | 3 881 | 5 496 | 42 | 100 % |
| 2024 | 4 578 | 5 644 | 148 | 100 % |
| 2025 | 4 611 | 5 753 | 109 | 100 % |

**Validation croisée par groupes** (5 plis ; un rectangle n'est jamais partagé entre apprentissage et test) : exactitude **79 %**. F1 par classe :

| Classe | F1 |
|---|---:|
| Hors exploitation | 0,91 |
| Résidus | 0,81 |
| Installations | 0,48 |
| Surface remaniée lisse | 0,45 |

Le calcul exploratoire, avec les étiquettes `agent-1`, donnait 74 %. Son résumé est conservé dans [run-exploratoire/](run-exploratoire/).

**Lecture** :
- **Empreinte exploitée** : elle passe de 46,3 km² à 57,5 km² entre 2018 et 2025, soit environ 160 ha par an.
- **Résidus** : la surface progresse de 4 083 à 4 611 ha. Les écarts d'une année à l'autre (creux en 2020 et en 2022) relèvent toutefois du bruit de classification et de la couverture partielle de 2022, pas d'une baisse réelle.
- **Confusion entre classes 2 et 3** : elle reflète en partie un vrai changement. Des cordons de 2018 au panneau nord apparaissent nivelés en 2025.

## Interface

- Page `/suivi` (« Suivi des surfaces » dans la navigation) :
  - frise des étés, avec souris, clavier et lecture automatique ;
  - composite Sentinel‑2 avec la couche des classes (opacité réglable) et le hors‑domaine grisé ;
  - mesures de l'année en ha et km² ;
  - courbe d'évolution des deux grandeurs (palette validée en thème clair et sombre) et tableau ;
  - scores du modèle, limites et fichiers.
- La vue d'ensemble `/resultats` liste ce nouveau résultat.
- Route API en lecture seule `/api/suivi/` ; les étiquettes et les fichiers hors `output/` ne sont pas servis.
- Code : [run_suivi_surfaces.py](../../../scripts/run_suivi_surfaces.py), [SuiviSurfaces.tsx](../../../web/src/suivi/SuiviSurfaces.tsx).

## Vérifications

Voir [checks.json](checks.json) et [commands.log](commands.log).

- Python `tests.test_resultats` : 7/7, dont la cohérence du constat avec le résumé publié.
- Vitest 39/39, dont 4 nouveaux tests de page.
- E2E 24/24 avec fin autonome, dont [suivi.spec.ts](../../../web/e2e/suivi.spec.ts) :
  - mesures vérifiées contre le résumé publié ;
  - clavier, souris et lecture automatique ;
  - images chargées ;
  - accès refusé hors `output/` ;
  - audit axe.
- Un premier passage E2E a échoué à cause d'un sélecteur du test, qui comptait aussi le tableau des scores.
- Reproduction du calcul : voir `logs/reproduction.log` et `checks.json`.

## Limites et suites

- **Étiquettes** : ce sont celles de l'agent. Avant tout usage, l'équipe doit les relire et en tracer d'autres, puis relancer le calcul (`scripts/run_suivi_surfaces.py --publish`).
- **Pas de surface corrigée** : sans échantillon de référence indépendant interprété par une personne, aucune estimation de surface corrigée des erreurs (Olofsson et al., 2014) n'est possible.
- **Empreinte cumulée** : elle accumule aussi les fausses détections d'une année isolée. Exiger deux étés consécutifs serait plus robuste, mais cela demanderait un nouvel amendement.
- **Fosse et remblai nivelé** : ils sont confondus à 10 m. Une fosse ouverte puis remblayée entre deux étés n'est vue que par son état final.
- **Pistes d'amélioration** :
  - images plus fines pour les étiquettes ;
  - Landsat pour remonter avant 2018 ;
  - radar en contrôle indépendant ;
  - modèle convolutif (U‑Net) une fois des étiquettes humaines disponibles.

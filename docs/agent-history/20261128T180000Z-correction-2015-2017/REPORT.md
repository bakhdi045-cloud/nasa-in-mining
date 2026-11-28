# Correction des ouvertures 2016–2019 : réentraînement tenté, puis repli

**Demande (28 novembre 2026).** Le propriétaire du projet a remarqué que les surfaces « nouvellement ouvertes » de 2016 à 2019 paraissaient trop élevées. Après le diagnostic, il a validé ce plan (« oui ») :

1. un amendement fixant des critères ;
2. un réentraînement avec des exemples sur 2015–2017 et sur le raccord 2018 ;
3. une règle de confirmation sur deux étés ;
4. une publication seulement si les critères sont atteints, sinon un repli qui compte les ouvertures à partir de 2018.

Livraison locale : rien n'est poussé.

## Résultat en bref

- **Le modèle réentraîné n'est pas publié.** Calcul `20261128T180027934467Z`.
  - Il réduit fortement le problème : les ouvertures 2016 et 2017 passent de 744 et 777 ha à 378 et 474 ha, et les résidus du raccord 2018 n'ont plus d'écart (+0,0 %).
  - Mais il échoue au critère du raccord fixé avant le calcul : l'empreinte de l'année ressort **−5,3 %** (limite ±5 %) et la surface lisse **−43 %** (limite ±20 %).
  - Les deux autres critères sont satisfaits : zones de contrôle à 52 % (seuil 50 %), validation croisée à 0,786 (seuil 0,75).
  - Son résumé est conservé dans [calcul-corrige-non-publie/](calcul-corrige-non-publie/).
- **Le repli de l'amendement est publié.** Calcul `20261128T183104713208Z`, cartes d'évolution : 88 fichiers.
  - Le modèle est celui de l'amendement 1.0.3 : étiquettes agent-2, sans copies du raccord. Ses **classes sont identiques pixel à pixel au calcul 1.0.3 : 11 / 11**.
  - Une ouverture est **confirmée sur deux étés observés**.
  - L'**empreinte cumulée part de 2018**. Les étés 2015–2017 restent visibles comme **cartes indicatives, hors cumul**.

| Été | Exploitée cumulée (ha) | Ouverture confirmée (ha) |
|---|---:|---:|
| 2015–2017 | hors cumul (cartes indicatives) | — |
| 2018 | 4 459 (déjà exploité) | — |
| 2019 | 4 657 | 198 |
| 2020 | 4 744 | 87 |
| 2021 | 4 974 | 231 |
| 2022 | 5 006 | 32 |
| 2023 | 5 084 | 78 |
| 2024 | 5 231 | 146 |
| 2025 | 5 231 | à confirmer : 109 |

- **Rythme moyen d'ouverture** : 129 ha/an sur 2019–2024, contre 278 ha/an affichés avant correction.
- **Ouvertures avant / après la règle** : avec la règle des deux étés, 2019 passe de 305 à 198 ha (et à 136 ha avec le modèle corrigé).
- **Résidus** : ils sont inchangés (4 611 ha en 2025, soit 46,11 km²).

## Diagnostic (avant tout calcul)

- **Ouvertures 2016 et 2017** : 669 des 744 ha (2016) et 724 des 777 ha (2017) étaient classés « hors exploitation » en 2015.
- **Examen des images** : les plus grandes zones « ouvertes » sont d'anciens cordons en rangées, au même aspect de 2015 à 2025. Ce sont des surfaces déjà remaniées.
- **Persistance** : 91 à 93 % de ces pixels sont encore miniers en 2025. L'erreur est donc systématique, pas du bruit.
- **Avec le modèle publié**, les zones de contrôle 1, 4, 5 et 6 sont classées minières en 2015 à **0 %**.
- **2019** : seuls 30 % des pixels « ouverts » restent miniers l'été suivant. Ce sont des erreurs d'un seul été, accumulées par la règle « minier une fois = exploité ».

## Ce qui a été fait

1. **Amendement 1.0.4** ([amendement-1.0.4.json](../../../cases/benguerir-suivi-surfaces/amendement-1.0.4.json)), commité avant les étiquettes et le calcul (`c36879c`). Il fixe :
   - la copie des rectangles 2018 sur le composite du raccord, dans le même groupe de validation ;
   - les étiquettes 2015–2017 ;
   - la règle des deux étés ;
   - les zones de contrôle ;
   - trois critères de publication ;
   - le repli ;
   - et la raison pour laquelle les ouvertures ne sont pas un critère : en faire un critère reviendrait à choisir le modèle d'après le chiffre attendu.
2. **Zones de contrôle** produites par [build_zones_controle.py](../../../scripts/build_zones_controle.py) depuis la carte d'ouverture 1.0.3 : les 3 plus grandes zones ouvertes en 2016, puis en 2017. Les zones 1, 4, 5 et 6 sont décisives ; les zones 2 et 3, d'aspect partiellement modifié, sont seulement décrites.
3. **Étiquettes agent-3** : 21 rectangles, soit 7 lieux repris en 2015, 2016 et 2017.
   - Classes : 3 lieux de résidus, 1 de surface lisse, 1 d'installations, 2 hors exploitation.
   - Aucun rectangle n'est à moins de 20 pixels d'une zone de contrôle, ce que le script vérifie.
   - Les rectangles d'un même lieu forment un seul groupe de validation croisée.
   - Ils ont été tracés par l'agent après examen du calcul 1.0.3, ce que l'amendement déclare.
   - [etiquettes-agent-2.json](../../../cases/benguerir-suivi-surfaces/etiquettes-agent-2.json) garde la version précédente.
4. **Règle des deux étés** dans [cumul.py](../../../src/nasa_in_mining/mining/cumul.py), partagée par le calcul et les cartes d'évolution, avec 3 tests ([test_cumul.py](../../../tests/test_cumul.py)).
5. **[run_suivi_surfaces.py](../../../scripts/run_suivi_surfaces.py)** :
   - échantillonnage par lieu et copies du raccord ;
   - scores par origine des exemples ;
   - raccord mesuré hors des rectangles 2018 ;
   - zones de contrôle et critères ;
   - mode `--repli <run_id>`, qui refuse de s'exécuter si le calcul cité a satisfait les critères.
6. **[render_suivi_evolution.py](../../../scripts/render_suivi_evolution.py)** :
   - carte d'ouverture confirmée, à partir du début du cumul ;
   - fichier `ouverture-a-confirmer.tif` ;
   - rampes de couleurs séparées pour l'ouverture et les résidus ;
   - contrôles de cohérence avec `resume.json`.
7. **Interface** :
   - le rythme est la moyenne des ouvertures confirmées ;
   - l'empreinte et sa tendance sont tracées sur la série cumulée seulement ;
   - « à confirmer » s'affiche pour le dernier été et « hors cumul » pour les étés indicatifs ;
   - la tendance des résidus porte sur 2018–2025 ;
   - une section « Correction tentée, puis repli » apparaît dans Données et méthode, avec les limites associées.
8. **Inventaire** ([resultats.py](../../../src/nasa_in_mining/resultats.py)) : l'E2E a révélé que l'entrée du suivi disparaissait de la vue d'ensemble quand l'empreinte de 2015 était absente. Le cas est corrigé et testé.
9. **Historique** : les résumés du calcul 1.0.3 (`20261128T163659827801Z`) sont copiés à l'identique de Git dans [historique/20261128T163659827801Z/](../../../cases/benguerir-suivi-surfaces/historique/20261128T163659827801Z/).

## Commits

| Commit | Contenu |
|---|---|
| `c36879c` | Amendement et zones |
| `ac62534` | Étiquettes agent-3, apprentissage et règle |
| `7832187` | Mode de repli |
| `184dabc` | Affichage de la progression |
| Commit final | Publication du repli, interface, tests et passation |

## Vérifications

Voir [checks.json](checks.json) et [commands.log](commands.log).

- **Manifestes** : 31 / 31 (classification, `code_dirty: false`, commit `184dabc`) et 88 / 88 (évolution). Le script d'évolution vérifie l'égalité avec les ouvertures publiées, l'empreinte de 2018 et la surface à confirmer.
- **Tests** :
  - Python `tests.test_resultats` et `tests.test_cumul` : 10 / 10 ;
  - Vitest : 44 / 44, dont deux nouveaux tests (ouvertures à confirmer ; repli) ;
  - E2E : 26 / 26.
- **Défaut trouvé en route** : l'interface plantait quand aucune ouverture n'était encore confirmée. Le cas est corrigé et testé.
- **Captures** : [vue générale](captures/vue-generale.png), [données et repli](captures/donnees-repli.png).

## Limites et suite

- **Étés 2015–2017** : ils ne servent plus qu'à la lecture des cartes. Leurs surfaces de résidus restent affichées, mais l'autre catalogue les biaise (−3,3 % en 2018, et −71 % sur la surface lisse).
- **Délai de la règle des deux étés** : elle retarde d'un an la prise en compte d'une ouverture. Les 109 ha détectés en 2025 seront confirmés ou non avec l'été 2026.
- **Pour réintégrer 2015–2017**, un nouvel amendement est nécessaire. Deux pistes :
  - des étiquettes 2015–2017 plus nombreuses et relues par l'équipe ;
  - une correction radiométrique entre catalogues estimée sur 2018.

  Le modèle corrigé montre que la piste des étiquettes fonctionne en partie (zone 1 à 85 %), sans suffire.
- **Inchangé** : étiquettes non relues par une personne, pas de surfaces corrigées des erreurs de classement, pas de validation terrain.

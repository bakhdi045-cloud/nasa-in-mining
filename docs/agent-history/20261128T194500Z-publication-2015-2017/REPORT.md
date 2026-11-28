# Publication de 2015–2017 par décision a posteriori (amendement 1.0.6)

**Demande (28 novembre 2026).** Le propriétaire du projet a demandé pourquoi les ouvertures corrigées de 2016–2017 n'étaient pas publiées. Il a ensuite répondu « Oui » à l'option A : publier le calcul corrigé `20261128T190229003129Z` en masquant la surface lisse 2015–2017. Livraison locale : rien n'est poussé.

## Ce qui est publié

- **Calcul publié** : `20261128T190229003129Z`, l'amendement 1.0.5, sans recalcul.
  - Images de l'autre catalogue corrigées par bande ; étiquettes agent-3.
  - Ouverture confirmée sur deux étés ; empreinte cumulée à partir de 2015.
  - Ses 32 fichiers sont copiés à l'identique (32 / 32 conformes à son manifeste, `code_dirty: false`).
- **Règle de publication** dans `output/publication.json`, hors du manifeste du calcul. Son SHA‑256 est cité par le manifeste des cartes d'évolution (82 fichiers).
  - **Surface remaniée lisse 2015, 2016 et 2017** : non publiée. Les tableaux et la légende affichent « non publié » ; sur les cartes de classes, la classe 2 est dessinée en teinte neutre « surface minière, type non publié ».
  - **Changements 2015→2016, 2016→2017 et 2017→2018** : « mise en résidus » et « nivellement » ne sont ni cartographiés ni comptés. Ils dépendent de la séparation entre les classes 2 et 3.
  - **GeoTIFF de classes** : ils restent complets, puisque ce sont les fichiers du calcul.
- **Nature de la décision** : l'[amendement 1.0.6](../../../cases/benguerir-suivi-surfaces/amendement-1.0.6.json) est **explicitement a posteriori**, pris après avoir vu que le contrôle 2019 échouait sur la surface lisse (+24,7 % pour ±20 %).
  - **Raison** : l'empreinte (+2,7 %, limite ±5 %) et les résidus (+0,4 %, limite ±10 %) respectent leurs limites, et les ouvertures sont tirées de l'empreinte.
  - **Où la décision est affichée** : dans Données et méthode (section « Décision de publication ») et dans la vue d'ensemble des résultats, où le statut du calcul porte « publié par décision a posteriori ».

| Été | Résidus (ha) | Surface lisse | Exploitée cumulée (ha) | Ouverture confirmée (ha) |
|---|---:|---|---:|---:|
| 2015 | 4 236 | non publié | 3 907 | — |
| 2016 | 3 918 | non publié | 4 263 | 356 |
| 2017 | 4 269 | non publié | 4 698 | 435 |
| 2018 | 4 246 | 662 | 4 956 | 258 |
| 2019 | 4 448 | 760 | 5 080 | 124 |
| 2020 | 3 936 | 325 | 5 143 | 63 |
| 2021 | 4 358 | 903 | 5 297 | 154 |
| 2022 | 3 370 | 1 172 | 5 333 | 36 |
| 2023 | 3 995 | 985 | 5 389 | 56 |
| 2024 | 4 589 | 569 | 5 510 | 121 |
| 2025 | 4 666 | 601 | 5 510 | à confirmer : 93 |

**Indicateurs de la vue générale** :
- surface exploitée cumulée de 55,10 km² en 2025 ;
- rythme moyen d'ouverture de 178 ha/an sur 2016–2024, et de 92 ha/an sur 2019–2024 en série d'un seul catalogue (les deux chiffres sont affichés) ;
- résidus de 46,66 km² en 2025.

## Avertissement maintenu

Les ouvertures de 2016 et 2017 (356 et 435 ha) restent environ quatre fois supérieures à la moyenne 2019–2024. Ce peut être une expansion réelle ou un reste de biais ; seule une vérification indépendante permettrait de trancher (image très haute résolution d'archive, terrain). L'avertissement figure dans l'amendement, dans la note du graphique des ouvertures et dans les limites.

## Code

| Fichier | Rôle |
|---|---|
| [publish_suivi_run.py](../../../scripts/publish_suivi_run.py) | Publie un calcul de `runs/` sous un amendement qui le cite nommément. Vérifie d'abord son manifeste et l'absence de code non commité, puis copie sans modifier et écrit `publication.json`. |
| [render_suivi_evolution.py](../../../scripts/render_suivi_evolution.py) | Lit `publication.json` : classe 2 en teinte neutre pour les étés masqués, types 2 et 3 masqués pour les transitions concernées. |
| [SuiviSurfaces.tsx](../../../web/src/suivi/SuiviSurfaces.tsx) | Lit `publication.json` (facultatif ; ignoré s'il ne cite pas le calcul publié). Affiche « non publié » et la section de décision ; corrige le libellé des étés ajoutés et le sens de l'écart de la surface lisse (ici surestimée). |
| [resultats.py](../../../src/nasa_in_mining/resultats.py) | Le statut du calcul mentionne la décision a posteriori ; un test le vérifie. |

## Commits

- `f87a970` : amendement 1.0.6 et scripts, avant la publication.
- Commit suivant : publication, interface, tests et passation.

## Vérifications

- **Contrôles de la publication** ([logs/manifestes.log](logs/manifestes.log)) :
  - 32 / 32 fichiers conformes au manifeste du calcul ; copie identique aux fichiers de `runs/` ;
  - 82 / 82 fichiers d'évolution conformes ;
  - `publication.json` correspond au calcul et figure dans le manifeste d'évolution.
- **Tests** :
  - Vitest 46 / 46, dont un nouveau test de publication (masquage et décision) ;
  - E2E 26 / 26, avec vérification de « non publié » dans les tableaux et de l'absence des images masquées ;
  - Python 10 / 10.
- **Captures** : [vue générale](captures/vue-generale.png), [carte 2016](captures/carte-2016.png), [données et décision](captures/donnees.png).

## Historique conservé

Résumés et manifestes du repli publié précédemment (`20261128T183104713208Z`) dans [historique/20261128T183104713208Z/](../../../cases/benguerir-suivi-surfaces/historique/20261128T183104713208Z/). Les calculs antérieurs sont dans le même dossier et dans Git.

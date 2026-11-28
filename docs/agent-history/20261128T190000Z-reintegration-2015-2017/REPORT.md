# Réintégration de 2015–2017 : correction des catalogues tentée, non publiée

**Demande (28 novembre 2026).** « Réintégrer 2015–2017, et si t'as besoin de paramètres externes tu pourras faire des hypothèses. » Livraison locale : rien n'est poussé.

## Résultat en bref

- **Ce qui a été fait.** Les images 2015–2017, issues de l'autre catalogue (Planetary Computer), sont corrigées par une transformation linéaire par bande, estimée sur 2018. Le modèle est réentraîné avec les exemples 2015–2017. Calcul `20261128T190229003129Z`.
- **Contrôle indépendant sur 2019**, une année qui n'a pas servi à l'estimation :

| Surface | Écart avec la série publiée | Limite fixée avant le calcul | Verdict |
|---|---:|---:|---|
| Résidus | +0,4 % | ±10 % | ✔ |
| Empreinte de l'année | +2,7 % | ±5 % | ✔ |
| Surface remaniée lisse | **+24,7 %** (378 → 471 ha) | ±20 % | ✘ |

- **Les deux autres critères sont satisfaits** : 53 % des zones de contrôle sont reconnues en 2015 (seuil 50 %) ; la validation croisée atteint 0,797 (seuil 0,75), la meilleure obtenue.
- **Il n'est pas publié.** Un seul critère échoue, sur la plus petite classe. La règle fixée avant le calcul l'exclut quand même, et le seuil n'a pas été modifié après coup.
- **La publication en ligne reste le repli de l'amendement 1.0.4** (`20261128T183104713208Z`) : ouvertures comptées à partir de 2018, étés 2015–2017 indicatifs. Le dossier `output/` n'a pas changé.
- **Ce que ce calcul aurait donné** (non publié, conservé dans [calcul-non-publie/](calcul-non-publie/)) :

| Été | Résidus | Surface lisse | Exploitée cumulée | Ouverture confirmée |
|---|---:|---:|---:|---:|
| 2015 | 4 236 | 206 | 3 907 | — |
| 2016 | 3 918 | 271 | 4 263 | 356 |
| 2017 | 4 269 | 389 | 4 698 | 435 |
| 2018 | 4 246 | 662 | 4 956 | 258 |
| 2019–2024 | — | — | 5 080 → 5 510 | 124, 63, 154, 36, 56, 121 |
| 2025 | 4 666 | 601 | 5 510 | à confirmer : 93 |

## Hypothèses (amendement 1.0.5)

[amendement-1.0.5.json](../../../cases/benguerir-suivi-surfaces/amendement-1.0.5.json), commité avant le téléchargement et le calcul (`d2594ca`) :

- **H1** : l'écart entre catalogues est linéaire par bande et commun aux scènes traitées en baseline 02.12. Toutes les scènes Planetary Computer de 2015 à 2019 sont en 02.12, ce qui a été vérifié.
- **H2** : la correction estimée sur 2018 vaut pour 2015–2017. Elle est contrôlée sur 2019.
- **H3** : les zones de contrôle 1, 4, 5 et 6 étaient déjà remaniées en 2015, d'après la photo-interprétation.
- **Aucun paramètre minier externe** (densité, épaisseur, tonnage) n'est nécessaire : l'étude mesure des surfaces.

Correction estimée, sous la forme gain × réflectance + décalage, par appariement des percentiles 1 à 99 sur les trois dates communes de 2018 :

| Bande | Gain | Décalage |
|---|---:|---:|
| Bleu | 1,103 | −0,016 |
| Vert | 1,085 | −0,015 |
| Rouge | 1,069 | −0,016 |
| Proche infrarouge | 1,049 | −0,012 |
| SWIR 1,6 µm | 1,021 | −0,005 |
| SWIR 2,2 µm | 1,012 | −0,004 |

## Progression des tentatives (raccord à dates égales)

| Calcul | Empreinte | Surface lisse | Zones de contrôle | Publié |
|---|---:|---:|---:|---|
| Modèle d'origine (raccord 2018) | −9,4 % | −71 % | 0 % | repli seulement |
| + exemples 2015–2017 (1.0.4, raccord 2018) | −5,3 % | −43 % | 52 % | non |
| + correction des catalogues (1.0.5, contrôle 2019) | +2,7 % | +24,7 % | 53 % | non |

## Ce qui a été fait

1. **Sélection des scènes** : [fetch_suivi_etes_anciens.py](../../../scripts/fetch_suivi_etes_anciens.py) ajoute les trois scènes Planetary Computer des dates du composite 2019 (rôle `raccord-2019`).
2. **[run_suivi_surfaces.py](../../../scripts/run_suivi_surfaces.py)** :
   - estimation de l'harmonisation (`fit_harmonisation`) et application aux seules scènes de l'autre catalogue ;
   - raccord généralisé, avec le raccord 2019 calculé hors de tout rectangle d'étiquettes et décisif ;
   - raccord 2018 toujours publié, mais non décisif ;
   - le repli 1.0.4 reste reproductible, car il n'applique pas l'harmonisation.
3. **Interface** : correction affichée (gains par bande), tableaux 2018 (estimation) et 2019 (contrôle), critère décisif, note sous les courbes. Elle s'active seulement si un calcul corrigé est publié ; elle est couverte par un test unitaire.
4. **Historique** : les résumés du repli publié sont copiés à l'identique de Git dans [historique/20261128T183104713208Z/](../../../cases/benguerir-suivi-surfaces/historique/20261128T183104713208Z/).

## Vérifications

- **Publication inchangée** : `git status` ne signale aucun changement dans `cases/benguerir-suivi-surfaces/output/`.
- **Tests** : Vitest 45/45, E2E 26/26, Python 10/10.
- **Journaux** : [logs/](logs/), dont [resultats.log](logs/resultats.log) et [run_suivi_surfaces.log](logs/run_suivi_surfaces.log).

## Décision à prendre par le propriétaire du projet

Pour aller plus loin, il faut un **nouvel amendement**, qui serait décidé après avoir vu ce résultat. Il serait donc déclaré comme tel. Trois options :

- **A (recommandée)** : publier 2015–2025 avec la correction, en n'affichant pas la surface lisse 2015–2017 (seule mesure hors limite). L'empreinte (+2,7 %) et les résidus (+0,4 %) respectent leurs limites.
- **B** : renforcer les exemples de surface lisse sur 2015–2017 (étiquettes relues par l'équipe), puis refaire le contrôle 2019 avec les mêmes seuils.
- **C** : garder le repli actuel (2015–2017 indicatifs).

Point d'attention, quelle que soit l'option : même corrigées, les ouvertures 2016–2017 (356 et 435 ha) restent au‑dessus de la moyenne 2019–2024 (≈ 92 ha). Ce peut être une expansion réelle ou un reste de biais. Seule une vérification indépendante (image très haute résolution d'archive ou terrain) permettrait de trancher.

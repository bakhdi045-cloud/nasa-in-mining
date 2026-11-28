# Étés 2015, 2016 et 2017 ajoutés au suivi des travaux

**Demande (28 novembre 2026).** « ajouter 2015- 2016–2017 » au suivi des surfaces de Benguerir. Livraison locale : rien n'est poussé.

## Résultat en bref

- La série publiée couvre maintenant **2015–2025** (calcul `20261128T163659827801Z`, cartes d'évolution dérivées : 87 fichiers).
- **Même modèle** qu'avant. Les étiquettes (agent-2, 2018–2025 uniquement), les variables et la graine sont inchangées.
  - Validation croisée : 0,789, identique au calcul précédent.
  - **Classes 2018–2025 identiques pixel à pixel au calcul précédent : 8 / 8** ([comparaison](logs/comparaison-2018-2025.log)).
- **Source des images 2015–2017** : Microsoft Planetary Computer (Sentinel‑2A L2A, baseline 02.12, orbite 137).
  - Le catalogue Earth Search de la série 2018–2025 n'a aucune scène de la tuile 29SPR en été 2015 et 2016.
  - En 2017, Earth Search n'a que Sentinel‑2B.
  - Ces deux constats ont été vérifiés le 28 novembre 2026.

| Été | Scènes retenues | Résidus (ha) | Remaniée lisse (ha) | Installations (ha) | Exploitée cumulée (ha) | Ouverte dans l'année (ha) |
|---|---|---:|---:|---:|---:|---:|
| 2015 | 12 juil., 21 août, 10 sept. | 2 974 | 45 | 316 | 3 019 | — |
| 2016 | 6 juin, 16 juil., 5 août | 3 130 | 93 | 878 | 3 763 | 744 |
| 2017 | 21 juin, 21 juil., 20 août | 4 125 | 106 | 387 | 4 540 | 777 |
| 2018 | (inchangé) | 4 083 | 545 | 457 | 4 915 | 375 |
| 2025 | (inchangé) | 4 611 | 496 | 953 | 5 796 | 105 |

L'empreinte cumulée de 2018 à 2025 augmente de 43 à 286 ha par rapport au calcul précédent : elle part maintenant de 2015. Les résidus, la surface lisse et les installations 2018–2025 sont inchangés.

## Raccord des catalogues (critère fixé avant le calcul)

L'été 2018 a été recalculé à partir des scènes Planetary Computer des trois mêmes dates, puis classé avec le même modèle. La comparaison porte sur les 15 635 ha observés dans les deux versions.

| Surface 2018 | Earth Search (série publiée) | Planetary Computer | Écart |
|---|---:|---:|---:|
| Résidus | 4 053 | 3 955 | −2,4 % |
| Empreinte de l'année (classes 2 + 3) | 4 487 | 4 091 | −8,8 % |
| Surface remaniée lisse (classe 2) | 434 | 137 | **−68,6 %** |

- **Accord pixel à pixel** : 94,1 %.
- **Critère de l'amendement** : |écart| ≤ 10 % sur les résidus et sur l'empreinte. Il est **satisfait**, donc 2015–2017 ont été publiés.
- **Constat non prévu par le critère** : avec l'autre catalogue, le modèle sous‑estime fortement la classe « surface remaniée lisse ».
  - Sur les 434 ha de cette classe, 290 passent en résidus.
  - Sur les résidus, 370 ha passent en « hors exploitation ».
- **Conséquences** :
  - les surfaces lisses 2015–2017 (45 à 106 ha) sont très probablement sous‑estimées ;
  - l'empreinte 2015–2017 est probablement trop faible d'environ 9 % ;
  - une partie de l'ouverture comptée en 2018 (375 ha) vient du changement de catalogue.
- **Ouvertures 2016 et 2017** (744 et 777 ha) : elles se comparent à l'intérieur d'un même catalogue, mais restent non vérifiées. Le modèle y est appliqué sans étiquettes de ces années, et l'été 2015 est observé un mois plus tard que les autres.
- **Où ces constats sont affichés dans l'outil** :
  - indicateur « rythme moyen d'ouverture », avec le rythme sur la série d'un seul catalogue : 126 ha/an sur 2018–2025 contre 278 ha/an sur 2015–2025 ;
  - notes des courbes de la vue générale et des courbes de suivi ;
  - avertissement sur la carte des étés 2015–2017 ;
  - section « Raccord des catalogues » de Données et méthode.
- **Correction** : aucune n'a été appliquée. Elle exigerait un nouvel amendement, par exemple des étiquettes sur 2015–2017 ou une correction radiométrique estimée sur 2018.

## Ce qui a été fait

1. **Amendement 1.0.3** ([amendement-1.0.3.json](../../../cases/benguerir-suivi-surfaces/amendement-1.0.3.json)), commité avant tout téléchargement de pixels (`d133cce`). Il fixe :
   - la source ;
   - la règle de sélection : Sentinel‑2A, orbite 137, nuages de tuile ≤ 20 %, ancres 15 juin, 15 juillet et 15 août à ±6 jours, puis ±16 jours, puis 15 septembre ;
   - le raccord 2018 et son critère ;
   - les indicateurs, en partant de 2015 ;
   - la conservation de l'historique.

   La règle a été écrite après lecture des seules métadonnées du catalogue (dates, nuages), ce qui est déclaré dans l'amendement.
2. **[fetch_suivi_etes_anciens.py](../../../scripts/fetch_suivi_etes_anciens.py)** sélectionne et recadre les scènes dans `.cache/benguerir-optique`, au même format et sur la même emprise que l'atlas optique.
   - Le jeton SAS anonyme est gardé en mémoire et n'est jamais écrit.
   - [scenes-anciennes.json](../../../cases/benguerir-suivi-surfaces/scenes-anciennes.json) liste 9 scènes pour 2015–2017 et 3 pour le raccord 2018.
3. **[run_suivi_surfaces.py](../../../scripts/run_suivi_surfaces.py)** intègre les nouveaux étés et calcule le raccord 2018. Si le critère échoue, le calcul part dans `runs/` et rien n'est publié.
   - Fonds en couleurs naturelles `fond-ete-2015..2017.png`, avec l'étirement de l'atlas.
   - Champs `scenes_par_annee`, `fonds` et `raccord_2018` dans `resume.json`, plus le fichier `raccord-2018-classes.tif`.
   - Commit `70300f0`.
4. **[render_suivi_evolution.py](../../../scripts/render_suivi_evolution.py)** génère désormais la rampe des années pour n'importe quel nombre d'étés. Elle est identique à l'ancienne pour 9 étés (commit `6623b3a`).
5. **Historique conservé** : les résumés, CSV et manifestes du calcul précédent `20261128T132411882248Z` sont copiés à l'identique de Git dans [historique/20261128T132411882248Z/](../../../cases/benguerir-suivi-surfaces/historique/20261128T132411882248Z/). Ses rasters restent dans l'historique Git (commit `a46e062`).
6. **Interface** :
   - période et fonds dynamiques ;
   - dates des scènes et catalogue indiqués sous la frise ;
   - avertissement pour les étés sans étiquettes ;
   - section du raccord, avec la classe lisse calculée depuis la matrice de passage ;
   - limites, et rythme sur la série homogène.

   [resultats.py](../../../src/nasa_in_mining/resultats.py) n'écrit plus « 2018 » en dur.

## Vérifications

Voir [checks.json](checks.json) et [commands.log](commands.log).

- **Manifestes conformes** : 31 / 31 (classification, `code_dirty: false`, commit `70300f0`) et 87 / 87 (cartes d'évolution). Le script d'évolution vérifie que les ouvertures annuelles égalent `nouvelle_exploitee_ha` et que l'empreinte initiale vaut 3 018,9 ha.
- **Vitest 42/42**, dont un nouveau test : fond publié, dates des scènes, avertissement, table du raccord et alerte sur la classe lisse.
- **E2E 26/26.**
  - Chaque fond est vérifié contre le fichier servi.
  - Le nombre de transitions est lu depuis `evolution.json`.
  - La table du raccord est vérifiée contre `resume.json`.
  - La période de la vue d'ensemble, désormais 2015 à 2026, est lue depuis `/api/resultats` au lieu d'être écrite en dur.
- **Autres contrôles** : Python `tests.test_resultats` 7/7 ; typecheck et build OK.
- **Captures** : [vue générale](captures/vue-generale.png), [carte 2015](captures/carte-2015.png), [raccord](captures/donnees-raccord.png). La capture de la vue générale précède l'ajout des notes de rupture sous ses deux courbes.

## Limites

- Toutes les limites précédentes demeurent : étiquettes de l'agent non relues, pas de surfaces corrigées des erreurs, pas de volumes.
- **2015–2017 n'ont aucune étiquette** : il n'existe aucune mesure d'exactitude propre à ces étés.
- **Le raccord mesure l'effet du catalogue en 2018**, avec des scènes du même traitement que celles de 2015–2017 (baseline 02.12). Il ne garantit pas le transfert du modèle à d'autres années.
- **Effet en cascade** : une erreur de classement en 2015 entre dans l'empreinte cumulée de toutes les années suivantes. En 2016, la surface « installations » est particulièrement élevée (878 ha).
- **Pistes**, chacune exigeant un nouvel amendement :
  - étiqueter quelques rectangles en 2015–2017 et les évaluer à part ;
  - estimer sur 2018 une correction radiométrique entre catalogues.

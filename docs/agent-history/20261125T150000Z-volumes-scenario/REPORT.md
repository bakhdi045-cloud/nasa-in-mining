# Volumes exploités chaque année : scénario à hypothèses modifiables

**Demande (25 novembre 2026)** : proposer des hypothèses de terrain, posées pour l’instant comme paramètres modifiables, afin d’obtenir des volumes exploités par année. Livraison locale, rien n’est poussé.

**Statut : scénario calculé, pas une mesure.** L’[essai ASTER](../20261125T103303Z-aster-deblais/REPORT.md) a montré qu’aucun volume n’est mesurable avec les modèles d’altitude publics : seuil de détection de 55,97 m, une seule paire exploitable. La page `/volumes` combine donc la seule grandeur observée chaque année, la surface optique qui change d’un été au suivant, avec des hypothèses déclarées et modifiables.

## Données observées

Le calcul optique `S2-ef920fa68d4d18ae` (`surfaces.csv`, seuil 0,05) donne sept intervalles d’un été au suivant, de 2018→2019 à 2024→2025. Pour chacun, il fournit la surface changée dans l’emprise et dans le témoin filtré. Trois sources de surface sont proposées :
- l’excès sur le témoin (défaut) ;
- l’excès confirmé par les deux images de contrôle ;
- le changement brut.

Pour 2021→2022 et 2022→2023, le témoin change de 11 à 15 % : l’excès y tombe à zéro et la page le signale.

## Hypothèses proposées (valeurs par défaut et plages)

| Hypothèse | Défaut | Plage | Origine |
|---|---|---|---|
| Part du changement qui est une nouvelle excavation | 20 % | 5–60 % | Repère ASTER 2018–2025 : 19 % de baisses (252 ha) parmi les changements d’altitude significatifs (1 303 ha). Fragile. |
| Profondeur moyenne excavée, recouvrement compris | 30 m | 10–60 m | Le puits 693 recoupe C3 inférieure à 25,3–27,1 m (mémoire FST 2014). Les sondages profonds atteignent 60 à 95,5 m (Chlahbi 2023). |
| Épaisseur cumulée des couches phosphatées exploitées | 5 m | 1–15 m | **Provisoire** : aucune moyenne publique transcrite. À remplacer par les puissances minéralisées des annexes du mémoire. |
| Masse volumique des stériles | 1,87 t/m³ | 1,6–2,2 | Marne de tranchée, de 1,824 à 1,917 t/m³ (Chlahbi 2023, tableau 1). |
| Coefficient du phosphate | 1,42 t/m³ | 1,3–1,8 | 1,42 pour C5–C2, 1,62 pour C0, C1, SA2 et SB (mémoire 2014, tableau 11). L’unité du tonnage humide criblé est ambiguë dans la source. |

**Calcul** :
- surface excavée = surface retenue × part ;
- volume = surface excavée × profondeur ;
- phosphate = surface excavée × épaisseur × coefficient ;
- stériles = surface excavée × (profondeur − épaisseur) × masse volumique.

La plage met toutes les hypothèses à leur borne basse, puis à leur borne haute.

## Résultat avec les valeurs par défaut (scénario)

Sur 2018→2025, la surface retenue est de 1 291 ha et la surface excavée supposée de 258 ha. Cela donne **77 Mm³** excavés (plage 6,5 à 465 Mm³), dont **18 Mt** de phosphate selon le coefficient et **121 Mt** de stériles.

Par intervalle, le volume vaut 28, 19 et 11 Mm³ de 2018 à 2021, environ 0 en 2021→2022 et 2022→2023 (témoin instable), puis 15 et 3,5 Mm³. L’écart de plage, d’un facteur 70, montre que les hypothèses dominent le résultat. Aucun calage sur une topographie datée ni sur des chiffres de production publics n’a été fait.

## Interface

- Page `/volumes`, entrée « Volumes (scénario) » de la navigation.
- Chaque hypothèse se règle par un curseur (souris ou flèches) ou un champ numérique. Elle affiche sa plage, sa valeur par défaut, un lien « revenir au défaut » et une section « D’où vient cette valeur ? » qui cite sa source.
- Les hypothèses sont gardées dans l’URL, pour partager un scénario.
- Le CSV téléchargé contient les hypothèses en en‑tête.
- Code : [model.ts](../../../web/src/volumes/model.ts) (calcul pur, testé), [VolumesScenario.tsx](../../../web/src/volumes/VolumesScenario.tsx).

## Vérifications

- Vitest 35/35, dont 7 nouveaux tests ([volumes.test.ts](../../../web/src/test/volumes.test.ts)) sur le `surfaces.csv` publié : intervalles, soustraction du témoin, arithmétique, bornes, URL, CSV.
- E2E 23/23 avec fin autonome, dont [volumes.spec.ts](../../../web/e2e/volumes.spec.ts) : accès par la navigation, valeurs recalculées depuis les fichiers publiés, clavier, saisie, rechargement, source de surface, retour aux défauts, CSV, audit axe.
- Typecheck et build OK. Aucun calcul scientifique relancé, aucune sortie publiée modifiée. [Capture](captures/volumes.png).

## Limites

- Le changement optique ne distingue pas une fosse d’une verse ou d’un remblai : la part excavée reste une hypothèse.
- Une zone excavée puis remblayée dans l’année n’est comptée qu’une fois.
- L’épaisseur phosphatée par défaut n’a pas de source chiffrée publique transcrite.
- Pistes de calage : moyennes des annexes du mémoire, productions annuelles publiées par l’exploitant, topographie datée précise.

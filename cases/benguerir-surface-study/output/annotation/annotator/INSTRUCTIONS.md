# Consignes d'annotation

Pour chaque unité de `units.geojson` (carré de 60 m x 60 m, repéré par le cadre blanc/noir au centre des deux images), comparer l'image 1 et l'image 2 (Sentinel-2 en vraies couleurs, dates indiquées dans l'image) et dire s'il y a un **changement de surface visible** entre ces deux dates à l'intérieur du cadre.

- Les images sont sur une grille de 20 m (une pile Sentinel-2 locale rééchantillonnée ; le pas natif est de 10 m) agrandie 8 fois ; la barre blanche mesure 100 m. L'intervalle entre les deux dates est plus long que n'importe quelle fenêtre d'un produit radar : répondre pour l'intervalle montré, pas pour une période supposée.
- `label` : `change_visible`, `no_change_visible` ou `indeterminate` (nuage, ombre, résolution insuffisante). Ne jamais deviner.
- `source` : `human` si vous annotez vous-même (toute proposition automatique ou d'un agent doit porter `agent` ou `automated` : elle sera comptée à part).
- `blind_to_radar` : `true` seulement si vous n'avez consulté aucun produit radar ni aucune carte de résultats de ce projet ; sinon `false`.
- `annotator` : votre nom (déclaré dans `annotation_meta.json`) ; `annotated_utc` : date ISO.
- Compléter `annotation_meta_template.json` en `annotation_meta.json` (booléens JSON `true`/`false`, pas des chaînes).
- Ne pas chercher à deviner pourquoi une unité figure dans la liste ; l'ordre est aléatoire.

Ce dossier ne doit être transmis à personne sans l'accord du porteur du projet.

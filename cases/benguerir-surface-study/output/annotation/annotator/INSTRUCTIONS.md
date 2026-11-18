# Consignes d'annotation

Paquet `PK-61e8c6ff068319c9` (empreinte du manifeste : `f48bb9c13d7840bc7844448b2dc3be35f95133c20365b4413cd23c27597b9571`). Ce paquet est figé : ne pas modifier les fichiers ; les réponses sont liées à son identifiant, à l'empreinte de chaque unité et aux images décrites dans `PACKET_MANIFEST.json`.

Pour chaque unité de `units.geojson` (carré de 60 m x 60 m, repéré par le cadre blanc/noir au centre des deux images), comparer l'image 1 et l'image 2 (Sentinel-2 en vraies couleurs, dates indiquées dans l'image) et dire s'il y a un **changement de surface visible** entre ces deux dates à l'intérieur du cadre.

- Les images sont sur une grille de 20 m (une pile Sentinel-2 locale rééchantillonnée ; le pas natif est de 10 m) agrandie 8 fois ; la barre blanche mesure 100 m. L'intervalle entre les deux dates est plus long que n'importe quelle fenêtre d'un produit radar : répondre pour l'intervalle montré, pas pour une période supposée.
- `label` : `change_visible`, `no_change_visible` ou `indeterminate` (nuage, ombre, résolution insuffisante). Ne jamais deviner.
- `source` : `human` si vous annotez vous-même (toute proposition automatique ou d'un agent doit porter `agent` ou `automated` : elle sera comptée à part).
- `blind_to_radar` : `true` seulement si vous n'avez consulté aucun produit radar ni aucune carte de résultats de ce projet ; sinon `false`.
- Ne pas modifier `packet_id` ni `unit_fingerprint` ; `annotator` : votre nom (déclaré dans `annotation_meta.json`) ; `annotated_utc` : date ISO.
- Compléter `annotation_meta_template.json` en `annotation_meta.json` (booléens JSON `true`/`false`, pas des chaînes ; conserver `packet_id` et `packet_manifest_sha256`).
- Une seule personne annote par évaluation. Une seconde annotation indépendante éventuelle est évaluée séparément et leur accord est rapporté ; rien n'est fusionné automatiquement. Une unité laissée sans réponse est une non-réponse, comptée et bornée dans l'analyse (voir le protocole).
- Ne pas chercher à deviner pourquoi une unité figure dans la liste ; l'ordre est aléatoire.

Ce dossier ne doit être transmis à personne sans l'accord du porteur du projet.

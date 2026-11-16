# Grille de décision (revue du périmètre)

Pour chaque segment de `boundary_segments_to_check.geojson` (environ 1 km), sur les images datées de `imagery/` :

| Décision | Quand la choisir |
|---|---|
| `follows_a_visible_limit` | le trait suit une limite visible (talus, bord de fosse, clôture, route, changement net de surface) |
| `inside_the_visible_limit` | la limite visible est à l'extérieur du trait (la mine déborde) |
| `outside_the_visible_limit` | la limite visible est à l'intérieur du trait |
| `no_visible_limit` | aucune limite visible à cette résolution (20 m) : ne pas deviner |
| `cannot_decide` | nuages, ombre, imagerie insuffisante |

Renseigner l'erreur de position estimée en mètres quand elle est lisible. Relever aussi les classes de `classes_to_survey.json`.
Les parcelles OSM industrielles hors contour (2020) ont une sémantique non confirmée : les décrire, ne pas les rattacher d'office à la mine.

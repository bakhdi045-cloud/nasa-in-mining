# Dossier de revue du périmètre — Benguerir OCP

**État actuel : `historical_map`, revue humaine en attente.** Ce dossier prépare la revue ; il ne contient aucune limite dessinée par l'agent.

- `working_outline.geojson` : contour de travail = carte OSM 2020 inchangée ; `imagery/` : 3 scènes Sentinel-2 datées (les plus récentes claires) avec le contour tracé ; `imagery_sources.json` : sources, droits, limites de résolution.
- `boundary_segments_to_check.geojson` : segments de ~1 km classés selon le contraste de luminosité de part et d'autre du bord (indice automatique des secteurs où le contour pourrait ne pas suivre une limite visible).
- `osm_industrial_parcels_outside_outline_2020.geojson` : parcelles OSM 2020 hors contour, sémantique non confirmée.
- `classes_to_survey.json`, `decision_grid.md`, `review_form.json`.

Fichiers : `REVIEWER_PACKAGE.json` liste exactement ce qu'un relecteur recevrait (aucun résultat radar, aucune zone signalée) ; `REQUESTS_TO_OPERATOR.md` est un brouillon pour le porteur du projet (non envoyé).

Limites : résolution de 20 m (pas d'imagerie très haute résolution locale), aucun relevé de terrain, aucun avis de l'opérateur. Une imagerie plus fine et datée, et un relecteur indépendant, sont nécessaires pour `remote_sensing_reviewed` ; une confirmation écrite d'OCP/UM6P pour `operator_confirmed`. Rien n'a été envoyé à OCP, à l'UM6P ou à un tiers.

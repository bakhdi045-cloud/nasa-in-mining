# Ce que seul le porteur du projet ou des personnes extérieures peuvent fournir

Rien de ce qui suit n'a été envoyé, demandé ni simulé. Site : Benguerir OCP uniquement. L'étude reste exploratoire.

## A. Décisions du porteur du projet

1. Autoriser (ou non) la transmission du **paquet annotateur** (`annotator_package.zip`, identifiant dans `output/annotation/annotator/PACKET_MANIFEST.json`) à une personne indépendante, et choisir cette personne.
2. Décider si des produits à **30 m** (Landsat / HLS L30) sont acceptables pour des unités de 60 m (2 × 2 pixels) : amendement de protocole nécessaire, avec justification de la taille des unités.
3. Autoriser l'envoi du brouillon `boundary/review_packet/REQUESTS_TO_OPERATOR.md` à OCP / UM6P, ou le modifier.
4. Autoriser un accès **Landsat Collection 2 Level-2** (EarthExplorer avec compte, ou AWS à la charge du demandeur) : non disponible ici, rien n'a été acheté ni créé.

## B. Éléments à obtenir de personnes extérieures

| Besoin | De qui | Pourquoi | Fichier de référence |
|---|---|---|---|
| Relecteur indépendant et aveugle (≥ 30 unités déterminées par classe, ≥ 3 groupes) | un relecteur n'appartenant pas à l'équipe | seule voie vers une référence | `output/annotation/annotator/` |
| Images datées à ≤ 3,0 jours de deux acquisitions radar, ≥ 3 fenêtres hors développement | OCP / UM6P / fournisseur d'imagerie (sans achat sans accord) | constituer un lot strict de réserve | `optical_inventory/INVENTORY.md` |
| Contour autorisé ou confirmation écrite du contour | contact habilité OCP / UM6P | `operator_confirmed` | `boundary/review_packet/` |
| Revue du contour sur imagerie datée | relecteur indépendant | `remote_sensing_reviewed` | `boundary/review_packet/REVIEWER_PACKAGE.json` |
| Calendrier des opérations, pluie et arrosage aux dates radar | OCP | explications alternatives | `REQUESTS_TO_OPERATOR.md` |
| RCID des acquisitions GCOV (mode concerné par le résidu d'environ 1 dB avant le 12 novembre 2026) | support ASF / NISAR | calibration | `docs/SURFACE_STUDY.md` |

## C. Vérifications techniques restant à faire par une personne

- Lire le **tableau 4 du Guide HLS v2** (image) pour confirmer la disposition des bits du Fmask ; le diagnostic actuel s'appuie sur un miroir tiers.
- Rejouer `npm ci`, Vitest et Playwright dans un clone vierge ; test avec un lecteur d'écran.

## D. Fichiers qu'un relecteur recevrait

- **Annotation** : le contenu de `annotator_package.zip` seulement (`PACKET_MANIFEST.json`, `units.geojson`, `annotation_form.csv`, `annotation_meta_template.json`, `INSTRUCTIONS.md`, `chips/`). Jamais `analyst/`, ni `study.json`, ni une carte radar.
- **Périmètre** : les fichiers listés dans `boundary/review_packet/REVIEWER_PACKAGE.json` ; jamais de résultat radar ni de zone signalée.

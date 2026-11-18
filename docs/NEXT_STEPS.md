# Suite (mise à jour du 16 novembre 2026)

État : l'étude de surface (contrat 3.1, protocole 1.1.0) est calculée sur les données accessibles ; la **validation** reste en attente de
preuves externes qu'aucun calcul ne remplace. Ordre :

1. **Ne jamais utiliser les anciens paquets.** `20261116T131850Z` (strate lisible dans les identifiants) et `20261116T151130Z` (identifiants non liés aux scènes, dates, images) n'ont jamais été remis et n'ont aucune réponse : tout formulaire construit dessus est refusé. Le paquet courant, figé, est
   `cases/benguerir-surface-study/packets/<packet_id>/` (copie dans `output/annotation/annotator/` et `annotator_package.zip`) ; le dossier `analyst/` ne se transmet jamais.
2. **Constat d'insuffisance étayé et délimité** ([inventaire optique](../cases/benguerir-surface-study/optical_inventory/INVENTORY.md), qualité mesurée par produit, protocole 1.3.1) : groupes stricts de réserve au catalogue **4**, possibles **2**, confirmés **1**, pour **3** requis. Aucun lot strict à trois groupes n'est constitué et il ne peut pas l'être avec ces catalogues, cette période et cette emprise,
   même si les désaccords de masque entre produits d'une même acquisition étaient tranchés au mieux. Il faut des images ou observations **datées à ≤ 3,0 jours de deux acquisitions radar** pour au moins trois fenêtres hors développement, sans acquisition partagée ; les scènes « après » physiquement absentes ne se rattrapent pas. Un plan exploratoire séparé (155 unités, 3 groupes) peut tester le dispositif ; il n'est pas une réserve stricte.
3. **Annotation indépendante en aveugle (sur instruction du porteur du projet).** Voir [HUMAN_INPUTS_NEEDED.md](HUMAN_INPUTS_NEEDED.md) : une personne indépendante remplit `annotation_form.csv` et `annotation_meta.json` (booléens JSON, annotateurs déclarés, `packet_id` et empreinte du manifeste conservés).
4. **Périmètre récent.** Dossier de revue prêt : `cases/benguerir-surface-study/boundary/review_packet/` (`REVIEWER_PACKAGE.json` liste ce qu'un relecteur reçoit ; `REQUESTS_TO_OPERATOR.md` est un brouillon non envoyé). `remote_sensing_reviewed` exige une vraie revue, `operator_confirmed` une vraie confirmation écrite ; le code refuse ces états sans leurs champs.
5. **Demande d'observations au site (préparée, non envoyée).** Contour autorisé ; images datées ; calendrier des
   opérations sur Z1 et les zones retenues ; pluie et arrosage aux dates radar (17 juin → 15 octobre 2026). Ne contacter
   OCP ou l'UM6P qu'avec l'accord de la personne qui porte le projet.
6. **RCID des acquisitions.** Le RCID n'est pas dans les métadonnées GCOV : demander à l'ASF / au support NISAR si les
   acquisitions « 4005 / DHDH » de la trace 44 ascendante et 23 descendante font partie des modes dégradés avant le
   12 novembre 2026 (≈ 1 dB). Retraiter avec les produits revalidés (campagne annoncée pour début 2027).
7. **Produits validés sur la période principale** : réinterroger `NISAR_L2_GCOV_V1` et `NISAR_L2_GUNW_V1` ; GCOV validé
   existe seulement à partir du 25 octobre (P05036), à garder dans une analyse séparée.
8. **Optique d'automne** : peu de couples stricts après septembre (nuages aux dates radar) ; ajouter Landsat 8/9 ou
   d'autres images datées après vérification du catalogue, de la résolution et des dates.
9. **OPERA RTC-S1 (bande C)** : inventaire fait (`inventory/OPERA_L2_RTC-S1_V1_dedup.json`) ; télécharger et comparer
   seulement après les points 2–4, bande C contre bande C, jamais soustraite d'une valeur NISAR en bande L.
10. **Accessibilité** : test avec lecteur d'écran (NVDA, VoiceOver) en arabe et en français (non fait).

À ne pas faire avant une référence indépendante : interprétation de la LOS, classificateur minier, quantités
(minerai, teneur, volume, production), danger de digue, vitesse annuelle, déplacement vertical.

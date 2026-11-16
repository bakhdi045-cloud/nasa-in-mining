# Suite (mise à jour du 16 novembre 2026)

État : l'étude de surface (contrat 3.1, protocole 1.1.0) est calculée sur les données accessibles ; la **validation** reste en attente de
preuves externes qu'aucun calcul ne remplace. Ordre :

1. **Ne pas envoyer l'ancien paquet.** Le paquet de l'exécution 20261116T131850Z (identifiants contenant la strate) est impropre à une revue en aveugle. Le paquet actuel est dans
   `cases/benguerir-surface-study/output/annotation/annotator/` (archive `annotator_package.zip`) ; le dossier `analyst/` ne doit pas être transmis.
2. **Rendre l'évaluation possible avant de chercher des annotateurs.** Aucun lot ne peut aujourd'hui étayer une validation : il n'existe aucun couple Sentinel-2 strict hors fenêtres de développement
   (strict·réserve = 0 groupe sur 3 requis). Il faut soit des **images optiques datées supplémentaires** (Landsat 8/9 ou autres, vérifiées avant usage) couvrant au moins trois fenêtres radar non utilisées au
   développement avec des dates à ≤ 3 jours, soit des **observations de site** datées. Chaque besoin est listé fenêtre par fenêtre dans `annotation/analyst/eligibility.csv`.
3. **Annotation indépendante en aveugle (sur instruction du porteur du projet).** Une personne indépendante remplit `annotation_form.csv` et `annotation_meta.json` (booléens JSON, annotateurs déclarés), puis
   `cases/benguerir-surface-study/annotations/` et `study-run`. Toute annotation faite sur l'ancien paquet est exclue. Le lot exploratoire·réserve peut être annoté pour l'exploration ; il ne peut pas être converti en validation.
4. **Périmètre récent.** Dossier prêt : `cases/benguerir-surface-study/boundary/review_packet/`. Remplir `boundary/boundary_review_input.json` (relecteur, dates, imagerie, preuves) pour `remote_sensing_reviewed`, ou la
   confirmation écrite réelle d'un contact OCP/UM6P pour `operator_confirmed` ; le code refuse ces états sans ces champs. Les imageries disponibles ici ont 20 m de résolution : une imagerie plus fine et datée aide la revue.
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

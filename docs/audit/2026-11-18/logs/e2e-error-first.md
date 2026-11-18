# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: journey.spec.ts >> accessibility and keyboard in fr
- Location: e2e\journey.spec.ts:22:3

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: locator('.kpi--lead .value__num')
Expected: visible
Timeout: 5000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" locator('.kpi--lead .value__num') with timeout 5000ms
  - waiting for locator('.kpi--lead .value__num')

```

```yaml
- banner:
  - link "Aller au contenu":
    - /url: "#main"
  - paragraph: NASA in Mining
  - group "Langue":
    - button "Français" [pressed]
    - button "English"
    - button "العربية"
  - text: Exécution
  - combobox "Exécution":
    - option "20261116T105616Z"
    - option "20261115T150945Z (publiée)" [selected]
    - option "20261115T145514Z"
    - option "20261115T144948Z"
  - button "Imprimer le rapport"
  - 'heading "Mine de Benguerir : où la cohérence radar est-elle faible par rapport aux terrains témoins ?" [level=1]'
  - paragraph: Étude exploratoire NISAR · cohérence interférométrique L-bande, juin–octobre 2026
  - paragraph: "Étude exploratoire calculée : associations entre observations, limites explicites, aucune validation de terrain"
  - list "Étude":
    - listitem: Données réelles (NISAR provisoire)
    - listitem: Traitement partiel
    - listitem: "Localisation des faibles cohérences : Associé à une observation indépendante"
    - listitem: Exécution 20261115T150945Z
  - navigation "Étude":
    - list:
      - listitem:
        - link "Question":
          - /url: "#step-question"
      - listitem:
        - link "Site et données":
          - /url: "#step-site"
      - listitem:
        - link "Observations":
          - /url: "#step-observations"
      - listitem:
        - link "Qualité et preuves":
          - /url: "#step-quality"
      - listitem:
        - link "Vérifications suivantes":
          - /url: "#step-next"
- group "Vue":
  - button "Étude de surface (NISAR GCOV)"
  - button "Cas historique v2 (cohérence)" [pressed]
- main:
  - region "Question":
    - heading "Question" [level=2]
    - paragraph: Pour chaque paire d'acquisitions NISAR, quelles parties du périmètre cartographié de la mine présentent une cohérence plus faible que celle des terrains témoins de la même paire ?
    - paragraph: faible cohérence relative au témoin
    - paragraph: La cohérence interférométrique (0 à 1) mesure la ressemblance des deux échos radar d'un même pixel. Elle est élevée quand la réponse de la surface est restée stable entre les deux dates et baisse quand cette réponse varie. Ce n'est pas une proportion de surface « identique » ou « changée ».
    - paragraph: Une cohérence faible peut venir de remaniements de surface (excavation, dépôt, circulation), de l'humidité, de la végétation, du bruit de mesure (signal faible, nombre de visées), de la géométrie de visée (pentes, ombre, repliement) ou des propriétés propres de la surface. L'observable compare chaque pixel au témoin de la même paire ; il ne mesure pas une baisse par rapport à un état antérieur du même pixel.
    - paragraph: Pour un analyste du suivi environnemental ou du contrôle minier qui doit choisir où et quand vérifier l'activité de surface.
    - heading "Ce que l'étude mesure" [level=3]
    - paragraph: "Pour chaque paire : la surface et la part du périmètre sous le seuil du témoin, à trois seuils et avec plusieurs témoins ; la part réellement observée ; la répétition sur des fenêtres comparables ; l'association avec l'autre orbite et avec Sentinel-2, avec effectifs et intervalles."
    - heading "Ce qu'elle ne mesure pas" [level=3]
    - paragraph: Le minerai, sa teneur, la production, un volume extrait, la cause d'une faible cohérence, une baisse temporelle du même pixel ou un risque de rupture.
  - region "Site et données":
    - heading "Site et données" [level=2]
    - paragraph: Carrière à ciel ouvert de phosphate au nord-est de Benguerir (Maroc), exploitée par bandes.
    - term: Périmètre étudié
    - definition: Emprise d'usage « carrière » cartographiée dans OpenStreetMap (élément 638354631, version du 10 févr. 2020), 39,55 km². Ni concession, ni limite légale, ni emprise exploitée en 2026.
    - term: Anneau témoin
    - definition: "Terrains entre 1 et 4 km du périmètre, zones bâties, industrielles, militaires et autres carrières exclues : 146,46 km². Référence de même date et même géométrie, non réputée stable. Le seuil est calibré sur une moitié du témoin (damier de blocs de 1 km) et contrôlé sur l'autre moitié."
    - term: Parcelles cartographiées hors périmètre
    - definition: "Parcelles OSM de 2020 hors du polygone de carrière : 2,39 km², analysées à part. Leur statut d'exploitation n'est pas connu."
    - term: Acquisitions radar
    - definition: 17 paires interférométriques GUNW (CRID P05023, produits provisoires) sur deux géométries de visée, du 17 juin 2026 au 15 oct. 2026.
    - term: Observations optiques
    - definition: "41 scènes Sentinel-2 L2A (tuile 29SPR) lues, recherche complète (83 résultats). 26 scènes sont assez claires dans le périmètre et le témoin ; dernière scène utilisable : 1 nov. 2026."
    - group: Versions de périmètre examinées
    - table "Acquisitions radar":
      - caption: Acquisitions radar
      - rowgroup:
        - row "Géométrie Dates (UTC) Durée État Motif":
          - columnheader "Géométrie"
          - columnheader "Dates (UTC)"
          - columnheader "Durée"
          - columnheader "État"
          - columnheader "Motif"
      - rowgroup:
        - row "Ascendante (matin) 17 juin, 05:46 UTC → 29 juin, 05:46 UTC 12 j Analysée":
          - cell "Ascendante (matin)"
          - cell "17 juin, 05:46 UTC → 29 juin, 05:46 UTC":
            - button "17 juin, 05:46 UTC → 29 juin, 05:46 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
        - row "Ascendante (matin) 29 juin, 05:46 UTC → 11 juil., 05:46 UTC 12 j Analysée":
          - cell "Ascendante (matin)"
          - cell "29 juin, 05:46 UTC → 11 juil., 05:46 UTC":
            - button "29 juin, 05:46 UTC → 11 juil., 05:46 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
        - row "Ascendante (matin) 11 juil., 05:46 UTC → 23 juil., 05:46 UTC 12 j Analysée":
          - cell "Ascendante (matin)"
          - cell "11 juil., 05:46 UTC → 23 juil., 05:46 UTC":
            - button "11 juil., 05:46 UTC → 23 juil., 05:46 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
        - row "Ascendante (matin) 23 juil., 05:46 UTC → 16 août, 05:46 UTC 24 j Analysée":
          - cell "Ascendante (matin)"
          - cell "23 juil., 05:46 UTC → 16 août, 05:46 UTC":
            - button "23 juil., 05:46 UTC → 16 août, 05:46 UTC"
          - cell "24 j"
          - cell "Analysée"
          - cell
        - row "Ascendante (matin) 16 août, 05:46 UTC → 28 août, 05:46 UTC 12 j Analysée":
          - cell "Ascendante (matin)"
          - cell "16 août, 05:46 UTC → 28 août, 05:46 UTC":
            - button "16 août, 05:46 UTC → 28 août, 05:46 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
        - row "Ascendante (matin) 28 août, 05:46 UTC → 9 sept., 05:46 UTC 12 j Analysée":
          - cell "Ascendante (matin)"
          - cell "28 août, 05:46 UTC → 9 sept., 05:46 UTC":
            - button "28 août, 05:46 UTC → 9 sept., 05:46 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
        - row "Ascendante (matin) 9 sept., 05:46 UTC → 21 sept., 05:46 UTC 12 j Analysée":
          - cell "Ascendante (matin)"
          - cell "9 sept., 05:46 UTC → 21 sept., 05:46 UTC":
            - button "9 sept., 05:46 UTC → 21 sept., 05:46 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
        - row "Ascendante (matin) 21 sept., 05:46 UTC → 3 oct., 05:46 UTC 12 j Analysée":
          - cell "Ascendante (matin)"
          - cell "21 sept., 05:46 UTC → 3 oct., 05:46 UTC":
            - button "21 sept., 05:46 UTC → 3 oct., 05:46 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
        - row "Ascendante (matin) 3 oct., 05:46 UTC → 15 oct., 05:46 UTC 12 j Analysée":
          - cell "Ascendante (matin)"
          - cell "3 oct., 05:46 UTC → 15 oct., 05:46 UTC":
            - button "3 oct., 05:46 UTC → 15 oct., 05:46 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
        - row "Descendante (soir) 27 juin, 19:20 UTC → 9 juil., 19:20 UTC 12 j Analysée":
          - cell "Descendante (soir)"
          - cell "27 juin, 19:20 UTC → 9 juil., 19:20 UTC":
            - button "27 juin, 19:20 UTC → 9 juil., 19:20 UTC" [pressed]
          - cell "12 j"
          - cell "Analysée"
          - cell
        - row "Descendante (soir) 9 juil., 19:20 UTC → 21 juil., 19:19 UTC 12 j Analysée":
          - cell "Descendante (soir)"
          - cell "9 juil., 19:20 UTC → 21 juil., 19:19 UTC":
            - button "9 juil., 19:20 UTC → 21 juil., 19:19 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
        - row "Descendante (soir) 21 juil., 19:19 UTC → 14 août, 19:19 UTC 24 j Analysée":
          - cell "Descendante (soir)"
          - cell "21 juil., 19:19 UTC → 14 août, 19:19 UTC":
            - button "21 juil., 19:19 UTC → 14 août, 19:19 UTC"
          - cell "24 j"
          - cell "Analysée"
          - cell
        - row "Descendante (soir) 14 août, 19:19 UTC → 26 août, 19:19 UTC 12 j Analysée":
          - cell "Descendante (soir)"
          - cell "14 août, 19:19 UTC → 26 août, 19:19 UTC":
            - button "14 août, 19:19 UTC → 26 août, 19:19 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
        - 'row "Descendante (soir) 26 août, 19:19 UTC → 7 sept., 19:19 UTC 12 j Écartée par le contrôle de cohérence product mask: secondary acquisition (2026-09-07) marked invalid on 100% of the analysed zones"':
          - cell "Descendante (soir)"
          - cell "26 août, 19:19 UTC → 7 sept., 19:19 UTC"
          - cell "12 j"
          - cell "Écartée par le contrôle de cohérence"
          - 'cell "product mask: secondary acquisition (2026-09-07) marked invalid on 100% of the analysed zones"'
        - 'row "Descendante (soir) 7 sept., 19:19 UTC → 19 sept., 19:19 UTC 12 j Écartée par le contrôle de cohérence product mask: reference acquisition (2026-09-07) marked invalid on 100% of the analysed zones"':
          - cell "Descendante (soir)"
          - cell "7 sept., 19:19 UTC → 19 sept., 19:19 UTC"
          - cell "12 j"
          - cell "Écartée par le contrôle de cohérence"
          - 'cell "product mask: reference acquisition (2026-09-07) marked invalid on 100% of the analysed zones"'
        - row "Descendante (soir) 19 sept., 19:19 UTC → 1 oct., 19:19 UTC 12 j Analysée":
          - cell "Descendante (soir)"
          - cell "19 sept., 19:19 UTC → 1 oct., 19:19 UTC":
            - button "19 sept., 19:19 UTC → 1 oct., 19:19 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
        - row "Descendante (soir) 1 oct., 19:19 UTC → 13 oct., 19:19 UTC 12 j Analysée":
          - cell "Descendante (soir)"
          - cell "1 oct., 19:19 UTC → 13 oct., 19:19 UTC":
            - button "1 oct., 19:19 UTC → 13 oct., 19:19 UTC"
          - cell "12 j"
          - cell "Analysée"
          - cell
  - complementary:
    - region "Carte du périmètre et des résultats"
    - group "Résultat affiché":
      - text: Résultat affiché
      - radio "Faible cohérence relative au témoin" [checked]
      - text: Faible cohérence relative au témoin
      - radio "Cohérence de la paire"
      - text: Cohérence de la paire
      - radio "Changement optique Sentinel-2 au-dessus du seuil du témoin" [disabled]
      - text: Changement optique Sentinel-2 au-dessus du seuil du témoin
      - radio "Déplacement LOS (calculé, non interprété)"
      - text: Déplacement LOS (calculé, non interprété)
      - radio "Répétition (paires de 12 jours)"
      - text: Répétition (paires de 12 jours)
      - radio "Nombre de paires observées"
      - text: Nombre de paires observées
      - radio "Aucun"
      - text: Aucun
    - group "Fond":
      - text: Fond
      - radio "Sentinel-2 (2026-06-04)"
      - text: Sentinel-2 (2026-06-04)
      - radio "Sentinel-2 (2026-11-01)" [checked]
      - text: Sentinel-2 (2026-11-01)
      - radio "OpenStreetMap (en ligne)"
      - text: OpenStreetMap (en ligne)
      - paragraph: "Le fond date du 1 nov. 2026, en dehors de la paire (27 juin 2026 → 9 juil. 2026) : il ne représente pas la surface aux dates radar."
    - group "Légende":
      - paragraph: Légende
      - list:
        - listitem: Périmètre étudié
        - listitem: Anneau témoin
        - listitem: Parcelles hors périmètre
      - paragraph: Faible cohérence relative au témoin
      - list:
        - listitem: Sous le seuil du témoin
        - listitem: Non observé (masque produit, eau, anomalie)
      - paragraph: 27 juin 2026 → 9 juil. 2026 · Résolution 20 m
  - region "Observations":
    - heading "Observations" [level=2]
    - heading "Ce que montrent les données" [level=3]
    - list:
      - listitem: "Paires de 12 jours : le périmètre dépasse le taux du témoin évalué dans 13 paires sur 13, avec un intervalle entièrement au-dessus de 1 dans 2 ; rapport de 1,2 à 2,6 (médiane 2,0)."
      - listitem: "Paires de 24 jours : le périmètre dépasse le taux du témoin évalué dans 2 paires sur 2, avec un intervalle entièrement au-dessus de 1 dans 1 ; rapport de 1,7 à 2,8 (médiane 2,2)."
      - listitem: "Selon le quantile du témoin : 0,5 % → 13/13 paires au-dessus du témoin (rapport médian 2,7) ; 1,0 % → 13/13 paires au-dessus du témoin (rapport médian 2,0) ; 5,0 % → 0/13 paires au-dessus du témoin (rapport médian 0,8). Recouvrement médian des zones avec 0,5 % : 0,74 ; avec 5 % : 0,54."
      - listitem: "Selon le témoin (quantile 1 %) : Anneau 1–4 km → 13/13 (rapport médian 2,0) ; Anneau 2–4 km → 13/13 (rapport médian 1,9) ; Anneau, sol nu ou végétation clairsemée (WorldCover 2021) → 13/13 (rapport médian 2,4) ; Anneau, cultures (WorldCover 2021) → 11/13 (rapport médian 1,8)."
      - listitem: "Le taux de l'anneau 1–2 km (médiane 0,62 %) est plus faible que celui de l'anneau 2–4 km (1,27 %) : plus faible dans 13 paires sur 13. Les deux anneaux n'ont pas la même occupation du sol."
      - listitem: Les parcelles cartographiées hors périmètre ont une part sous le seuil de 2,19 % (médiane) contre 1,16 % pour le témoin évalué ; supérieure dans 10 paires sur 13. Leur statut d'exploitation reste inconnu.
      - listitem: "1 zone est sous le seuil dans au moins la moitié des paires observées des deux orbites : voir sa fiche de vérification."
    - list:
      - listitem: La cohérence dépend du bruit, de la géométrie de visée, de l'humidité, de la végétation et des propriétés de la surface, en plus des remaniements.
      - listitem: Les fenêtres durent 12 ou 24 jours ; elles ne sont pas mélangées dans les synthèses et la date exacte d'une variation reste inconnue.
    - text: Paire affichée
    - combobox "Paire affichée"
    - 'heading "Mesures dans le périmètre (profil principal : anneau, quantile 1 %)" [level=3]'
    - text: Surface sous le seuil
    - 'button "Surface sous le seuil: 0,464 km². D''où vient cette valeur ?"': 0,464 km²
    - text: Part de la surface observée
    - 'button "Part de la surface observée: 1,2 % [0,33 % – 2,29 %]. D''où vient cette valeur ?"': 1,2 % [0,33 % – 2,29 %]
    - text: Taux dans la moitié d'évaluation du témoin
    - 'button "Taux dans la moitié d''évaluation du témoin: 0,91 %. D''où vient cette valeur ?"': 0,91 %
    - text: Rapport au taux du témoin évalué
    - 'button "Rapport au taux du témoin évalué: ×1,29 [0,36 – 3,07]. D''où vient cette valeur ?"': ×1,29 [0,36 – 3,07]
    - text: Part du périmètre observée
    - 'button "Part du périmètre observée: 100,0 %. D''où vient cette valeur ?"': 100,0 %
    - text: Seuil de cohérence
    - 'button "Seuil de cohérence: 0,233. D''où vient cette valeur ?"': 0,233
    - paragraph: "Intervalle à 95 % par blocs de 1 000 m : 0,33 % – 2,29 %. Rapport : intervalle 0,36 – 3,07. Le taux de la moitié de calibration vaut environ le quantile choisi par construction : ce n'est pas une validation. (1,00 %)"
    - list:
      - listitem: L'observable est une faible cohérence relative au témoin de la même paire, pas une baisse mesurée sur le même pixel au cours du temps.
      - listitem: Le seuil est une règle de sélection relative au témoin, pas une probabilité d'excavation.
    - group:
      - heading "Sensibilité au seuil et au témoin (paire affichée)" [level=3]
    - 'figure "Part du périmètre sous le seuil, paire par paire Cercles : paires de 12 jours, reliées seulement quand les fenêtres se suivent. Losanges : paires de 24 jours, jamais reliées ni divisées par deux. Bandes hachurées : fenêtres non observées. Ligne grise : taux médian du témoin évalué. Descendante (soir) · T23 Ascendante (matin) · T44 Taux dans la moitié d''évaluation du témoin Écartée par le contrôle de cohérence"':
      - heading "Part du périmètre sous le seuil, paire par paire" [level=3]
      - paragraph: "Cercles : paires de 12 jours, reliées seulement quand les fenêtres se suivent. Losanges : paires de 24 jours, jamais reliées ni divisées par deux. Bandes hachurées : fenêtres non observées. Ligne grise : taux médian du témoin évalué."
      - list:
        - listitem: Descendante (soir) · T23
        - listitem: Ascendante (matin) · T44
        - listitem: Taux dans la moitié d'évaluation du témoin
        - listitem: Écartée par le contrôle de cohérence
      - group "Part du périmètre sous le seuil, paire par paire":
        - text: 0,0 % 3,3 % 6,5 % juil. août sept. oct.
        - 'button "Ascendante (matin), 17 juin 2026 → 29 juin 2026 (12 j) : 2,81 %"'
        - 'button "Ascendante (matin), 29 juin 2026 → 11 juil. 2026 (12 j) : 2,70 %"'
        - 'button "Ascendante (matin), 11 juil. 2026 → 23 juil. 2026 (12 j) : 3,06 %"'
        - 'button "Ascendante (matin), 23 juil. 2026 → 16 août 2026 (24 j) : 3,31 %"'
        - 'button "Ascendante (matin), 16 août 2026 → 28 août 2026 (12 j) : 2,71 %"'
        - 'button "Ascendante (matin), 28 août 2026 → 9 sept. 2026 (12 j) : 3,04 %"'
        - 'button "Ascendante (matin), 9 sept. 2026 → 21 sept. 2026 (12 j) : 2,68 %"'
        - 'button "Ascendante (matin), 21 sept. 2026 → 3 oct. 2026 (12 j) : 3,04 %"'
        - 'button "Ascendante (matin), 3 oct. 2026 → 15 oct. 2026 (12 j) : 2,60 %"'
        - 'button "Descendante (soir), 27 juin 2026 → 9 juil. 2026 (12 j) : 1,17 %" [pressed]'
        - 'button "Descendante (soir), 9 juil. 2026 → 21 juil. 2026 (12 j) : 1,53 %"'
        - 'button "Descendante (soir), 21 juil. 2026 → 14 août 2026 (24 j) : 1,60 %"'
        - 'button "Descendante (soir), 14 août 2026 → 26 août 2026 (12 j) : 1,25 %"'
        - 'button "Descendante (soir), 19 sept. 2026 → 1 oct. 2026 (12 j) : 1,77 %"'
        - 'button "Descendante (soir), 1 oct. 2026 → 13 oct. 2026 (12 j) : 1,22 %"'
      - group: Voir les valeurs en tableau
    - heading "Répétition sur les paires de 12 jours" [level=3]
    - paragraph: "Descendante (soir) · T23 : 5 paires ; chaque pixel du périmètre est observé de 5 à 5 fois. Sous le seuil au moins une fois : 1,43 km² ; dans au moins la moitié des paires observées (≥ 3) : 0,389 km² ; même calcul sur des paires sans acquisition commune : 0,435 km²."
    - paragraph: "Fenêtres non observées : 21 juil. 2026 → 14 août 2026 ; 26 août 2026 → 7 sept. 2026 ; 26 août 2026 → 19 sept. 2026 ; 7 sept. 2026 → 19 sept. 2026."
    - paragraph: "Ascendante (matin) · T44 : 8 paires ; chaque pixel du périmètre est observé de 8 à 8 fois. Sous le seuil au moins une fois : 2,84 km² ; dans au moins la moitié des paires observées (≥ 3) : 1,09 km² ; même calcul sur des paires sans acquisition commune : 0,927 km²."
    - paragraph: "Fenêtres non observées : 23 juil. 2026 → 16 août 2026."
    - heading "Zones de faible cohérence de la paire" [level=3]
    - paragraph: 6 zones connexes d'au moins 0,010 km² ; les 6 plus grandes sont listées. « Répétée » compte les autres paires de 12 jours de la même orbite où une zone recouvre au moins la moitié de la plus petite des deux.
    - table:
      - rowgroup:
        - row "Surface Position Cohérence médiane Répétée Conservée à 0,5 %":
          - columnheader "Surface"
          - columnheader "Position"
          - columnheader "Cohérence médiane"
          - columnheader "Répétée"
          - columnheader "Conservée à 0,5 %"
      - rowgroup:
        - row "0,246 km² Centrer la carte 32.2157° N, 7.8084° W 0,17 3 / 4 paires oui":
          - cell "0,246 km²"
          - cell "Centrer la carte 32.2157° N, 7.8084° W":
            - button "Centrer la carte 32.2157° N, 7.8084° W": 32.2157° N, 7.8084° W
          - cell "0,17"
          - cell "3 / 4 paires"
          - cell "oui"
        - row "0,022 km² Centrer la carte 32.2457° N, 7.8084° W 0,17 1 / 4 paires oui":
          - cell "0,022 km²"
          - cell "Centrer la carte 32.2457° N, 7.8084° W":
            - button "Centrer la carte 32.2457° N, 7.8084° W": 32.2457° N, 7.8084° W
          - cell "0,17"
          - cell "1 / 4 paires"
          - cell "oui"
        - row "0,020 km² Centrer la carte 32.2646° N, 7.8115° W 0,14 1 / 4 paires oui":
          - cell "0,020 km²"
          - cell "Centrer la carte 32.2646° N, 7.8115° W":
            - button "Centrer la carte 32.2646° N, 7.8115° W": 32.2646° N, 7.8115° W
          - cell "0,14"
          - cell "1 / 4 paires"
          - cell "oui"
        - row "0,019 km² Centrer la carte 32.2290° N, 7.7938° W 0,17 0 / 4 paires oui":
          - cell "0,019 km²"
          - cell "Centrer la carte 32.2290° N, 7.7938° W":
            - button "Centrer la carte 32.2290° N, 7.7938° W": 32.2290° N, 7.7938° W
          - cell "0,17"
          - cell "0 / 4 paires"
          - cell "oui"
        - row "0,016 km² Centrer la carte 32.2564° N, 7.8091° W 0,18 0 / 4 paires oui":
          - cell "0,016 km²"
          - cell "Centrer la carte 32.2564° N, 7.8091° W":
            - button "Centrer la carte 32.2564° N, 7.8091° W": 32.2564° N, 7.8091° W
          - cell "0,18"
          - cell "0 / 4 paires"
          - cell "oui"
        - row "0,016 km² Centrer la carte 32.2299° N, 7.7998° W 0,17 1 / 4 paires oui":
          - cell "0,016 km²"
          - cell "Centrer la carte 32.2299° N, 7.7998° W":
            - button "Centrer la carte 32.2299° N, 7.7998° W": 32.2299° N, 7.7998° W
          - cell "0,17"
          - cell "1 / 4 paires"
          - cell "oui"
  - region "Qualité et preuves":
    - heading "Qualité et preuves" [level=2]
    - heading "Niveau de preuve par observable" [level=3]
    - paragraph: "Échelle : calculé → recoupé entre orbites → associé à une observation indépendante → validé indépendamment (exige une observation de terrain)."
    - list:
      - listitem:
        - text: Localisation des faibles cohérences
        - strong: Associé à une observation indépendante
        - paragraph: "Critères : fenêtres appariées dont l'intervalle du rapport dépasse 1 : 5 (requis 3) ; comparaisons optiques strictes dont l'intervalle du rapport dépasse 1 : 3 (requis 3)"
        - paragraph: "Appuis : Exécution reproductible, manifeste et empreintes vérifiées à la lecture ; Contrôle de cohérence par paire (cohérence médiane, part valide, anomalies) ; Résultats à trois seuils et plusieurs témoins ; Association entre orbites sur fenêtres appariées ; Association avec Sentinel-2 en comparaison stricte"
        - paragraph: "Manque : Observation de terrain datée ; Produits NISAR validés ; Périmètre récent et sourcé"
      - listitem:
        - text: Déplacement en ligne de visée (LOS)
        - strong: Calculé
        - paragraph: "Critères : interprétation LOS reportée après les corrections"
        - paragraph: "Appuis : Bruit estimé dans l'anneau témoin"
        - paragraph: "Manque : Vérification locale du signe LOS ; Mesures GNSS ou nivellement ; Correction ionosphérique et troposphérique"
      - listitem:
        - text: Cause des faibles cohérences
        - strong: Non calculé
        - paragraph: "Manque : Observation de terrain datée ; Calendrier d'exploitation"
    - heading "Comparaison entre orbites sur fenêtres appariées" [level=3]
    - paragraph: Chaque paire ascendante de 12 jours est associée à la paire descendante dont la fenêtre la recouvre le plus (au moins 6 jours), une seule fois. Les deux ne voient pas exactement la même période.
    - paragraph: "5 fenêtres appariées entre orbites (3 paires sans partenaire) : Jaccard médian 0,35, rapport médian 42,4, intervalle au-dessus de 1 dans 5 fenêtres."
    - table:
      - rowgroup:
        - row "Paire ascendante Paire descendante Recouvrement Effectifs (les deux / A seul / B seul / aucun) B sous le seuil où A l'est Rapport [IC 95 %] Jaccard":
          - columnheader "Paire ascendante"
          - columnheader "Paire descendante"
          - columnheader "Recouvrement"
          - columnheader "Effectifs (les deux / A seul / B seul / aucun)"
          - columnheader "B sous le seuil où A l'est"
          - columnheader "Rapport [IC 95 %]"
          - columnheader "Jaccard"
      - rowgroup:
        - row "29 juin 2026 → 11 juil. 2026 27 juin 2026 → 9 juil. 2026 10,6 j 894 / 267 / 1775 / 95925 77,0 % ×42,4 [28,64 – 66,10] 0,304":
          - cell "29 juin 2026 → 11 juil. 2026":
            - button "29 juin 2026 → 11 juil. 2026"
          - cell "27 juin 2026 → 9 juil. 2026":
            - button "27 juin 2026 → 9 juil. 2026"
          - cell "10,6 j"
          - cell "894 / 267 / 1775 / 95925"
          - cell "77,0 %"
          - cell "×42,4 [28,64 – 66,10]"
          - cell "0,304"
        - row "11 juil. 2026 → 23 juil. 2026 9 juil. 2026 → 21 juil. 2026 10,6 j 1171 / 343 / 1851 / 95496 77,3 % ×40,7 [26,75 – 67,72] 0,348":
          - cell "11 juil. 2026 → 23 juil. 2026":
            - button "11 juil. 2026 → 23 juil. 2026"
          - cell "9 juil. 2026 → 21 juil. 2026":
            - button "9 juil. 2026 → 21 juil. 2026"
          - cell "10,6 j"
          - cell "1171 / 343 / 1851 / 95496"
          - cell "77,3 %"
          - cell "×40,7 [26,75 – 67,72]"
          - cell "0,348"
        - row "16 août 2026 → 28 août 2026 14 août 2026 → 26 août 2026 10,6 j 1024 / 211 / 1652 / 95974 82,9 % ×49,0 [32,27 – 76,13] 0,355":
          - cell "16 août 2026 → 28 août 2026":
            - button "16 août 2026 → 28 août 2026"
          - cell "14 août 2026 → 26 août 2026":
            - button "14 août 2026 → 26 août 2026"
          - cell "10,6 j"
          - cell "1024 / 211 / 1652 / 95974"
          - cell "82,9 %"
          - cell "×49,0 [32,27 – 76,13]"
          - cell "0,355"
        - row "21 sept. 2026 → 3 oct. 2026 19 sept. 2026 → 1 oct. 2026 10,6 j 1369 / 383 / 1641 / 95468 78,1 % ×46,2 [32,05 – 69,06] 0,403":
          - cell "21 sept. 2026 → 3 oct. 2026":
            - button "21 sept. 2026 → 3 oct. 2026"
          - cell "19 sept. 2026 → 1 oct. 2026":
            - button "19 sept. 2026 → 1 oct. 2026"
          - cell "10,6 j"
          - cell "1369 / 383 / 1641 / 95468"
          - cell "78,1 %"
          - cell "×46,2 [32,05 – 69,06]"
          - cell "0,403"
        - row "3 oct. 2026 → 15 oct. 2026 1 oct. 2026 → 13 oct. 2026 10,6 j 787 / 416 / 1787 / 95871 65,4 % ×35,8 [23,29 – 56,99] 0,263":
          - cell "3 oct. 2026 → 15 oct. 2026":
            - button "3 oct. 2026 → 15 oct. 2026"
          - cell "1 oct. 2026 → 13 oct. 2026":
            - button "1 oct. 2026 → 13 oct. 2026"
          - cell "10,6 j"
          - cell "787 / 416 / 1787 / 95871"
          - cell "65,4 %"
          - cell "×35,8 [23,29 – 56,99]"
          - cell "0,263"
    - heading "Comparaison avec Sentinel-2" [level=3]
    - paragraph: "Comparaison entre deux capteurs, pas une vérité terrain. Effectifs en pixels de 20 m observés par les deux capteurs dans le périmètre. Un rapport élevé peut reposer sur un faible recouvrement absolu : lire aussi les proportions et le Jaccard."
    - paragraph: "Comparaison stricte (≤ 3 j), 3 paires sur 15 : là où le radar est sous le seuil, 77,3 % des pixels montrent un changement optique (médiane), contre 9,71 % ailleurs ; rapport médian 8,3, intervalle au-dessus de 1 dans 3 paires. Les pixels radar sous le seuil contiennent 18,1 % des changements optiques du périmètre."
    - paragraph: "Comparaison exploratoire (≤ 8 j), 10 paires sur 15 : là où le radar est sous le seuil, 63,3 % des pixels montrent un changement optique (médiane), contre 2,63 % ailleurs ; rapport médian 32,5, intervalle au-dessus de 1 dans 10 paires. Les pixels radar sous le seuil contiennent 37,0 % des changements optiques du périmètre."
    - table "Comparaison principale stricte (scènes à 3 jours au plus de chaque date radar)":
      - caption: Comparaison principale stricte (scènes à 3 jours au plus de chaque date radar)
      - rowgroup:
        - row "Paire radar Scènes optiques (écart) Observé par les deux Effectifs (les deux / radar seul / optique seul / aucun) Optique là où radar sous seuil Optique ailleurs Rapport [IC 95 %] Jaccard Rapport si SCL 7 inclus Hypothèses spectrales (pixels communs)":
          - columnheader "Paire radar"
          - columnheader "Scènes optiques (écart)"
          - columnheader "Observé par les deux"
          - columnheader "Effectifs (les deux / radar seul / optique seul / aucun)"
          - columnheader "Optique là où radar sous seuil"
          - columnheader "Optique ailleurs"
          - columnheader "Rapport [IC 95 %]"
          - columnheader "Jaccard"
          - columnheader "Rapport si SCL 7 inclus"
          - columnheader "Hypothèses spectrales (pixels communs)"
      - rowgroup:
        - 'row "17 juin 2026 → 29 juin 2026 (12 j) 14 juin 2026 (−2,8 j) / 29 juin 2026 (+0,2 j) 100 % 278 / 2502 / 145 / 95929 10,0 % 0,15 % Rapport [IC 95 %]: ×66,3 [37,63 – 152,72]. D''où vient cette valeur ? 0,095 ×66,3 humidification ou assèchement (hypothèse) 68 · végétation (hypothèse) 3 · variation de luminosité (sans cause attribuée) 207"':
          - cell "17 juin 2026 → 29 juin 2026 (12 j)":
            - button "17 juin 2026 → 29 juin 2026"
            - text: (12 j)
          - cell "14 juin 2026 (−2,8 j) / 29 juin 2026 (+0,2 j)"
          - cell "100 %"
          - cell "278 / 2502 / 145 / 95929"
          - cell "10,0 %"
          - cell "0,15 %"
          - 'cell "Rapport [IC 95 %]: ×66,3 [37,63 – 152,72]. D''où vient cette valeur ?"':
            - 'button "Rapport [IC 95 %]: ×66,3 [37,63 – 152,72]. D''où vient cette valeur ?"': ×66,3 [37,63 – 152,72]
          - cell "0,095"
          - cell "×66,3"
          - cell "humidification ou assèchement (hypothèse) 68 · végétation (hypothèse) 3 · variation de luminosité (sans cause attribuée) 207"
        - 'row "29 juin 2026 → 11 juil. 2026 (12 j) Pas de scène utilisable — after: no scene within 3 d; nearest usable scene 2026-07-14 (3.2 d)"':
          - cell "29 juin 2026 → 11 juil. 2026 (12 j)":
            - button "29 juin 2026 → 11 juil. 2026"
            - text: (12 j)
          - 'cell "Pas de scène utilisable — after: no scene within 3 d; nearest usable scene 2026-07-14 (3.2 d)"'
        - 'row "11 juil. 2026 → 23 juil. 2026 (12 j) Pas de scène utilisable — before: 1 scene(s) within 3 d, none usable (2026-07-09 clear fraction 0.29 in the study perimeter and 0.71 in the control (required 0.90 / 0.80)) | after: 1 scene(s) within 3 d, none usable (2026-07-24 clear fraction 0.50 in the study perimeter and 0.65 in the control (required 0.90 / 0.80))"':
          - cell "11 juil. 2026 → 23 juil. 2026 (12 j)":
            - button "11 juil. 2026 → 23 juil. 2026"
            - text: (12 j)
          - 'cell "Pas de scène utilisable — before: 1 scene(s) within 3 d, none usable (2026-07-09 clear fraction 0.29 in the study perimeter and 0.71 in the control (required 0.90 / 0.80)) | after: 1 scene(s) within 3 d, none usable (2026-07-24 clear fraction 0.50 in the study perimeter and 0.65 in the control (required 0.90 / 0.80))"'
        - 'row "23 juil. 2026 → 16 août 2026 (24 j) Pas de scène utilisable — before: no scene within 3 d; nearest usable scene 2026-07-16 (6.8 d)"':
          - cell "23 juil. 2026 → 16 août 2026 (24 j)":
            - button "23 juil. 2026 → 16 août 2026"
            - text: (24 j)
          - 'cell "Pas de scène utilisable — before: no scene within 3 d; nearest usable scene 2026-07-16 (6.8 d)"'
        - 'row "16 août 2026 → 28 août 2026 (12 j) 13 août 2026 (−2,8 j) / 28 août 2026 (+0,2 j) 100 % 2069 / 607 / 9340 / 86845 77,3 % 9,71 % Rapport [IC 95 %]: ×7,96 [6,01 – 9,93]. D''où vient cette valeur ? 0,172 ×7,96 humidification ou assèchement (hypothèse) 644 · végétation (hypothèse) 212 · variation de luminosité (sans cause attribuée) 610 · changement spectral faible 603"':
          - cell "16 août 2026 → 28 août 2026 (12 j)":
            - button "16 août 2026 → 28 août 2026"
            - text: (12 j)
          - cell "13 août 2026 (−2,8 j) / 28 août 2026 (+0,2 j)"
          - cell "100 %"
          - cell "2069 / 607 / 9340 / 86845"
          - cell "77,3 %"
          - cell "9,71 %"
          - 'cell "Rapport [IC 95 %]: ×7,96 [6,01 – 9,93]. D''où vient cette valeur ?"':
            - 'button "Rapport [IC 95 %]: ×7,96 [6,01 – 9,93]. D''où vient cette valeur ?"': ×7,96 [6,01 – 9,93]
          - cell "0,172"
          - cell "×7,96"
          - cell "humidification ou assèchement (hypothèse) 644 · végétation (hypothèse) 212 · variation de luminosité (sans cause attribuée) 610 · changement spectral faible 603"
        - 'row "28 août 2026 → 9 sept. 2026 (12 j) Pas de scène utilisable — after: no scene within 3 d; nearest usable scene 2026-09-12 (3.2 d)"':
          - cell "28 août 2026 → 9 sept. 2026 (12 j)":
            - button "28 août 2026 → 9 sept. 2026"
            - text: (12 j)
          - 'cell "Pas de scène utilisable — after: no scene within 3 d; nearest usable scene 2026-09-12 (3.2 d)"'
        - 'row "9 sept. 2026 → 21 sept. 2026 (12 j) Pas de scène utilisable — before: 1 scene(s) within 3 d, none usable (2026-09-07 clear fraction 0.00 in the study perimeter and 0.00 in the control (required 0.90 / 0.80))"':
          - cell "9 sept. 2026 → 21 sept. 2026 (12 j)":
            - button "9 sept. 2026 → 21 sept. 2026"
            - text: (12 j)
          - 'cell "Pas de scène utilisable — before: 1 scene(s) within 3 d, none usable (2026-09-07 clear fraction 0.00 in the study perimeter and 0.00 in the control (required 0.90 / 0.80))"'
        - 'row "21 sept. 2026 → 3 oct. 2026 (12 j) Pas de scène utilisable — before: no scene within 3 d; nearest usable scene 2026-09-17 (3.8 d) | after: 1 scene(s) within 3 d, none usable (2026-10-04 clear fraction 0.01 in the study perimeter and 0.04 in the control (required 0.90 / 0.80))"':
          - cell "21 sept. 2026 → 3 oct. 2026 (12 j)":
            - button "21 sept. 2026 → 3 oct. 2026"
            - text: (12 j)
          - 'cell "Pas de scène utilisable — before: no scene within 3 d; nearest usable scene 2026-09-17 (3.8 d) | after: 1 scene(s) within 3 d, none usable (2026-10-04 clear fraction 0.01 in the study perimeter and 0.04 in the control (required 0.90 / 0.80))"'
        - 'row "3 oct. 2026 → 15 oct. 2026 (12 j) Pas de scène utilisable — before: 1 scene(s) within 3 d, none usable (2026-10-02 clear fraction 0.70 in the study perimeter and 0.79 in the control (required 0.90 / 0.80)) | after: 1 scene(s) within 3 d, none usable (2026-10-17 clear fraction 0.86 in the study perimeter and 0.94 in the control (required 0.90 / 0.80))"':
          - cell "3 oct. 2026 → 15 oct. 2026 (12 j)":
            - button "3 oct. 2026 → 15 oct. 2026"
            - text: (12 j)
          - 'cell "Pas de scène utilisable — before: 1 scene(s) within 3 d, none usable (2026-10-02 clear fraction 0.70 in the study perimeter and 0.79 in the control (required 0.90 / 0.80)) | after: 1 scene(s) within 3 d, none usable (2026-10-17 clear fraction 0.86 in the study perimeter and 0.94 in the control (required 0.90 / 0.80))"'
        - 'row "27 juin 2026 → 9 juil. 2026 (12 j) Pas de scène utilisable — after: no scene within 3 d; nearest usable scene 2026-07-14 (4.7 d)"':
          - cell "27 juin 2026 → 9 juil. 2026 (12 j)":
            - button "27 juin 2026 → 9 juil. 2026"
            - text: (12 j)
          - 'cell "Pas de scène utilisable — after: no scene within 3 d; nearest usable scene 2026-07-14 (4.7 d)"'
        - 'row "9 juil. 2026 → 21 juil. 2026 (12 j) Pas de scène utilisable — before: 1 scene(s) within 3 d, none usable (2026-07-09 clear fraction 0.29 in the study perimeter and 0.71 in the control (required 0.90 / 0.80)) | after: 1 scene(s) within 3 d, none usable (2026-07-24 clear fraction 0.50 in the study perimeter and 0.65 in the control (required 0.90 / 0.80))"':
          - cell "9 juil. 2026 → 21 juil. 2026 (12 j)":
            - button "9 juil. 2026 → 21 juil. 2026"
            - text: (12 j)
          - 'cell "Pas de scène utilisable — before: 1 scene(s) within 3 d, none usable (2026-07-09 clear fraction 0.29 in the study perimeter and 0.71 in the control (required 0.90 / 0.80)) | after: 1 scene(s) within 3 d, none usable (2026-07-24 clear fraction 0.50 in the study perimeter and 0.65 in the control (required 0.90 / 0.80))"'
        - 'row "21 juil. 2026 → 14 août 2026 (24 j) Pas de scène utilisable — before: 1 scene(s) within 3 d, none usable (2026-07-19 clear fraction 0.26 in the study perimeter and 0.39 in the control (required 0.90 / 0.80)) | after: no scene within 3 d; nearest usable scene 2026-08-18 (3.7 d)"':
          - cell "21 juil. 2026 → 14 août 2026 (24 j)":
            - button "21 juil. 2026 → 14 août 2026"
            - text: (24 j)
          - 'cell "Pas de scène utilisable — before: 1 scene(s) within 3 d, none usable (2026-07-19 clear fraction 0.26 in the study perimeter and 0.39 in the control (required 0.90 / 0.80)) | after: no scene within 3 d; nearest usable scene 2026-08-18 (3.7 d)"'
        - 'row "14 août 2026 → 26 août 2026 (12 j) 13 août 2026 (−1,3 j) / 28 août 2026 (+1,7 j) 100 % 1082 / 153 / 10327 / 87299 87,6 % 10,58 % Rapport [IC 95 %]: ×8,28 [6,78 – 10,16]. D''où vient cette valeur ? 0,094 ×8,28 humidification ou assèchement (hypothèse) 410 · végétation (hypothèse) 111 · variation de luminosité (sans cause attribuée) 298 · changement spectral faible 263"':
          - cell "14 août 2026 → 26 août 2026 (12 j)":
            - button "14 août 2026 → 26 août 2026"
            - text: (12 j)
          - cell "13 août 2026 (−1,3 j) / 28 août 2026 (+1,7 j)"
          - cell "100 %"
          - cell "1082 / 153 / 10327 / 87299"
          - cell "87,6 %"
          - cell "10,58 %"
          - 'cell "Rapport [IC 95 %]: ×8,28 [6,78 – 10,16]. D''où vient cette valeur ?"':
            - 'button "Rapport [IC 95 %]: ×8,28 [6,78 – 10,16]. D''où vient cette valeur ?"': ×8,28 [6,78 – 10,16]
          - cell "0,094"
          - cell "×8,28"
          - cell "humidification ou assèchement (hypothèse) 410 · végétation (hypothèse) 111 · variation de luminosité (sans cause attribuée) 298 · changement spectral faible 263"
        - 'row "19 sept. 2026 → 1 oct. 2026 (12 j) Pas de scène utilisable — after: 2 scene(s) within 3 d, none usable (2026-10-02 clear fraction 0.70 in the study perimeter and 0.79 in the control (required 0.90 / 0.80); 2026-10-04 clear fraction 0.01 in the study perimeter and 0.04 in the control (required 0.90 / 0.80))"':
          - cell "19 sept. 2026 → 1 oct. 2026 (12 j)":
            - button "19 sept. 2026 → 1 oct. 2026"
            - text: (12 j)
          - 'cell "Pas de scène utilisable — after: 2 scene(s) within 3 d, none usable (2026-10-02 clear fraction 0.70 in the study perimeter and 0.79 in the control (required 0.90 / 0.80); 2026-10-04 clear fraction 0.01 in the study perimeter and 0.04 in the control (required 0.90 / 0.80))"'
        - 'row "1 oct. 2026 → 13 oct. 2026 (12 j) Pas de scène utilisable — before: no scene within 3 d; nearest usable scene 2026-09-22 (9.3 d) | after: no scene within 3 d; nearest usable scene 2026-10-22 (8.7 d)"':
          - cell "1 oct. 2026 → 13 oct. 2026 (12 j)":
            - button "1 oct. 2026 → 13 oct. 2026"
            - text: (12 j)
          - 'cell "Pas de scène utilisable — before: no scene within 3 d; nearest usable scene 2026-09-22 (9.3 d) | after: no scene within 3 d; nearest usable scene 2026-10-22 (8.7 d)"'
    - group: Comparaison exploratoire (jusqu'à 8 jours), séparée de la précédente
    - list:
      - listitem: "Sentinel-2 est un second capteur : une association indique que les deux capteurs voient une variation au même endroit, pas qu'une détection minière est exacte."
      - listitem: Les lectures spectrales (humidité, végétation, luminosité) sont des hypothèses à règles simples, non calibrées.
    - heading "Déplacement LOS (rapporté, non interprété)" [level=3]
    - paragraph: LOS calculée pour 15 paires ; bruit du témoin de 0,4 à 6,8 cm ; les centiles 5–95 du périmètre restent dans ±3σ pour 15 paires. Aucune interprétation n'est faite.
    - list:
      - listitem: "La LOS est calculée sans correction atmosphérique ni vérification du signe : elle n'est pas interprétée."
    - heading "Paires écartées et fenêtres longues" [level=3]
    - list:
      - listitem: "2 paires écartées, motifs : product mask: reference acquisition (2026-09-07) marked invalid on 100% of the analysed zones ; product mask: secondary acquisition (2026-09-07) marked invalid on 100% of the analysed zones. Leurs fenêtres restent non observées."
      - listitem: "2 paires de 24 jours (2026-07-23/2026-08-16, 2026-07-21/2026-08-14) : affichées et résumées à part, exclues des répétitions."
      - listitem: "023D_F072 : deux paires consécutives (qui partagent une acquisition) se recouvrent autant ou moins (Jaccard 0,28) que deux paires distantes d'une (—)."
      - listitem: "044A_F018 : deux paires consécutives (qui partagent une acquisition) se recouvrent autant ou moins (Jaccard 0,43) que deux paires distantes d'une (—)."
      - listitem: "41 scènes Sentinel-2 lues, 26 utilisables ; dernière utilisable : 1 nov. 2026."
    - heading "Limites" [level=3]
    - list:
      - listitem: L'observable est une faible cohérence relative au témoin de la même paire, pas une baisse mesurée sur le même pixel au cours du temps.
      - listitem: La cohérence dépend du bruit, de la géométrie de visée, de l'humidité, de la végétation et des propriétés de la surface, en plus des remaniements.
      - listitem: "La cause d'une faible cohérence n'est pas identifiée : excavation, dépôt, circulation, humidité, végétation ou bruit."
      - listitem: Aucun résultat ne porte sur le minerai, sa teneur, la production ou un volume extrait.
      - listitem: Les produits NISAR sont provisoires (CRID P05023) ; leur maturité future ne validera pas cette étude à elle seule.
      - listitem: Le périmètre date de 2020 et décrit un usage du sol cartographié, pas une concession.
      - listitem: Les témoins comprennent cultures, pistes et sols nus ; ils servent de référence, pas de terrain stable certifié.
      - listitem: Le seuil est une règle de sélection relative au témoin, pas une probabilité d'excavation.
      - listitem: "Une zone ou une période non observée reste inconnue : ni « sans changement », ni « inactive », ni « sûre »."
      - listitem: "Sentinel-2 est un second capteur : une association indique que les deux capteurs voient une variation au même endroit, pas qu'une détection minière est exacte."
      - listitem: Les lectures spectrales (humidité, végétation, luminosité) sont des hypothèses à règles simples, non calibrées.
      - listitem: "La LOS est calculée sans correction atmosphérique ni vérification du signe : elle n'est pas interprétée."
      - listitem: Les fenêtres durent 12 ou 24 jours ; elles ne sont pas mélangées dans les synthèses et la date exacte d'une variation reste inconnue.
      - listitem: Aucune observation de terrain n'a été utilisée.
  - region "Vérifications suivantes":
    - heading "Vérifications suivantes" [level=2]
    - heading "Fiches de vérification par zone" [level=3]
    - article "Z1 — 0,306 km² · 32.2156° N, 7.8072° W":
      - heading "Z1 — 0,306 km² · 32.2156° N, 7.8072° W" [level=4]
      - term: Zone
      - definition: "périmètre · Occupation du sol (WorldCover 2021) : bare / sparse vegetation"
      - term: Observation
      - definition:
        - list:
          - listitem: "Descendante (soir) · T23 : sous le seuil dans 5 paires sur 5"
          - listitem: "Ascendante (matin) · T44 : sous le seuil dans 8 paires sur 8"
          - listitem: 3 comparaisons optiques strictes ; part de changement optique 94 % (médiane)
          - listitem: humidification ou assèchement (hypothèse) (3)
      - term: Paires concernées
      - definition: 27 juin 2026 → 9 juil. 2026 ; 9 juil. 2026 → 21 juil. 2026 ; 14 août 2026 → 26 août 2026 ; 19 sept. 2026 → 1 oct. 2026 ; 1 oct. 2026 → 13 oct. 2026 ; 17 juin 2026 → 29 juin 2026 ; 29 juin 2026 → 11 juil. 2026 ; 11 juil. 2026 → 23 juil. 2026 ; 16 août 2026 → 28 août 2026 ; 28 août 2026 → 9 sept. 2026 ; 9 sept. 2026 → 21 sept. 2026 ; 21 sept. 2026 → 3 oct. 2026 ; 3 oct. 2026 → 15 oct. 2026
      - term: Hypothèses alternatives
      - definition:
        - list:
          - listitem: remaniement de surface (excavation, dépôt, circulation)
          - listitem: bruit, géométrie de visée ou propriétés de surface
          - listitem: humidification ou assèchement
          - listitem: état particulier d'une acquisition partagée par deux paires
      - term: Informations à recueillir
      - definition:
        - list:
          - listitem: images très haute résolution datées encadrant les fenêtres
          - listitem: journal d'exploitation de l'exploitant
          - listitem: visite de terrain datée
          - listitem: pluie et arrosage aux dates radar
      - button "Centrer la carte"
    - heading "Vérifications suggérées par les observations" [level=3]
    - list:
      - listitem:
        - paragraph: Vérifier la zone Z1 (32.2156° N, 7.8072° W) à l'aide de sa fiche.
        - paragraph:
          - text: "Motivée par :"
          - link "Z1":
            - /url: "#dossier-Z1"
      - listitem:
        - paragraph: Documenter un périmètre récent et sourcé, indépendant des signalements radar, sans agrandir le polygone pour englober les zones signalées.
        - paragraph:
          - text: "Motivée par :"
          - link "Les parcelles cartographiées hors périmètre ont une part sous le seuil de 2,19 % (médiane) contre 1,16 % pour le témoin évalué ; supérieure dans 10 paires sur 13. Leur statut d'exploitation reste inconnu.":
            - /url: "#finding-F_panels"
      - listitem:
        - paragraph: Rechercher d'autres images optiques datées pour les 12 paires sans comparaison stricte.
        - paragraph:
          - text: "Motivée par :"
          - 'link "Comparaison stricte (≤ 3 j), 3 paires sur 15 : là où le radar est sous le seuil, 77,3 % des pixels montrent un changement optique (médiane), contre 9,71 % ailleurs ; rapport médian 8,3, intervalle au-dessus de 1 dans 3 paires. Les pixels radar sous le seuil contiennent 18,1 % des changements optiques du périmètre."':
            - /url: "#finding-F_optical_strict"
      - listitem:
        - paragraph: Corriger l'atmosphère et vérifier le signe et l'amplitude de la LOS (point GNSS ou nivellement) avant toute interprétation.
        - paragraph:
          - text: "Motivée par :"
          - link "LOS calculée pour 15 paires ; bruit du témoin de 0,4 à 6,8 cm ; les centiles 5–95 du périmètre restent dans ±3σ pour 15 paires. Aucune interprétation n'est faite.":
            - /url: "#finding-F_los"
      - listitem:
        - paragraph: Relancer l'analyse quand des GUNW validés (NISAR_L2_GUNW_V1) couvriront le site, et comparer aux provisoires.
        - paragraph: "Motivée par : Les produits NISAR sont provisoires (CRID P05023) ; leur maturité future ne validera pas cette étude à elle seule."
  - region "Méthode, sources et provenance":
    - heading "Méthode, sources et provenance" [level=2]
    - heading "Méthode" [level=3]
    - paragraph: Pour chaque paire et chaque témoin, le seuil est le quantile (0,5 %, 1 % ou 5 %) de la cohérence de la moitié de calibration du témoin ; le taux est mesuré sur l'autre moitié. Un pixel du périmètre est signalé s'il passe sous le seuil. Les intervalles sont obtenus en rééchantillonnant des blocs carrés, jamais des pixels isolés. Les statistiques par polygone sont recoupées avec roi.summarize_raster.
    - group: Paramètres (low-coherence-relative-to-control v2.0.0)
    - group: Témoins et occupation du sol
    - group: Dépendance spatiale et taille des blocs
    - group: Traitements réutilisés
    - heading "Références et licences" [level=3]
    - list:
      - listitem:
        - link "Sentinel-2 L2A, tile 29SPR (Copernicus)":
          - /url: https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a
        - text: "ESA / Copernicus; distributed by Earth Search (Element 84, AWS Open Data) · Copernicus Sentinel data terms: free, full and open; 'Contains modified Copernicus Sentinel data 2026' Appuie : La localisation et la date approximative d'une variation optique de la surface. Ne permet pas : La valeur de cohérence radar, un déplacement, la cause d'un changement ou la précision d'une détection minière."
      - listitem:
        - link "OpenStreetMap way 638354631 (landuse=quarry)":
          - /url: https://www.openstreetmap.org/way/638354631
        - text: "OpenStreetMap contributors · ODbL-1.0 Appuie : L'emprise cartographiée de la carrière et des parcelles en 2020. Ne permet pas : Une limite légale, une concession ou l'emprise exploitée en 2026."
      - listitem:
        - link "NISAR L2 GUNW product (Provisional V1), DOI 10.5067/NIL2GUNW-P1":
          - /url: https://doi.org/10.5067/NIL2GUNW-P1
        - text: "NASA JPL / ASF DAAC · NASA open data policy Appuie : La définition, les unités et la version des couches utilisées. Ne permet pas : Une validation locale des produits provisoires."
      - listitem:
        - link "ESA WorldCover 10 m 2021 v200 (tile N30W009)":
          - /url: https://esa-worldcover.org/en
        - text: "ESA WorldCover consortium · CC BY 4.0 Appuie : Des témoins d'occupation du sol comparable (2021). Ne permet pas : L'occupation du sol en 2026 ou l'emprise de la mine."
    - heading "Provenance de la paire sélectionnée" [level=3]
    - term: Granule
    - definition: NISAR_L2_PR_GUNW_024_023_D_072_025_4000_SH_20260627T192000_20260627T192035_20260709T192000_20260709T192034_P05023_N_F_J_001
    - term: Version produit
    - definition: 1.0.11 · P05023 (provisional)
    - term: Logiciel / spécification
    - definition: 0.25.16 / 1.5.0
    - term: Traité le
    - definition: 2026-08-13T20:29:39
    - term: Visées (20 m)
    - definition: 6 × 5
    - term: DOI
    - definition: 10.5067/NIL2GUNW-P1
    - term: Fichiers source
    - definition: 29,4 Mo lus à distance (fenêtre de la mine)
    - heading "Manifeste d'exécution" [level=3]
    - term: Exécution
    - definition: 20261115T150945Z (44 s, Python 3.12.10)
    - term: Code
    - definition: ec59393b5421099c61af0f61ec3d8149fe06fb44
    - term: config
    - definition: sha256 5da8a4089ee46ea4…
    - term: in
    - definition: 218 fichiers lus, empreintes vérifiées à la lecture (config 1, inventory 1, zones 1, nisar_provenance 17, radar_geometry 17, nisar_80m 51, nisar_coherence 17, nisar_mask 17, s2_provenance 41, s2_scl 41, s2_stack 12, worldcover_provenance 1, worldcover 1)
    - term: out
    - definition: 102 fichiers produits avec empreinte SHA-256
    - heading "Exports" [level=3]
    - list:
      - listitem:
        - link "Étude complète (JSON, contrat MiningCase 2.0)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/case.json
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Répétition par orbite (GeoTIFF)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/rasters/recurrence_023D_F072_12d.tif
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Nombre de paires observées (GeoTIFF)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/rasters/observed_023D_F072_12d.tif
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Répétition par orbite (GeoTIFF)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/rasters/recurrence_044A_F018_12d.tif
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Nombre de paires observées (GeoTIFF)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/rasters/observed_044A_F018_12d.tif
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Zones à vérifier (GeoJSON)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/exports/verification_zones.geojson
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Fiches de vérification (Markdown)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/exports/verification_sheets.md
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Mesures par paire (CSV)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/exports/pairs.csv
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Sensibilité seuil × témoin (CSV)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/exports/profiles.csv
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Comparaisons Sentinel-2 (CSV)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/exports/optical.csv
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Fenêtres appariées entre orbites (CSV)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/exports/cross_geometry.csv
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Périmètre étudié (GeoJSON)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/exports/study_perimeter.geojson
        - text: pour l'ensemble de l'étude
      - listitem:
        - link "Pixels sous le seuil (GeoTIFF, 20 m)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/rasters/flags_GUNW_T023_F072_20260627_20260709.tif
        - text: pour la paire sélectionnée
      - listitem:
        - link "Zones de faible cohérence (GeoJSON)":
          - /url: /api/cases/benguerir-2026-low-coherence/files/clusters/clusters_GUNW_T023_F072_20260627_20260709.geojson
        - text: pour la paire sélectionnée
```

# Test source

```ts
  1  | import AxeBuilder from "@axe-core/playwright";
  2  | import { expect, test, type Page } from "@playwright/test";
  3  | 
  4  | const LOCAL = "http://127.0.0.1:8799";
  5  | 
  6  | async function offline(page: Page) {
  7  |   const external: string[] = [];
  8  |   await page.context().route(/^(?!http:\/\/127\.0\.0\.1:8799).*/, (route) => {
  9  |     const u = route.request().url();
  10 |     if (!u.startsWith("data:") && !u.startsWith("blob:")) external.push(u);
  11 |     return route.abort();
  12 |   });
  13 |   return external;
  14 | }
  15 | 
  16 | async function published(page: Page) {
  17 |   const list = await (await page.request.get(`${LOCAL}/api/cases`)).json();
  18 |   return (await page.request.get(`${LOCAL}/api/cases/${list[0].case_id}`)).json();
  19 | }
  20 | 
  21 | for (const lang of ["fr", "en", "ar"] as const) {
  22 |   test(`accessibility and keyboard in ${lang}`, async ({ page }) => {
  23 |     const external = await offline(page);
  24 |     const errors: string[] = [];
  25 |     page.on("pageerror", (e) => errors.push(e.message));
  26 |     await page.goto(`/?lang=${lang}&view=case`);
  27 |     await expect(page.locator("html")).toHaveAttribute("dir", lang === "ar" ? "rtl" : "ltr");
> 28 |     await expect(page.locator(".kpi--lead .value__num")).toBeVisible();
     |                                                          ^ Error: expect(locator).toBeVisible() failed
  29 |     const axe = await new AxeBuilder({ page }).exclude(".maplibregl-canvas").analyze();
  30 |     const serious = axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  31 |     expect(serious.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).slice(0, 3).join(", ")}`)).toEqual([]);
  32 | 
  33 |     // keyboard: the skip link comes first, the provenance panel traps focus and gives it back
  34 |     await page.keyboard.press("Tab");
  35 |     await expect(page.locator(".skip")).toBeFocused();
  36 |     const opener = page.locator(".kpi--lead .value");
  37 |     await opener.focus();
  38 |     await page.keyboard.press("Enter");
  39 |     const dialog = page.getByRole("dialog");
  40 |     await expect(dialog).toBeVisible();
  41 |     for (let i = 0; i < 12; i++) {
  42 |       await page.keyboard.press("Tab");
  43 |       expect(await page.evaluate(() => !!document.activeElement?.closest("[role=dialog]"))).toBe(true);
  44 |     }
  45 |     await expect(page.locator("main")).toHaveAttribute("inert", "");
  46 |     await page.keyboard.press("Escape");
  47 |     await expect(dialog).toHaveCount(0);
  48 |     await expect(opener).toBeFocused();
  49 |     expect(external).toEqual([]);
  50 |     expect(errors).toEqual([]);
  51 |   });
  52 | }
  53 | 
  54 | test("values, dates and shareable state match the recorded run, offline", async ({ page }) => {
  55 |   const external = await offline(page);
  56 |   const data = await published(page);
  57 |   const ok = data.pairs.filter((p: { status: string }) => p.status === "ok");
  58 |   const target = ok[2];
  59 |   await page.goto(`/?lang=fr&view=case&pair=${target.pair_id}&layer=coh`);
  60 |   const main = target.profiles.find((p: { id: string }) => p.id === data.method.main_profile);
  61 |   const v = main.study_flagged_area_km2.value;
  62 |   const d = v < 1 ? 3 : 2;
  63 |   const shown = new Intl.NumberFormat("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d }).format(v);
  64 |   await expect(page.locator(".kpi--lead .value__num")).toHaveText(`${shown} km²`);
  65 |   await expect(page.getByRole("radio", { name: /Cohérence de la paire/ })).toBeChecked();
  66 | 
  67 |   // the chart is operable with the keyboard and updates the URL
  68 |   const point = page.locator(".chart .pt").first();
  69 |   await point.focus();
  70 |   await page.keyboard.press("Enter");
  71 |   await expect(point).toHaveAttribute("aria-pressed", "true");
  72 |   expect(new URL(page.url()).searchParams.get("pair")).not.toBe(target.pair_id);
  73 | 
  74 |   // every file referenced by the case is served locally
  75 |   for (const l of data.layers) {
  76 |     expect((await page.request.get(`${LOCAL}/api/cases/${data.case_id}/files/${l.url}`)).ok(), l.url).toBeTruthy();
  77 |   }
  78 |   await expect(page.locator(".map__canvas canvas")).toHaveCount(1);
  79 |   const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  80 |   expect(overflow).toBeLessThanOrEqual(0);
  81 |   expect(external).toEqual([]);
  82 | });
  83 | 
  84 | test("print view keeps a static map with legend, dates and sources", async ({ page }) => {
  85 |   await offline(page);
  86 |   await page.goto("/?lang=en&view=case");
  87 |   await expect(page.locator(".map__canvas canvas")).toHaveCount(1);
  88 |   await page.waitForTimeout(1500);
  89 |   await page.evaluate(() => window.dispatchEvent(new Event("beforeprint")));
  90 |   await page.emulateMedia({ media: "print" });
  91 |   await expect(page.locator(".map__print")).toBeVisible();
  92 |   await expect(page.locator(".map__print img")).toHaveAttribute("src", /^data:image\/png/);
  93 |   await expect(page.locator(".legend")).toBeVisible();
  94 |   await expect(page.locator(".map__print figcaption")).toContainText("Copernicus");
  95 |   await expect(page.locator(".limits").first()).toBeVisible();
  96 | });
  97 | 
```
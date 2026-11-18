# Étude de changements de surface — mine OCP Benguerir

**Niveau de présentation : étude exploratoire calculée, avec associations entre observations et limites explicites.**
Aucune référence indépendante n'a été évaluée, le périmètre n'a pas reçu de revue humaine et les produits NISAR sont
provisoires : l'étude **n'est pas validée**. Site unique : OCP Benguerir (Guemassa est exclu).
Chiffres : [tables générées](generated/surface_tables.md) à partir de `study.json`. Rapport imprimable :
`cases/benguerir-surface-study/output/report/report.html`. Audit de départ : [docs/audit/2026-11-16](audit/2026-11-16/AUDIT.md).

## Ce qui est mesuré

| Notion | Définition (figée dans [protocol.json](../cases/benguerir-surface-study/protocol.json) avant les résultats) |
|---|---|
| Observable principal | Δγ⁰ (HH) = 10·log₁₀(γ⁰ après / γ⁰ avant), NISAR L2 GCOV, fréquence A, puissance linéaire |
| Grille | échantillons natifs de 10 m moyennés **en puissance linéaire**, **sur les mêmes sous-pixels valides aux deux dates** (≥ 3 sur 4 communs, sinon cellule non observée avec sa raison), sur la grille de 20 m (celle des GUNW) ; agrégats de zone aussi en linéaire avant conversion en dB (protocole 1.1.0) |
| Résolution effective | la grille n'est pas la résolution : nombre de vues médian ≈ 5 ; l'étalement empirique du témoin sert de précision de travail |
| Variation d'un couple | descriptive : un couple ne dit pas ce qui est habituel |
| Signalement | écart du couple à la **médiane de couples homogènes de même durée qui ne partagent aucune acquisition avec lui ni entre eux** (≥ 3, choisis par une règle déterministe qui ne lit jamais les valeurs ; sinon `insufficient_baseline`, la variation descriptive est conservée) supérieur à 3 σ robustes de la moitié « calibration » du témoin ; taux mesuré sur la moitié « évaluation ». Comparaisons nommées : méthode v1.0.0 (disjoint de la cible seulement) et variante « références antérieures seulement ». La référence principale utilise des dates postérieures : analyse rétrospective |
| Intervalle | bootstrap par blocs de 1 km (500 m et 2 km en sensibilité), **conditionnel au protocole** |
| HV | secondaire ; les cellules à moins de 2 × le plancher de bruit (NEBS) sont exclues et comptées |
| Cohérence GUNW | contexte seulement (v2) ; jamais rebaptisée « changement de surface » |

Le masque d'exception du produit P05036 contient des bits de validité par polarisation (256 = HH, 512 = HV) : ils ne sont pas des anomalies (découvert en lisant les premières acquisitions, test `test_validity_bits_of_the_p05036_exception_mask_are_not_anomalies`).

Une grandeur absente est une raison, jamais un zéro ni « stable ». Les raisons par pixel (bits) : hors acquisition,
non focalisé, anomalie instrumentale, valeur invalide, proche du plancher de bruit, sous-pixels insuffisants,
date indisponible. Aucun masque d'ombre ou de repli n'est inventé : le produit ne le fournit pas.

## Résultats de l'exécution publiée (20261116T151130Z, protocole 1.1.0)

Recalcul après la [revue du 16 novembre](audit/2026-11-16-followup/REVIEW.md) ; comparaison chiffrée avec l'exécution précédente
(`20261116T131850Z`) dans [la trace de passation](agent-history/20261116T145009Z-validation-foundations/COMPARISON.md). Tableaux :
[generated/surface_tables.md](generated/surface_tables.md).

- **Fenêtres** : 18 ; 16 calculées ; 2 rejetées (acquisition descendante du 7 septembre entièrement « non focalisée »). **8 fenêtres de 12 jours
  ont une référence suffisante (13 auparavant)** : toutes les fenêtres descendantes sont maintenant `insufficient_baseline` (deux couples mutuellement
  disjoints seulement) ; leur variation descriptive est conservée. Les fenêtres de 24 jours et le pilote P05036 restent sans référence.
- **Variation d'ensemble** : Δγ⁰ HH périmètre − témoin entre −0,21 et +0,24 dB sur les fenêtres de 12 jours ; **identique à l'exécution précédente au millième
  de dB** (la nouvelle agrégation sur les sous-pixels communs n'a pas changé les cellules HH publiées, comme la revue l'avait mesuré). Décalages communs
  d'environ +0,3 dB (24 jours) et +0,5 à +0,7 dB (25 oct.–6 nov.) dans toutes les zones, témoin compris.
- **Signalement** (8 fenêtres ascendantes, 3 à 4 couples de référence mutuellement disjoints) : fraction signalée 1,3–1,9 % dans le périmètre contre 0,8–1,1 % dans
  le témoin d'évaluation ; rapport 1,29–2,03 (médiane 1,58) ; intervalle par blocs au-dessus de 1 pour **3/8** fenêtres. Avec l'ancienne méthode (références pouvant
  partager des acquisitions) les mêmes fenêtres donnaient 1,20–2,14 ; les rapports 2,6–3,3 des fenêtres descendantes ne reposaient que sur 3–4 couples dont seulement
  2 étaient disjoints et ne sont plus publiés comme signalements.
- **Où se concentre l'excès** : Z1 (0,306 km²) et deux zones candidates N1, N2 (0,05 et 0,04 km²) sont signalées dans les 8 fenêtres (fraction médiane 21–67 %) ; N3 et N4 de
  l'exécution précédente disparaissent parce que leur récurrence reposait sur les fenêtres descendantes. Δγ⁰ HH de Z1 : −3,4 à +1,4 dB sur les fenêtres de 12 jours, contre ±0,3 dB pour le
  périmètre ; même signe sur 4 des 5 fenêtres des deux orbites qui se recouvrent (ce calcul descriptif n'utilise pas la référence). Les zones `N*` sont choisies **par** la récurrence
  des signalements (décompte circulaire) ; Z1 provient de la v2.
- **Optique** : 2 comparaisons strictes (3 auparavant, car une fenêtre descendante a perdu son signalement) sur **2 couples Sentinel-2 distincts**, tous deux avec un intervalle > 1 ;
  5 comparaisons exploratoires, 5 couples. L'appui optique de Z1 et des zones N repose **uniquement sur des fenêtres de développement** (0 couple soutenu par une fenêtre hors développement).
- **Références indépendantes** : aucune annotation ; état `awaiting_annotations`. Échantillon réorganisé : 287 unités éligibles en trois lots (strict·développement 132, exploratoire·réserve 155,
  **strict·réserve 0**). Aucun lot ne peut étayer une validation : il n'existe aucun couple optique strict hors fenêtres de développement et scènes partagées (3 groupes indépendants requis).
- **Périmètre** : carte historique, revue humaine en attente ; dossier de revue prêt (`cases/benguerir-surface-study/boundary/review_packet/`).

**Lecture proportionnée** : le radar GCOV montre, dans de petites zones dont Z1, des variations répétées de plusieurs dB, associées à un changement optique visible sur les deux couples stricts
(fenêtres de développement) ; l'ensemble du périmètre ne varie pas de façon mesurable par rapport au témoin, et l'excès de signalements est modeste. La cause reste indéterminée ;
aucune précision, aucun rappel et aucune validation ne sont établis.

## Données et provenance

- **GCOV** (extraction par lecture partielle HTTP, `scripts/fetch_benguerir_gcov.py`, 21 crops d'environ 100 Mo transférés chacun sur 6 Go) : lot P05023 trace 44 ascendante
  cadre 18 (10 acquisitions) et trace 23 descendante cadre 72 (9) ; pilote séparé P05036 trace 23 descendante
  (25 octobre, 6 novembre). Le 27 octobre ascendant est isolé et n'est pas comparé. Catalogue CMR interrogé à
  l'exécution (19 GCOV provisoires, 3 GCOV validés ; mêmes comptes que l'audit). DOI, concept ID, granule, URL, CRID,
  versions, SHA-256 de chaque crop sont dans `data/GCOV/*/provenance.json` et le manifeste.
- **Sentinel-2 L2A** (ESA/Copernicus) : scènes déjà lues pour la v2 (tuile 29SPR).
- **OPERA RTC-S1** (produit NASA/JPL dérivé de Sentinel-1 ESA/Copernicus, bande C) : inventaire dédoublonné
  `inventory/OPERA_L2_RTC-S1_V1_dedup.json` (148 granules, 88 couples rafale-date, 44 dates), **aucun fichier téléchargé,
  aucun calcul** ; bande C et bande L ne se soustraient jamais.
- Page Resources du défi : récupération tentée deux fois, erreur de certificat TLS ; son contenu n'est pas connu.

### Précautions de calibration (ASF, 12 novembre 2026)

Environ 30 % des données de certains modes radar acquises avant le 12 novembre 2026 ont des résidus radiométriques
d'environ 1 dB (RCID 156, 217, 236, 238… : modes DH 40M05N). Les produits utilisés se nomment « 4005 / DHDH », ce qui est
cohérent avec cette famille, mais **le RCID n'est pas dans les métadonnées du produit** : l'applicabilité n'est pas
vérifiable. Conséquences : valeurs absolues possiblement décalées (la soustraction du témoin en annule une partie) ;
P05023 et P05036, et les deux orbites, ne sont jamais mêlés. Le produit indique `noiseCorrectionApplied = False`.
La lacune instrument du 27 juillet au 10 août 2026 est visible et n'est jamais interpolée.

## Périmètre

Dossier de revue sur imagerie datée récente : `cases/benguerir-surface-study/boundary/review_packet/` (contour de travail = OSM 2020 inchangé, 3 scènes Sentinel-2 claires avec le contour, segments classés par contraste de part et d'autre du bord, parcelles OSM hors contour, classes à relever, grille de décision, formulaire). Aucune limite n'est dessinée par l'agent.

`boundary/boundary.geojson` + `boundary_review.json` : état **carte historique** (OSM 2020, 39,5 km²), revue humaine
**en attente**, incertitude de position non estimée, classes « installations, excavations, verses, bassins » non
identifiées, aucune revendication légale. Contrôles automatiques descriptifs (occupation du sol, contraste optique de
part et d'autre du bord). Pour passer à `remote_sensing_reviewed` ou `operator_confirmed`, renseigner
`cases/benguerir-surface-study/boundary/boundary_review_input.json` avec relecteur, dates, imagerie et preuves : le code
refuse tout état revu sans ces champs. Rien n'a été envoyé à OCP ou à l'UM6P.

## Comparaison indépendante

1. **Recoupement Sentinel-2** : comparé par fenêtre, **compté par couple optique distinct** (`evidence.optical`). Les comparaisons qui partagent les deux mêmes scènes forment un seul appui temporel ;
   les groupes de dépendance de l'évaluation sont définis par les **scènes partagées** (union-find), pas par l'identité du couple. L'étude v2 est relue de la même façon (3 comparaisons = **2 couples optiques**).
2. **Références indépendantes** (`annotation/`, [protocole 1.1.0](../cases/benguerir-surface-study/protocol_v1.1.0.json)) :
   - *Unité et règle majoritaire* (protocole 1.2.0, nominale) : bloc de 60 m (3 × 3 cellules) entièrement dans le périmètre ou dans la moitié « évaluation » du témoin **érodée d'une cellule** de la calibration. Cellule **valide** = observée aux deux dates radar et claire aux deux dates optiques. Statut radar :
     **signalée** = au moins 5 cellules valides sur 9, au moins une signalée et signalées ≥ la moitié des valides ; **non signalée** = 9 cellules valides sans signalement ; **non observable** = moins de 3 valides ; tout autre bloc est exclu et compté. Une unité signalée peut donc être **mixte** et **partiellement observée**
     (le paquet courant : 72 des 84 signalées mixtes, 28 partiellement observées — la clarté optique y est comptée). L'ancien texte « homogène / entièrement observé » était inexact (erratum). Les cartes radar n'ont pas changé. Pour chaque unité l'analyste dispose du nombre de cellules valides et signalées, des fractions, de la règle et du motif ;
     l'annotateur ne reçoit aucune catégorie. Les métriques portent sur cet univers de blocs, pas sur toute la mine ni sur des zones entièrement signalées ; une variante entièrement homogène serait une analyse distincte.
   - *Lots* : strict / exploratoire (≤ 3 j / ≤ 8 j) × réserve / développement, évalués séparément ; seul un lot **strict de réserve** peut étayer une validation. « Réserve » n'est pas un jeu de test temporel
     (toutes les dates ont été examinées dans la v2 et servent de référence à d'autres fenêtres). La quantité annotée est un **changement visible entre les deux dates optiques**, plus long que la fenêtre radar ; le
     décalage maximal est enregistré par fenêtre.
   - *Échantillon* : un site (position de bloc) au plus une fois par lot, tirage stratifié par (lot, groupe de dépendance, strate) depuis une graine enregistrée, probabilités d'inclusion enregistrées.
   - *Paquet figé et identifié* : `packet_id` (PK-…) dérivé de tout le contenu (unités, géométries, scènes et dates UTC, empreintes des images, engagement de l'affectation analyste, protocole) ; identifiants d'unités dérivés de l'identité complète de chaque unité ; empreinte (`unit_fingerprint`) par unité ;
     manifeste public `PACKET_MANIFEST.json`, manifeste analyste séparé. Les réponses doivent porter `packet_id`, l'empreinte de l'unité, et les métadonnées l'empreinte du manifeste : tout changement de scène, de date, d'image ou d'unité change l'identité et fait refuser les anciennes réponses. Le paquet publié est **figé** sous
     `cases/benguerir-surface-study/packets/<packet_id>/` (jamais réécrit, ses réponses jamais réaffectées). Les identifiants sont opaques mais **dérivables** de la table analyste (ou du code et des données) : ce n'est pas un secret. Ordre mélangé indépendamment des strates, images datées avec repère neutre sur l'unité, échelle de 100 m et grille de 20 m indiquée, consignes et formulaire ;
     **aucune strate, fenêtre, orbite ou lot dans les noms ni les contenus** (contrôle bloquant à la génération et test). Le dossier `analyst/` (correspondances, probabilités) est séparé. Le paquet de l'exécution
     20261116T131850Z laissait deviner la strate dans 188 identifiants sur 188 : il est **impropre** à une revue en aveugle et ses annotations ne doivent pas servir d'aveugles. Rien n'a été envoyé.
   - *Entrées* : types stricts (`"false"` n'est pas `false`), annotateurs déclarés, dates ISO, doublons et unités inconnues refusés ; les propositions `agent`/`automated` ne comptent jamais comme revue humaine ; seuls
     les groupes qui portent des unités évaluables comptent pour le seuil de trois. Le logiciel ne peut pas vérifier une déclaration humaine d'indépendance ou d'aveugle.
   - État actuel : **en attente d'annotations**, aucun lot éligible à la validation.

## Inventaire optique des références disponibles (18 novembre 2026)

[Inventaire complet](../cases/benguerir-surface-study/optical_inventory/INVENTORY.md) (indépendant des valeurs radar ; critères du protocole 1.2.0, cadre strict exact de 3,0 jours) : Sentinel-2 L2A (Earth Search), HLS S30/L30 (CMR), Landsat C2 L2 (Earth Search, métadonnées) ; requêtes paginées, réponses brutes conservées avec leur empreinte.
Résultat après mesure **par produit** (Sentinel-2 SCL, HLS Fmask S30 et L30, Landsat C2 QA_PIXEL ; 84 produits ; recadrages QA et empreintes conservés ; recalcul hors ligne par `scripts/verify_optical_quality.py`) : groupes stricts de réserve **catalogue 4, possibles 2, confirmés 1**, pour 3 requis (famille Landsat 30 m : fenêtre 29 juin–11 juillet confirmée ; fenêtre 3–15 octobre « possible » car le HLS L30 et le QA_PIXEL de la même acquisition du 16 octobre divergent ; famille Sentinel-2 : 0).
La conclusion est **délimitée** : aucun lot strict à trois groupes n'est constitué et il ne peut pas l'être avec les catalogues, la période et l'emprise examinés, même en tranchant au mieux les désaccords. La variante « unités localement claires » ne change rien. Sources primaires et règles (bits, aérosol, voisinage, 30 m) : protocole [1.3.1](../cases/benguerir-surface-study/protocol_v1.3.1.json) (amendement après revue, pas une préinscription).
Version précédente (inventaire 1.2.0, qualités HLS S30 non mesurées, diagnostic HLS recopié sur Landsat C2) : conservée dans `docs/agent-history/20261118T034500Z-technical-closure/comparison/inventory_1_2_0/`.

**Évaluation historique.** Des réponses liées à un ancien paquet figé (`packets/<packet_id>/`) sont évaluées avec les unités, l'éligibilité, les tailles de trame et l'identifiant de ce paquet (`scope: historical` dans `references.lots`) ; elles ne fournissent aucune preuve à l'étude courante.

## Conclusion par zone

Pour chaque zone : variation radar mesurée, changement optique visible (par couple distinct), cause documentée (aucune),
cause indéterminée. Z1 reste une zone à vérifier. Les zones candidates `N*` sont retenues **parce que** leurs cellules
sont signalées de façon récurrente : leur décompte de fenêtres est circulaire, indiqué comme tel.
Ne sont pas déduits : minerai, teneur, volume, production, danger de digue, vitesse annuelle, déplacement vertical.

## Commandes exactes

```powershell
# environnement : .venv du dépôt ; jeton Earthdata lu localement (EARTHDATA_TOKEN ou .earthdata_token), jamais affiché
.\.venv\Scripts\python.exe scripts\fetch_benguerir_gcov.py --inventory-only
.\.venv\Scripts\python.exe scripts\fetch_benguerir_gcov.py --batch pilot_0816_0828       # test du lot homogène d'intégration
.\.venv\Scripts\python.exe scripts\fetch_benguerir_gcov.py --batch p05023_T044_A_F018
.\.venv\Scripts\python.exe scripts\fetch_benguerir_gcov.py --batch p05023_T023_D_F072
.\.venv\Scripts\python.exe scripts\fetch_benguerir_gcov.py --batch p05036_T023_D_F072    # pilote séparé
.\.venv\Scripts\python.exe scripts\inventory_opera.py                                    # OPERA : inventaire seul
.\.venv\Scripts\python.exe scripts\build_boundary_dossier.py
.\.venv\Scripts\python.exe -m nasa_in_mining study-run --case cases\benguerir-surface-study --no-publish   # exécution isolée
.\.venv\Scripts\python.exe -m nasa_in_mining study-run --case cases\benguerir-surface-study                # publication après vérification
.\.venv\Scripts\python.exe scripts\report_surface_tables.py
.\.venv\Scripts\python.exe scripts\inventory_optical_references.py     # catalogues S2/HLS/Landsat, cadre strict exact
.\.venv\Scripts\python.exe scripts\report_optical_inventory.py
.\.venv\Scripts\python.exe scripts\report_optical_needs.py          # besoins en imagerie datée pour un plan d'évaluation admissible
.\.venv\Scripts\python.exe scripts\compare_surface_runs.py --old <study.json précédent> --new <study.json> --out <dossier>   # diff scientifique
.\.venv\Scripts\python.exe scripts\build_boundary_review_packet.py  # dossier de revue du périmètre
cd web; npm run e2e                                                 # parcours navigateur, arrêt borné, contrôle du port 8799 (web/scripts/run_e2e.mjs)
.\.venv\Scripts\python.exe -m nasa_in_mining serve --port 8010   # puis http://127.0.0.1:8010 (le port 8000 peut être pris)
```

Le cas v2 (`cases/benguerir/output`) n'est jamais modifié ; la nouvelle étude écrit dans
`cases/benguerir-surface-study/runs/<id>/` puis `output/` après vérification (contrat, fichiers, empreintes).

## Protocole : versions 1.3.1 et 1.3.0 (optique), 1.2.0 (18 novembre), 1.1.0 et erratum

Les amendements **1.3.0 / 1.3.1** ne portent que sur l'inventaire optique (règles de qualité par produit, statuts, trois bornes, support à 30 m) ; le calcul radar, la règle des unités et le paquet restent sous 1.2.0. L'erratum 1.3.1 documente une erreur de logique de 1.3.0 et la date tapée erronée de ce fichier ; les deux amendements suivent une revue et des résultats : ce ne sont pas des préinscriptions.

## Protocole : versions 1.2.0 (18 novembre), 1.1.0 et erratum

Le protocole **1.2.0** ([protocol_v1.2.0.json](../cases/benguerir-surface-study/protocol_v1.2.0.json)) écrit la règle majoritaire exacte (erratum sur « homogène »), l'identité des paquets, les règles de collecte (un annotateur par évaluation, non-réponse et indéterminés bornés, accord rapporté) et les critères de l'inventaire optique ; il précède tout recalcul de cette mission et toute annotation (aucune n'existe). Il **n'est pas** un pré-enregistrement.
Les versions 1.0.0 et 1.1.0 restent des fichiers distincts avec leurs empreintes.

## Protocole : version 1.1.0 et erratum

Le protocole 1.0.0 (`protocol.json`, commit `0b90f3f`, 2026-11-16T11:59:51Z) déclarait un gel à 14:00 UTC, postérieur à la publication ; la date saisie était fausse. **Aucun pré-enregistrement indépendant n'est revendiqué.**
La version 1.1.0 (`protocol_v1.1.0.json`) a été écrite après la revue et après les résultats de la 1.0.0 : référence mutuellement disjointe, agrégation sur le support natif commun, éligibilité de l'échantillon. L'erratum
et les empreintes des deux versions y figurent.

## Ce qui reste hors de portée de ce travail

Revue humaine ou confirmation de l'opérateur du périmètre ; annotations indépendantes en aveugle ; observations de
terrain, calendrier d'opérations, pluie/arrosage ; RCID des acquisitions ; données GCOV validées sur la période
principale ; OPERA (inventaire seul) ; test avec lecteur d'écran. La demande de ces éléments est préparée dans
[docs/NEXT_STEPS.md](NEXT_STEPS.md) et n'a pas été envoyée.

# Inventaire des observations optiques pour une référence stricte de réserve

Généré le 2026-11-18T03:40:16+00:00 par `scripts/inventory_optical_references.py` (rapport : `scripts/report_optical_inventory.py`, contrôle hors ligne : `scripts/verify_optical_quality.py`), à partir de l'étude publiée `20261118T020728Z`. **Indépendant des valeurs radar** : seuls les instants des acquisitions radar sont utilisés. Règles : [protocole 1.2.0](../../cases/benguerir-surface-study/protocol_v1.2.0.json) puis amendements [1.3.0](../../cases/benguerir-surface-study/protocol_v1.3.0.json) et [1.3.1](../../cases/benguerir-surface-study/protocol_v1.3.1.json) (écrits après la revue et après avoir vu des résultats : **pas une préinscription**). Empreinte du protocole utilisé (1.3.1) : `c3172502cb569242`.

## Conclusion exacte

- **Groupes stricts de réserve, trois bornes** (3 requis) : disponibilité au catalogue **4** (aucune garantie de qualité) ≥ possibles compte tenu des inconnus et désaccords **2** ≥ **confirmés 1**.
- Déficit : **2 groupe(s) manquant(s) contre la borne confirmée** ; **1 manquant(s) même dans le cas le plus favorable** (tous les désaccords tranchés en faveur de l'utilisabilité). Statuts des 84 produits mesurés : accepté 34, rejeté (qualité) 20, ne couvre pas la zone 30.
- Levée de la règle « une seule famille de capteurs par paire » (sensibilité) : confirmé 1, possible 2 : le résultat ne change pas.
- **Portée** : catalogues interrogés (Earth Search Sentinel-2 L2A et Landsat C2 L2, CMR HLSS30 et HLSL30), période et emprise ci-dessous, fenêtres radar avec référence temporelle suffisante. **Aucun lot strict de réserve à trois groupes n'est constitué, et il ne peut pas l'être avec ces catalogues, cette période et cette emprise** même si tous les désaccords de masque étaient tranchés au mieux ; rien n'est dit des autres archives, des autres périodes ni d'imagerie commerciale. La disponibilité au catalogue n'est pas une utilisabilité ; une qualité mesurée n'est pas une validation.

## Catalogues interrogés (réponses brutes conservées, empreintes ci-dessous)

Réponses brutes du 2026-11-18T01:54:18+00:00 réutilisées telles quelles (aucune nouvelle interrogation) ; leurs empreintes sont vérifiées avant lecture.

| Source | Requête (UTC) | Pages | Résultats annoncés | Uniques | Complet | Réponse |
|---|---|---:|---:|---:|---|---|
| `s2_l2a_earthsearch` | 2026-11-18T01:54:18+00:00 | 2 | 67 | 67 | True | catalogue_responses/s2_l2a_earthsearch.json.gz (sha256 bf8da307f696) |
| `hls_s30_cmr` | 2026-11-18T01:54:29+00:00 | 1 | 65 | 65 | True | catalogue_responses/hls_s30_cmr.json.gz (sha256 99e31bf91983) |
| `hls_l30_cmr` | 2026-11-18T01:54:40+00:00 | 1 | 32 | 32 | True | catalogue_responses/hls_l30_cmr.json.gz (sha256 408ead08fbee) |
| `landsat_c2_l2_earthsearch` | 2026-11-18T01:54:42+00:00 | 2 | 34 | 34 | True | catalogue_responses/landsat_c2_l2_earthsearch.json.gz (sha256 d022c08d4c31) |

Emprise (WGS84) : -7.9135, 32.1641, -7.7417, 32.3480 ; période : 2026-06-09T05:46:43Z → 2026-10-23T05:46:40Z. Acquisition physique : une prise de vue Sentinel-2 (datatake) couvre les tuiles 29SPR et 29SNR et correspond à son granule HLS S30 ; un granule HLS L30 et une scène Landsat C2 du même passage sont une acquisition Landsat. L'indépendance se compte sur les acquisitions physiques ; une paire avant/après vient d'une seule famille de capteurs.

## Règles de qualité utilisées (protocole 1.3.x ; sources primaires consultées le 18 novembre 2026)

- **HLS Fmask** ([tutoriel NASA HLS, « Quality Filtering »](https://github.com/nasa/HLS-Data-Resources/blob/main/r/HLS_Tutorial.Rmd), dernière modification indiquée 17 septembre 2024, sans identifiant de révision ; [algorithmes HLS](https://hls.gsfc.nasa.gov/algorithms/), mise à jour indiquée 10 avril 2026) : bits 7-6 aérosol (11 = élevé), 5 eau, 4 neige/glace, 3 ombre de nuage, 2 adjacent nuage/ombre, 1 nuage, 0 réservé ; 255 = fill. Sont exclus : nuage, adjacent (dilatation de 150 m), ombre, neige/glace, aérosol élevé (« non recommandé »), fill. Non exclus : eau (bassins), aérosol faible ou moyen. Le tutoriel masque les bits 1 à 5 et ignore l'aérosol : la règle ici est plus stricte sur l'aérosol et ne masque pas l'eau.
- **Landsat C2 L2 QA_PIXEL** : lu sur le produit lui-même (accès anonyme gratuit par Planetary Computer, sans compte ; l'URI Earth Search est un stockage AWS à la charge du demandeur, non utilisé). Les bits sont ceux des métadonnées de l'item. Exclus : fill, nuage dilaté, cirrus, nuage, ombre, neige. **Cette mesure est celle du produit Landsat ; elle n'est jamais déduite du HLS L30 de la même acquisition, ni l'inverse.**
- **Sentinel-2 SCL** : classes 4, 5, 6 claires ; 0 = pas de donnée.
- Seuils nominaux inchangés : clair ≥ 0,90 sur le périmètre et ≥ 0,80 sur le témoin ; couverture (hors fill) ≥ 0,99 ; fill compté comme manquant. Statuts d'un produit : accepté, rejeté (qualité), ne couvre pas la zone, inconnu (non lu / accès refusé / erreur de lecture). Un refus d'accès n'est pas un rejet de qualité. Pour une acquisition, les produits qui ne couvrent pas la zone sont ignorés ; un produit accepté et un produit rejeté pour qualité donnent un **désaccord**, non compté comme confirmé.
- Politique : nuages, ombres, voisinage, neige, aérosols et fill sont traités comme ci-dessus ; l'eau et l'aérosol faible/moyen ne sont pas des motifs d'exclusion. Le HLS L30/S30 est à 30 m ; le radar est analysé à 20 m et les unités font 60 m (2 × 2 pixels de 30 m) : agrandir une image ne crée aucun détail. L'emploi de ces images pour des unités de 60 m reste une décision du porteur du projet.

## Fenêtres radar HH avec référence suffisante et leurs paires strictes

| Fenêtre | Rôle | Famille | Avant | Après | Statut avant | Statut après | Paire |
|---|---|---|---|---|---|---|---|
| 044A_F018_20260617_20260629 | développement | sentinel2 | S2:20260614T110621 | S2:20260629T110619 | confirmée | confirmée | confirmée |
| 044A_F018_20260629_20260711 | réserve candidate | landsat | LANDSAT:2026-06-26T11 | LANDSAT:2026-07-12T11 | confirmée | confirmée | confirmée |
| 044A_F018_20260711_20260723 | réserve candidate | sentinel2 | S2:20260709T110619 | S2:20260724T110621 | rejetée | rejetée | rejetée |
| 044A_F018_20260816_20260828 | développement | sentinel2 | S2:20260813T110621 | S2:20260828T110619 | confirmée | confirmée | confirmée |
| 044A_F018_20260816_20260828 | développement | landsat | LANDSAT:2026-08-13T11 | LANDSAT:2026-08-29T11 | inconnue | inconnue | possible (inconnu ou désaccord) |
| 044A_F018_20260909_20260921 | réserve candidate | sentinel2 | S2:20260907T110619 | S2:20260922T110751 | rejetée | confirmée | rejetée |
| 044A_F018_20260909_20260921 | réserve candidate | landsat | LANDSAT:2026-09-06T11 | LANDSAT:2026-09-22T11 | rejetée | confirmée | rejetée |
| 044A_F018_20261003_20261015 | réserve candidate | sentinel2 | S2:20261002T110901 | S2:20261017T111049 | rejetée | désaccord entre produits | rejetée |
| 044A_F018_20261003_20261015 | réserve candidate | landsat | LANDSAT:2026-09-30T11 | LANDSAT:2026-10-16T11 | confirmée | désaccord entre produits | possible (inconnu ou désaccord) |

Fenêtres sans paire stricte (une des deux dates sans scène dans les 3,0 j, ou référence insuffisante) : voir `inventory.csv` ; ex. 28 août–9 septembre n'a aucune scène « après » à ≤ 3,0 j (la plus proche est à 3,2 j) : elle est physiquement absente.

## Produits mesurés dans le cadre strict (fenêtres hors développement), un par ligne

| Fenêtre | Rôle | Produit | Source | Décalage (j) | Clair périm. | Clair témoin | Couverture | Statut | Cause (bits ≥ 2 %) |
|---|---|---|---|---:|---:|---:|---:|---|---|
| 044A_F018_20260629_20260711 | after | `HLS.L30.T29SNR.2026193T110309.v2.0` | HLS L30 (Fmask) | 1.22 | 0.33 | 0.37 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260629_20260711 | after | `HLS.L30.T29SPR.2026193T110309.v2.0` | HLS L30 (Fmask) | 1.22 | 0.99 | 0.93 | 1.00 | accepté | témoin adjacent_cloud_shadow 4%, aerosol_high 3% |
| 044A_F018_20260629_20260711 | after | `LC08_L2SP_202037_20260712_02_T1` | Landsat C2 L2 (QA_PIXEL) | 1.22 | 0.00 | 0.01 | 0.00 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260629_20260711 | after | `LC08_L2SP_202038_20260712_02_T1` | Landsat C2 L2 (QA_PIXEL) | 1.22 | 1.00 | 0.99 | 1.00 | accepté | — |
| 044A_F018_20260629_20260711 | before | `HLS.L30.T29SNR.2026177T110304.v2.0` | HLS L30 (Fmask) | 2.78 | 0.33 | 0.43 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260629_20260711 | before | `HLS.L30.T29SPR.2026177T110304.v2.0` | HLS L30 (Fmask) | 2.78 | 1.00 | 0.99 | 1.00 | accepté | — |
| 044A_F018_20260629_20260711 | before | `LC08_L2SP_202037_20260626_02_T1` | Landsat C2 L2 (QA_PIXEL) | 2.78 | 0.00 | 0.02 | 0.00 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260629_20260711 | before | `LC08_L2SP_202038_20260626_02_T1` | Landsat C2 L2 (QA_PIXEL) | 2.78 | 1.00 | 1.00 | 1.00 | accepté | — |
| 044A_F018_20260629_20260711 | before | `HLS.S30.T29SNR.2026177T110651.v2.0` | HLS S30 (Fmask) | 2.78 | 0.33 | 0.43 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260629_20260711 | before | `HLS.S30.T29SPR.2026177T110651.v2.0` | HLS S30 (Fmask) | 2.78 | 0.66 | 0.99 | 1.00 | rejeté (qualité) | périm. cloud_shadow 19%, adjacent_cloud_shadow 11%, cloud 10% |
| 044A_F018_20260629_20260711 | before | `S2A_29SNR_20260626_0_L2A` | Sentinel-2 L2A (SCL) | 2.77 | 0.33 | 0.44 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260629_20260711 | before | `S2A_29SPR_20260626_1_L2A` | Sentinel-2 L2A (SCL) | 2.77 | 1.00 | 1.00 | 1.00 | accepté | — |
| 044A_F018_20260711_20260723 | after | `HLS.S30.T29SNR.2026205T110621.v2.0` | HLS S30 (Fmask) | 1.22 | 0.08 | 0.31 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260711_20260723 | after | `HLS.S30.T29SPR.2026205T110621.v2.0` | HLS S30 (Fmask) | 1.22 | 0.04 | 0.39 | 1.00 | rejeté (qualité) | périm. cloud 72%, cloud_shadow 28%, adjacent_cloud_shadow 8%, aerosol_high 5% ; témoin cloud 32%, aerosol_high 26%, cloud_shadow 23%, adjacent_cloud_shadow 9% |
| 044A_F018_20260711_20260723 | after | `S2C_29SNR_20260724_0_L2A` | Sentinel-2 L2A (SCL) | 1.23 | 0.14 | 0.36 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260711_20260723 | after | `S2C_29SPR_20260724_0_L2A` | Sentinel-2 L2A (SCL) | 1.23 | 0.50 | 0.65 | 1.00 | rejeté (qualité) | — |
| 044A_F018_20260711_20260723 | before | `HLS.S30.T29SNR.2026190T110619.v2.0` | HLS S30 (Fmask) | 1.78 | 0.33 | 0.43 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260711_20260723 | before | `HLS.S30.T29SPR.2026190T110619.v2.0` | HLS S30 (Fmask) | 1.78 | 0.54 | 0.96 | 1.00 | rejeté (qualité) | périm. adjacent_cloud_shadow 28%, cloud_shadow 15%, cloud 10% |
| 044A_F018_20260711_20260723 | before | `S2B_29SNR_20260709_0_L2A` | Sentinel-2 L2A (SCL) | 1.77 | 0.25 | 0.40 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260711_20260723 | before | `S2B_29SPR_20260709_0_L2A` | Sentinel-2 L2A (SCL) | 1.77 | 0.29 | 0.71 | 1.00 | rejeté (qualité) | — |
| 044A_F018_20260828_20260909 | before | `HLS.S30.T29SNR.2026237T110651.v2.0` | HLS S30 (Fmask) | 2.78 | 0.33 | 0.43 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260828_20260909 | before | `HLS.S30.T29SPR.2026237T110651.v2.0` | HLS S30 (Fmask) | 2.78 | 0.99 | 0.99 | 1.00 | accepté | — |
| 044A_F018_20260828_20260909 | before | `S2A_29SNR_20260825_0_L2A` | Sentinel-2 L2A (SCL) | 2.77 | 0.33 | 0.44 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260828_20260909 | before | `S2A_29SPR_20260825_1_L2A` | Sentinel-2 L2A (SCL) | 2.77 | 1.00 | 1.00 | 1.00 | accepté | — |
| 044A_F018_20260909_20260921 | after | `HLS.L30.T29SNR.2026265T110346.v2.0` | HLS L30 (Fmask) | 1.22 | 0.33 | 0.43 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260909_20260921 | after | `HLS.L30.T29SPR.2026265T110346.v2.0` | HLS L30 (Fmask) | 1.22 | 1.00 | 0.99 | 1.00 | accepté | — |
| 044A_F018_20260909_20260921 | after | `LC09_L2SP_202037_20260922_02_T1` | Landsat C2 L2 (QA_PIXEL) | 1.22 | 0.00 | 0.02 | 0.00 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260909_20260921 | after | `LC09_L2SP_202038_20260922_02_T1` | Landsat C2 L2 (QA_PIXEL) | 1.22 | 1.00 | 1.00 | 1.00 | accepté | — |
| 044A_F018_20260909_20260921 | after | `HLS.S30.T29SNR.2026265T110751.v2.0` | HLS S30 (Fmask) | 1.22 | 0.33 | 0.43 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260909_20260921 | after | `HLS.S30.T29SPR.2026265T110751.v2.0` | HLS S30 (Fmask) | 1.22 | 0.99 | 0.97 | 1.00 | accepté | témoin aerosol_high 3% |
| 044A_F018_20260909_20260921 | after | `S2C_29SNR_20260922_0_L2A` | Sentinel-2 L2A (SCL) | 1.23 | 0.33 | 0.44 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260909_20260921 | after | `S2C_29SPR_20260922_0_L2A` | Sentinel-2 L2A (SCL) | 1.23 | 1.00 | 1.00 | 1.00 | accepté | — |
| 044A_F018_20260909_20260921 | before | `HLS.L30.T29SNR.2026249T110341.v2.0` | HLS L30 (Fmask) | 2.78 | 0.33 | 0.35 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260909_20260921 | before | `HLS.L30.T29SPR.2026249T110341.v2.0` | HLS L30 (Fmask) | 2.78 | 0.69 | 0.51 | 1.00 | rejeté (qualité) | périm. aerosol_high 29%, cloud 10%, cloud_shadow 10%, adjacent_cloud_shadow 3% ; témoin aerosol_high 44%, cloud 27%, cloud_shadow 7%, adjacent_cloud_shadow 4% |
| 044A_F018_20260909_20260921 | before | `LC09_L2SP_202037_20260906_02_T1` | Landsat C2 L2 (QA_PIXEL) | 2.78 | 0.00 | 0.02 | 0.00 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260909_20260921 | before | `LC09_L2SP_202038_20260906_02_T1` | Landsat C2 L2 (QA_PIXEL) | 2.78 | 0.69 | 0.66 | 1.00 | rejeté (qualité) | périm. cloud_shadow 29%, dilated_cloud 2% ; témoin cloud 16%, cloud_shadow 16%, dilated_cloud 6% |
| 044A_F018_20260909_20260921 | before | `HLS.S30.T29SNR.2026250T110619.v2.0` | HLS S30 (Fmask) | 1.78 | 0.00 | 0.00 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260909_20260921 | before | `HLS.S30.T29SPR.2026250T110619.v2.0` | HLS S30 (Fmask) | 1.78 | 0.00 | 0.00 | 1.00 | rejeté (qualité) | périm. cloud 100%, aerosol_high 100% ; témoin cloud 100%, aerosol_high 95% |
| 044A_F018_20260909_20260921 | before | `S2B_29SNR_20260907_0_L2A` | Sentinel-2 L2A (SCL) | 1.77 | 0.00 | 0.00 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260909_20260921 | before | `S2B_29SPR_20260907_0_L2A` | Sentinel-2 L2A (SCL) | 1.77 | 0.00 | 0.00 | 1.00 | rejeté (qualité) | — |
| 044A_F018_20260921_20261003 | after | `HLS.S30.T29SNR.2026277T110831.v2.0` | HLS S30 (Fmask) | 1.22 | 0.00 | 0.05 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260921_20261003 | after | `HLS.S30.T29SPR.2026277T110831.v2.0` | HLS S30 (Fmask) | 1.22 | 0.01 | 0.23 | 1.00 | rejeté (qualité) | périm. cloud 91%, adjacent_cloud_shadow 33%, aerosol_high 20% ; témoin aerosol_high 72%, cloud 41%, adjacent_cloud_shadow 15% |
| 044A_F018_20260921_20261003 | after | `S2A_29SNR_20261004_0_L2A` | Sentinel-2 L2A (SCL) | 1.23 | 0.00 | 0.00 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20260921_20261003 | after | `S2A_29SPR_20261004_1_L2A` | Sentinel-2 L2A (SCL) | 1.23 | 0.01 | 0.04 | 1.00 | rejeté (qualité) | — |
| 044A_F018_20261003_20261015 | after | `HLS.L30.T29SNR.2026289T110347.v2.0` | HLS L30 (Fmask) | 1.22 | 0.33 | 0.39 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20261003_20261015 | after | `HLS.L30.T29SPR.2026289T110347.v2.0` | HLS L30 (Fmask) | 1.22 | 0.94 | 0.71 | 1.00 | rejeté (qualité) | périm. aerosol_high 4% ; témoin aerosol_high 16%, adjacent_cloud_shadow 10%, cloud_shadow 9%, cloud 5% |
| 044A_F018_20261003_20261015 | after | `LC08_L2SP_202037_20261016_02_T1` | Landsat C2 L2 (QA_PIXEL) | 1.22 | 0.00 | 0.01 | 0.00 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20261003_20261015 | after | `LC08_L2SP_202038_20261016_02_T1` | Landsat C2 L2 (QA_PIXEL) | 1.22 | 1.00 | 0.97 | 1.00 | accepté | témoin cloud_shadow 2% |
| 044A_F018_20261003_20261015 | after | `HLS.S30.T29SNR.2026290T111049.v2.0` | HLS S30 (Fmask) | 2.23 | 0.33 | 0.35 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20261003_20261015 | after | `HLS.S30.T29SPR.2026290T111049.v2.0` | HLS S30 (Fmask) | 2.23 | 0.99 | 0.83 | 1.00 | accepté | témoin aerosol_high 16%, adjacent_cloud_shadow 4% |
| 044A_F018_20261003_20261015 | after | `S2B_29SNR_20261017_0_L2A` | Sentinel-2 L2A (SCL) | 2.23 | 0.25 | 0.42 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20261003_20261015 | after | `S2B_29SPR_20261017_0_L2A` | Sentinel-2 L2A (SCL) | 2.23 | 0.86 | 0.94 | 1.00 | rejeté (qualité) | — |
| 044A_F018_20261003_20261015 | before | `HLS.L30.T29SNR.2026273T110345.v2.0` | HLS L30 (Fmask) | 2.78 | 0.33 | 0.43 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20261003_20261015 | before | `HLS.L30.T29SPR.2026273T110345.v2.0` | HLS L30 (Fmask) | 2.78 | 1.00 | 1.00 | 1.00 | accepté | — |
| 044A_F018_20261003_20261015 | before | `LC08_L2SP_202037_20260930_02_T1` | Landsat C2 L2 (QA_PIXEL) | 2.78 | 0.00 | 0.01 | 0.00 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20261003_20261015 | before | `LC08_L2SP_202038_20260930_02_T1` | Landsat C2 L2 (QA_PIXEL) | 2.78 | 1.00 | 1.00 | 1.00 | accepté | — |
| 044A_F018_20261003_20261015 | before | `HLS.S30.T29SNR.2026275T110901.v2.0` | HLS S30 (Fmask) | 0.78 | 0.03 | 0.16 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20261003_20261015 | before | `HLS.S30.T29SPR.2026275T110901.v2.0` | HLS S30 (Fmask) | 0.78 | 0.00 | 0.38 | 1.00 | rejeté (qualité) | périm. cloud_shadow 58%, cloud 51%, aerosol_high 19%, adjacent_cloud_shadow 13% ; témoin adjacent_cloud_shadow 24%, cloud_shadow 24%, cloud 20%, aerosol_high 17% |
| 044A_F018_20261003_20261015 | before | `S2C_29SNR_20261002_0_L2A` | Sentinel-2 L2A (SCL) | 0.77 | 0.25 | 0.27 | 0.33 | ne couvre pas la zone | ne couvre pas la zone (fill) |
| 044A_F018_20261003_20261015 | before | `S2C_29SPR_20261002_0_L2A` | Sentinel-2 L2A (SCL) | 0.77 | 0.70 | 0.79 | 1.00 | rejeté (qualité) | — |

Les désaccords (même acquisition, produits aux verdicts opposés) viennent des règles propres à chaque masque : par exemple le HLS L30 du 16 octobre exclut l'aérosol élevé et le voisinage de nuage (dilatation de 150 m), alors que le QA_PIXEL du Landsat de la même acquisition ne signale que quelques pour cent. Aucun des deux n'est tenu pour juste ici : le cas n'est pas compté comme confirmé, et le seuil n'est pas modifié.

### Presque-manques (hors cadre strict, Sentinel-2 tuile 29SPR, mesurés exactement)

| Fenêtre | Rôle | Scène | Excès sur 3,0 j | Clair |
|---|---|---|---:|---|
| 044A_F018_20260629_20260711 | after | 2026-07-14T11:22 | 0.23 j | 1.00 / 1.00 |
| 044A_F018_20260828_20260909 | after | 2026-09-12T11:22 | 0.23 j | 1.00 / 1.00 |

## Trois bornes, par famille

| Borne | Toutes familles | Sentinel-2 (S2 L2A, HLS S30) | Landsat (C2, HLS L30) |
|---|---:|---:|---:|
| Disponibilité au catalogue (toute qualité) | 4 | 3 | 3 |
| Possible (inconnus et désaccords inclus) | 2 | 0 | 2 |
| Confirmé (deux acquisitions acceptées) | 1 | 0 | 1 |

Fenêtres du groupe confirmé : 044A_F018_20260629_20260711 ; fenêtres de la borne possible : 044A_F018_20260629_20260711, 044A_F018_20261003_20261015. Acquisitions du développement exclues : LANDSAT:2026-08-13T11, LANDSAT:2026-08-29T11, S2:20260614T110621, S2:20260629T110619, S2:20260813T110621, S2:20260828T110619.

**Plusieurs produits ou distributeurs d'une même acquisition ne sont pas plusieurs groupes.**

Bandes visibles Sentinel-2 natives : {"product_id": "S2C_29SPR_20260614_0_L2A", "resolution_m": {"blue": 10.0, "green": 10.0, "red": 10.0}}.

## Variante « unités localement claires » (protocole 1.2.0, définie avant toute sélection)

Part des blocs de 60 m dont la fenêtre de contexte 21 × 21 cellules est claire à ≥ 95 % aux deux dates (Sentinel-2), indépendamment des signalements radar. Elle ne remplace pas l'analyse nominale.

| Fenêtre | Avant | Après | Paire | Part du périmètre conservée | Part du témoin conservée |
|---|---|---|---|---:|---:|
| 044A_F018_20260711_20260723 | S2B_29SPR_20260709_0_L2A | S2C_29SPR_20260724_0_L2A | rejetée | 0.0224 | 0.3271 |
| 044A_F018_20260909_20260921 | S2B_29SPR_20260907_0_L2A | S2C_29SPR_20260922_0_L2A | rejetée | 0.0 | 0.0 |
| 044A_F018_20261003_20261015 | S2C_29SPR_20261002_0_L2A | S2B_29SPR_20261017_0_L2A | rejetée | 0.1921 | 0.4927 |

## Ce qu'il faudrait pour un lot strict, et reproduction

1. Il manque 2 groupe(s) pour atteindre 3 : observations optiques **datées à ≤ 3,0 j de deux acquisitions radar** pour au moins trois fenêtres hors développement, sans acquisition partagée et avec les seuils nominaux (nouvelles acquisitions radar avec planification optique, imagerie très haute résolution ou observations de site fournies par OCP / UM6P) ; ou un plan exploratoire séparé, jamais appelé réserve stricte.
2. Les scènes « après » physiquement absentes ne se rattrapent pas ; les paires nuageuses ne se corrigent pas.
3. Reproduction hors ligne : `python scripts/verify_optical_quality.py` recalcule les fractions, les causes (bits), les statuts, les paires et les trois bornes à partir des recadrages QA stockés (`qa_chips/*.tif`, empreintes dans `inventory.json`) sans réseau ni jeton.


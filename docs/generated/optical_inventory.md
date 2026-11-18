# Inventaire des observations optiques pour une référence stricte de réserve

Généré le 2026-11-18T01:56:05+00:00 par `scripts/inventory_optical_references.py` (rapport : `scripts/report_optical_inventory.py`), à partir de l'étude publiée `20261116T151130Z`. **Indépendant des valeurs radar** : seuls les instants des acquisitions radar et leur qualité sont utilisés. Critères figés dans le [protocole 1.2.0](../../cases/benguerir-surface-study/protocol_v1.2.0.json) (`optical_inventory`) : avant ≤ début de l'acquisition radar antérieure et au plus 3,0 j avant ; après ≥ début de l'acquisition postérieure et au plus 3,0 j après ; instants UTC exacts, aucun arrondi.

## Catalogues interrogés (réponses brutes conservées, empreintes ci-dessous)

| Source | Requête (UTC) | Pages | Résultats annoncés | Uniques | Complet | Réponse |
|---|---|---:|---:|---:|---|---|
| `s2_l2a_earthsearch` | 2026-11-18T01:54:18+00:00 | 2 | 67 | 67 | True | catalogue_responses/s2_l2a_earthsearch.json.gz (sha256 bf8da307f696) |
| `hls_s30_cmr` | 2026-11-18T01:54:29+00:00 | 1 | 65 | 65 | True | catalogue_responses/hls_s30_cmr.json.gz (sha256 99e31bf91983) |
| `hls_l30_cmr` | 2026-11-18T01:54:40+00:00 | 1 | 32 | 32 | True | catalogue_responses/hls_l30_cmr.json.gz (sha256 408ead08fbee) |
| `landsat_c2_l2_earthsearch` | 2026-11-18T01:54:42+00:00 | 2 | 34 | 34 | True | catalogue_responses/landsat_c2_l2_earthsearch.json.gz (sha256 d022c08d4c31) |

Emprise (WGS84) : -7.9135, 32.1641, -7.7417, 32.3480 ; période : 2026-06-09T05:46:43Z → 2026-10-23T05:46:40Z. Une acquisition physique est identifiée à travers les distributeurs : une prise de vue Sentinel-2 (datatake) couvre les tuiles 29SPR et 29SNR ; un granule HLS S30 est cette même acquisition ; un granule HLS L30 ou une scène Landsat C2 est une acquisition Landsat (même date et même heure = un passage). Une paire avant/après doit venir d'une seule famille de capteurs.

## Fenêtres radar HH avec référence suffisante

| Fenêtre | Rôle | Scènes strictes avant | après | Paires même famille | Paires S2 utilisables (critères nominaux) |
|---|---|---:|---:|---:|---:|
| 044A_F018_20260617_20260629 | développement | 4 | 4 | 16 | 1 |
| 044A_F018_20260629_20260711 | réserve candidate | 8 | 4 | 16 | 16 |
| 044A_F018_20260711_20260723 | réserve candidate | 4 | 4 | 16 | 0 |
| 044A_F018_20260816_20260828 | développement | 8 | 8 | 32 | 1 |
| 044A_F018_20260828_20260909 | réserve candidate | 4 | 0 | 0 | 0 |
| 044A_F018_20260909_20260921 | réserve candidate | 8 | 8 | 32 | 0 |
| 044A_F018_20260921_20261003 | réserve candidate | 0 | 4 | 0 | 0 |
| 044A_F018_20261003_20261015 | réserve candidate | 8 | 8 | 32 | 0 |

## Sentinel-2 L2A de la tuile 29SPR dans le cadre strict (fenêtres hors développement)

Masque recalculé sur le périmètre et le témoin (SCL 4, 5, 6 = clair) ; seuils nominaux 0,90 (périmètre) et 0,80 (témoin). Le pourcentage nuageux de la tuile n'est pas utilisé.

| Fenêtre | Rôle | Scène (UTC) | Décalage (j) | Clair périmètre | Clair témoin | Utilisable | Raison |
|---|---|---|---:|---:|---:|---|---|
| 044A_F018_20260629_20260711 | before | 2026-06-26T11:22 | 2.77 | 1.00 | 1.00 | True | within the strict bracket |
| 044A_F018_20260711_20260723 | before | 2026-07-09T11:22 | 1.77 | 0.29 | 0.71 | False | within the strict bracket; local clear fraction 0.29 study / 0.71 control (required 0.90 / 0.80) |
| 044A_F018_20260711_20260723 | after | 2026-07-24T11:22 | 1.23 | 0.50 | 0.65 | False | within the strict bracket; local clear fraction 0.50 study / 0.65 control (required 0.90 / 0.80) |
| 044A_F018_20260828_20260909 | before | 2026-08-25T11:22 | 2.77 | 1.00 | 1.00 | True | within the strict bracket |
| 044A_F018_20260909_20260921 | before | 2026-09-07T11:22 | 1.77 | 0.00 | 0.00 | False | within the strict bracket; local clear fraction 0.00 study / 0.00 control (required 0.90 / 0.80) |
| 044A_F018_20260909_20260921 | after | 2026-09-22T11:22 | 1.23 | 1.00 | 1.00 | True | within the strict bracket |
| 044A_F018_20260921_20261003 | after | 2026-10-04T11:22 | 1.23 | 0.01 | 0.04 | False | within the strict bracket; local clear fraction 0.01 study / 0.04 control (required 0.90 / 0.80) |
| 044A_F018_20261003_20261015 | before | 2026-10-02T11:22 | 0.77 | 0.70 | 0.79 | False | within the strict bracket; local clear fraction 0.70 study / 0.79 control (required 0.90 / 0.80) |
| 044A_F018_20261003_20261015 | after | 2026-10-17T11:22 | 2.23 | 0.86 | 0.94 | False | within the strict bracket; local clear fraction 0.86 study / 0.94 control (required 0.90 / 0.80) |

### Presque-manques (hors cadre strict, mesurés exactement)

| Fenêtre | Rôle | Scène | Excès sur 3,0 j | Clair |
|---|---|---|---:|---|
| 044A_F018_20260629_20260711 | after | 2026-07-14T11:22 | 0.23 j | 1.00 / 1.00 |
| 044A_F018_20260828_20260909 | after | 2026-09-12T11:22 | 0.23 j | 1.00 / 1.00 |

## Nombre maximal de groupes stricts admissibles réellement disponibles

- **Critères nominaux de qualité locale, toutes familles : 1 groupe(s) strict(s) de réserve admissible(s) au maximum** (3 requis) ; par famille : Sentinel-2 0, Landsat/HLS L30 1 (30 m ; masque Fmask dont la disposition des bits n'a été lue que sur un miroir tiers : **diagnostic non vérifié**).
- Disponibilité au catalogue **sans** contrôle de qualité (S2, HLS, Landsat, même famille de capteurs, acquisitions physiques distinctes, hors acquisitions du développement) : 4 groupe(s) au plus ; fenêtres : 044A_F018_20260629_20260711, 044A_F018_20260711_20260723, 044A_F018_20260909_20260921, 044A_F018_20261003_20261015.

- Par famille, disponibilité au catalogue sans contrôle de qualité : Sentinel-2 (dont HLS S30) 3 groupe(s) (044A_F018_20260711_20260723, 044A_F018_20260909_20260921, 044A_F018_20261003_20261015) ; Landsat (Landsat C2, HLS L30) 3 groupe(s) (044A_F018_20260629_20260711, 044A_F018_20260909_20260921, 044A_F018_20261003_20261015).

Les paires Sentinel-2 des fenêtres hors développement échouent toutes à la qualité locale (tableau ci-dessus) ou à la fenêtre temporelle. Les paires de la famille Landsat (30 m) existent au catalogue pour les fenêtres ci-dessus, mais leur qualité locale **n'a pas pu être évaluée** (voir ci-dessous) : ce nombre est une borne supérieure d'**existence**, pas un nombre de groupes admissibles. **Plusieurs produits d'une même acquisition ne sont pas plusieurs groupes.**

## Accès et lecture des produits 30 m

- `HLS.L30.T29SNR.2026177T110304.v2.0` : Fmask — accessible_with_earthdata_credential (1112579 octets)
- `HLS.L30.T29SNR.2026193T110309.v2.0` : Fmask — accessible_with_earthdata_credential (1985293 octets)
- `HLS.L30.T29SPR.2026177T110304.v2.0` : Fmask — accessible_with_earthdata_credential (875642 octets)
- `HLS.L30.T29SPR.2026193T110309.v2.0` : Fmask — accessible_with_earthdata_credential (1444839 octets)
- `LC08_L2SP_202037_20260626_02_T1` : qa_pixel — not_attempted_s3_requester_pays
- `LC08_L2SP_202037_20260712_02_T1` : qa_pixel — not_attempted_s3_requester_pays
- `LC08_L2SP_202038_20260626_02_T1` : qa_pixel — not_attempted_s3_requester_pays
- `LC08_L2SP_202038_20260712_02_T1` : qa_pixel — not_attempted_s3_requester_pays
- `HLS.L30.T29SNR.2026249T110341.v2.0` : Fmask — accessible_with_earthdata_credential (1014088 octets)
- `HLS.L30.T29SNR.2026265T110346.v2.0` : Fmask — accessible_with_earthdata_credential (1036297 octets)
- `HLS.L30.T29SPR.2026249T110341.v2.0` : Fmask — accessible_with_earthdata_credential (1456641 octets)
- `HLS.L30.T29SPR.2026265T110346.v2.0` : Fmask — accessible_with_earthdata_credential (873304 octets)
- `LC09_L2SP_202037_20260906_02_T1` : qa_pixel — not_attempted_s3_requester_pays
- `LC09_L2SP_202037_20260922_02_T1` : qa_pixel — not_attempted_s3_requester_pays
- `LC09_L2SP_202038_20260906_02_T1` : qa_pixel — not_attempted_s3_requester_pays
- `LC09_L2SP_202038_20260922_02_T1` : qa_pixel — not_attempted_s3_requester_pays
- `HLS.L30.T29SNR.2026273T110345.v2.0` : Fmask — accessible_with_earthdata_credential (901938 octets)
- `HLS.L30.T29SNR.2026289T110347.v2.0` : Fmask — accessible_with_earthdata_credential (1493183 octets)
- `HLS.L30.T29SPR.2026273T110345.v2.0` : Fmask — accessible_with_earthdata_credential (599270 octets)
- `HLS.L30.T29SPR.2026289T110347.v2.0` : Fmask — accessible_with_earthdata_credential (1853833 octets)
- `LC08_L2SP_202037_20260930_02_T1` : qa_pixel — not_attempted_s3_requester_pays
- `LC08_L2SP_202037_20261016_02_T1` : qa_pixel — not_attempted_s3_requester_pays
- `LC08_L2SP_202038_20260930_02_T1` : qa_pixel — not_attempted_s3_requester_pays
- `LC08_L2SP_202038_20261016_02_T1` : qa_pixel — not_attempted_s3_requester_pays

### Qualité locale des scènes HLS L30 (tuile 29SPR) dans le cadre strict — diagnostic non vérifié

| Produit | Statut | Clair périmètre | Clair témoin |
|---|---|---:|---:|
| `HLS.L30.T29SPR.2026177T110304.v2.0` | ok_unverified_bit_layout | 1.00 | 1.00 |
| `HLS.L30.T29SPR.2026193T110309.v2.0` | ok_unverified_bit_layout | 1.00 | 0.94 |
| `HLS.L30.T29SPR.2026249T110341.v2.0` | ok_unverified_bit_layout | 0.79 | 0.65 |
| `HLS.L30.T29SPR.2026265T110346.v2.0` | ok_unverified_bit_layout | 1.00 | 1.00 |
| `HLS.L30.T29SPR.2026273T110345.v2.0` | ok_unverified_bit_layout | 1.00 | 1.00 |
| `HLS.L30.T29SPR.2026289T110347.v2.0` | ok_unverified_bit_layout | 0.98 | 0.79 |

Pour la paire du 30 septembre et du 16 octobre (fenêtre 3–15 octobre), la fraction claire du témoin est 0,79 pour un seuil nominal de 0,80 : la fenêtre n'est **pas** retenue, le seuil n'est pas assoupli.

Le tableau des bits du Fmask HLS (Guide utilisateur HLS v2, tableau 4) est une image : il n'a pas pu être lu en texte pendant ce travail, et l'installation d'un lecteur PDF a été refusée par l'environnement. **Aucun bit de Fmask n'a donc été interprété** et aucun pourcentage nuageux de tuile n'a été utilisé comme qualité locale. Les bits de QA_PIXEL de Landsat Collection 2 (niveau 2) sont documentés par l'USGS, mais l'accès aux produits exige EarthExplorer/M2M avec compte ou le stockage AWS à la charge du demandeur : non disponible ici, aucun achat ni compte ajouté. Résolution : 30 m ; une unité de 60 m = 2 × 2 pixels, et agrandir une image ne crée aucun détail ; un usage exigerait un amendement justifiant la taille des unités et la comparaison au radar.

Bandes visibles Sentinel-2 natives : {"product_id": "S2C_29SPR_20260614_0_L2A", "resolution_m": {"blue": 10.0, "green": 10.0, "red": 10.0}} (disponibles à 10 m dans les COG ; les images actuelles du paquet sont sur la grille de 20 m de l'analyse).

## Variante « unités localement claires » (protocole 1.2.0, définie avant toute sélection)

Part des blocs de 60 m (entièrement dans la zone) dont la fenêtre de contexte 21 × 21 cellules est claire à ≥ 95 % aux deux dates, indépendamment des signalements radar. Elle ne remplace pas l'analyse nominale et ne peut pas, seule, étayer une validation.

| Fenêtre | Avant | Après | Nominal utilisable | Part des blocs du périmètre conservés | Part des blocs du témoin conservés |
|---|---|---|---|---:|---:|
| 044A_F018_20260711_20260723 | S2B_29SPR_20260709_0_L2A | S2C_29SPR_20260724_0_L2A | False | 0.0224 | 0.3271 |
| 044A_F018_20260909_20260921 | S2B_29SPR_20260907_0_L2A | S2C_29SPR_20260922_0_L2A | False | 0.0 | 0.0 |
| 044A_F018_20261003_20261015 | S2C_29SPR_20261002_0_L2A | S2B_29SPR_20261017_0_L2A | False | 0.1921 | 0.4927 |

Le changement d'univers est massif (au plus quelques dizaines de pour cent du témoin, quasi rien dans le périmètre) : la variante ne rend aucune fenêtre exploitable.

## Constat d'insuffisance et observations nécessaires

1. Aucun lot strict de réserve n'est constructible avec les archives publiques consultées : 1 groupe admissible au maximum (famille Landsat, 30 m, disposition des bits du Fmask non vérifiée officiellement), 0 en Sentinel-2, pour 3 requis.
2. Les scènes « après » manquantes sont **physiquement absentes** pour certaines fenêtres (ex. 28 août–9 septembre : aucune scène Sentinel-2 ou Landsat dans les 3,0 j après le 9 septembre 05:46 UTC ; la plus proche est à 3,2 j) : on ne peut pas les obtenir a posteriori.
3. Les paires nuageuses (7 septembre, 4 octobre, 9 juillet…) ne se corrigent pas.
4. Ce qui pourrait combler le manque : observations de site ou imagerie très haute résolution **datées à ≤ 3 jours de deux acquisitions radar** d'au moins trois fenêtres hors développement et sans acquisition partagée ; ou de **nouvelles acquisitions radar** futures avec une planification optique prospective ; ou un plan d'évaluation exploratoire séparé, jamais appelé réserve stricte.
5. Tâches nécessitant une intervention : lire le tableau 4 du Guide HLS v2 (image) pour interpréter le Fmask ; obtenir (si le porteur du projet l'autorise) un accès Landsat C2 L2 ; décider si les produits à 30 m sont acceptables pour des unités de 60 m.


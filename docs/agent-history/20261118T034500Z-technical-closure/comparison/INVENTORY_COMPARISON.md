# Comparaison des inventaires optiques : protocole 1.2.0 (avant) → protocole 1.3.1 (après)

Généré par `scripts/compare_optical_inventories.py` à partir des deux `inventory.json` / `inventory.csv`.

## Bornes de groupes stricts de réserve (3 requis)

| Grandeur | Avant (1.2.0) | Après (1.3.1) |
|---|---:|---:|
| Disponibilité au catalogue, toute qualité | 4 | 4 |
| Qualité nominale, critères de l'époque (« admissibles ») | 1 | — (remplacé par les bornes ci-dessous) |
| Possible (inconnus et désaccords inclus) | non calculée | 2 |
| Confirmé (deux acquisitions acceptées par leurs produits) | non calculé | 1 |

## Statuts de qualité par source (lignes de l'inventaire, cadre ≤ 8 j)

| Source | Avant : statuts | Après : statuts |
|---|---|---|
| hls-l30-v2.0 | {"not_assessed": 18, "ok": 12} | {"unknown_not_read": 18, "accepted": 4, "rejected_coverage": 6, "rejected_quality": 2} |
| hls-s30-v2.0 | {"not_assessed": 60} | {"unknown_not_read": 42, "rejected_quality": 6, "rejected_coverage": 9, "accepted": 3} |
| landsat-c2-l2 | {"not_assessed": 20, "ok": 12} | {"unknown_not_read": 20, "rejected_coverage": 6, "accepted": 5, "rejected_quality": 1} |
| sentinel-2-l2a | {"not_assessed": 32, "ok": 31} | {"unknown_not_read": 23, "accepted": 19, "rejected_coverage": 9, "rejected_quality": 12} |

## Produits du cadre strict (fenêtres hors développement) dont le statut ou les fractions changent

| Produit | Avant (statut, clair périm./témoin) | Après (statut, clair périm./témoin) |
|---|---|---|
| `S2A_29SPR_20260626_1_L2A` | ok, 1.00 / 1.00 | accepted, 1.00 / 1.00 |
| `S2A_29SNR_20260626_0_L2A` | not_assessed, — / — | rejected_coverage, 0.33 / 0.44 |
| `HLS.S30.T29SPR.2026177T110651.v2.0` | not_assessed, — / — | rejected_quality, 0.66 / 0.99 |
| `HLS.S30.T29SNR.2026177T110651.v2.0` | not_assessed, — / — | rejected_coverage, 0.33 / 0.43 |
| `HLS.L30.T29SPR.2026177T110304.v2.0` | ok, 1.00 / 1.00 | accepted, 1.00 / 0.99 |
| `HLS.L30.T29SNR.2026177T110304.v2.0` | ok, 1.00 / 1.00 | rejected_coverage, 0.33 / 0.43 |
| `HLS.L30.T29SNR.2026193T110309.v2.0` | ok, 1.00 / 0.94 | rejected_coverage, 0.33 / 0.37 |
| `HLS.L30.T29SPR.2026193T110309.v2.0` | ok, 1.00 / 0.94 | accepted, 0.99 / 0.93 |
| `LC08_L2SP_202037_20260626_02_T1` | ok, 1.00 / 1.00 | rejected_coverage, 0.00 / 0.02 |
| `LC08_L2SP_202038_20260626_02_T1` | ok, 1.00 / 1.00 | accepted, 1.00 / 1.00 |
| `LC08_L2SP_202037_20260712_02_T1` | ok, 1.00 / 0.94 | rejected_coverage, 0.00 / 0.01 |
| `LC08_L2SP_202038_20260712_02_T1` | ok, 1.00 / 0.94 | accepted, 1.00 / 0.99 |
| `S2B_29SPR_20260709_0_L2A` | ok, 0.29 / 0.71 | rejected_quality, 0.29 / 0.71 |
| `S2B_29SNR_20260709_0_L2A` | not_assessed, — / — | rejected_coverage, 0.25 / 0.40 |
| `S2C_29SPR_20260724_0_L2A` | ok, 0.50 / 0.65 | rejected_quality, 0.50 / 0.65 |
| `S2C_29SNR_20260724_0_L2A` | not_assessed, — / — | rejected_coverage, 0.14 / 0.36 |
| `HLS.S30.T29SPR.2026190T110619.v2.0` | not_assessed, — / — | rejected_quality, 0.54 / 0.96 |
| `HLS.S30.T29SNR.2026190T110619.v2.0` | not_assessed, — / — | rejected_coverage, 0.33 / 0.43 |
| `HLS.S30.T29SPR.2026205T110621.v2.0` | not_assessed, — / — | rejected_quality, 0.04 / 0.39 |
| `HLS.S30.T29SNR.2026205T110621.v2.0` | not_assessed, — / — | rejected_coverage, 0.08 / 0.31 |
| `S2A_29SPR_20260825_1_L2A` | ok, 1.00 / 1.00 | accepted, 1.00 / 1.00 |
| `S2A_29SNR_20260825_0_L2A` | not_assessed, — / — | rejected_coverage, 0.33 / 0.44 |
| `HLS.S30.T29SPR.2026237T110651.v2.0` | not_assessed, — / — | accepted, 0.99 / 0.99 |
| `HLS.S30.T29SNR.2026237T110651.v2.0` | not_assessed, — / — | rejected_coverage, 0.33 / 0.43 |
| `S2B_29SPR_20260907_0_L2A` | ok, 0.00 / 0.00 | rejected_quality, 0.00 / 0.00 |
| `S2B_29SNR_20260907_0_L2A` | not_assessed, — / — | rejected_coverage, 0.00 / 0.00 |
| `S2C_29SPR_20260922_0_L2A` | ok, 1.00 / 1.00 | accepted, 1.00 / 1.00 |
| `S2C_29SNR_20260922_0_L2A` | not_assessed, — / — | rejected_coverage, 0.33 / 0.44 |
| `HLS.S30.T29SPR.2026250T110619.v2.0` | not_assessed, — / — | rejected_quality, 0.00 / 0.00 |
| `HLS.S30.T29SNR.2026250T110619.v2.0` | not_assessed, — / — | rejected_coverage, 0.00 / 0.00 |
| `HLS.S30.T29SPR.2026265T110751.v2.0` | not_assessed, — / — | accepted, 0.99 / 0.97 |
| `HLS.S30.T29SNR.2026265T110751.v2.0` | not_assessed, — / — | rejected_coverage, 0.33 / 0.43 |
| `HLS.L30.T29SNR.2026249T110341.v2.0` | ok, 0.79 / 0.65 | rejected_coverage, 0.33 / 0.35 |
| `HLS.L30.T29SPR.2026249T110341.v2.0` | ok, 0.79 / 0.65 | rejected_quality, 0.69 / 0.51 |
| `HLS.L30.T29SNR.2026265T110346.v2.0` | ok, 1.00 / 1.00 | rejected_coverage, 0.33 / 0.43 |
| `HLS.L30.T29SPR.2026265T110346.v2.0` | ok, 1.00 / 1.00 | accepted, 1.00 / 0.99 |
| `LC09_L2SP_202037_20260906_02_T1` | ok, 0.79 / 0.65 | rejected_coverage, 0.00 / 0.02 |
| `LC09_L2SP_202038_20260906_02_T1` | ok, 0.79 / 0.65 | rejected_quality, 0.69 / 0.66 |
| `LC09_L2SP_202037_20260922_02_T1` | ok, 1.00 / 1.00 | rejected_coverage, 0.00 / 0.02 |
| `LC09_L2SP_202038_20260922_02_T1` | ok, 1.00 / 1.00 | accepted, 1.00 / 1.00 |
| `S2A_29SPR_20261004_1_L2A` | ok, 0.01 / 0.04 | rejected_quality, 0.01 / 0.04 |
| `S2A_29SNR_20261004_0_L2A` | not_assessed, — / — | rejected_coverage, 0.00 / 0.00 |
| `HLS.S30.T29SPR.2026277T110831.v2.0` | not_assessed, — / — | rejected_quality, 0.01 / 0.23 |
| `HLS.S30.T29SNR.2026277T110831.v2.0` | not_assessed, — / — | rejected_coverage, 0.00 / 0.05 |
| `S2C_29SPR_20261002_0_L2A` | ok, 0.70 / 0.79 | rejected_quality, 0.70 / 0.79 |
| `S2C_29SNR_20261002_0_L2A` | not_assessed, — / — | rejected_coverage, 0.25 / 0.27 |
| `S2B_29SPR_20261017_0_L2A` | ok, 0.86 / 0.94 | rejected_quality, 0.86 / 0.94 |
| `S2B_29SNR_20261017_0_L2A` | not_assessed, — / — | rejected_coverage, 0.25 / 0.42 |
| `HLS.S30.T29SPR.2026275T110901.v2.0` | not_assessed, — / — | rejected_quality, 0.00 / 0.38 |
| `HLS.S30.T29SNR.2026275T110901.v2.0` | not_assessed, — / — | rejected_coverage, 0.03 / 0.16 |
| `HLS.S30.T29SPR.2026290T111049.v2.0` | not_assessed, — / — | accepted, 0.99 / 0.83 |
| `HLS.S30.T29SNR.2026290T111049.v2.0` | not_assessed, — / — | rejected_coverage, 0.33 / 0.35 |
| `HLS.L30.T29SNR.2026273T110345.v2.0` | ok, 1.00 / 1.00 | rejected_coverage, 0.33 / 0.43 |
| `HLS.L30.T29SPR.2026273T110345.v2.0` | ok, 1.00 / 1.00 | accepted, 1.00 / 1.00 |
| `HLS.L30.T29SPR.2026289T110347.v2.0` | ok, 0.98 / 0.79 | rejected_quality, 0.94 / 0.71 |
| `HLS.L30.T29SNR.2026289T110347.v2.0` | ok, 0.98 / 0.79 | rejected_coverage, 0.33 / 0.39 |
| `LC08_L2SP_202037_20260930_02_T1` | ok, 1.00 / 1.00 | rejected_coverage, 0.00 / 0.01 |
| `LC08_L2SP_202038_20260930_02_T1` | ok, 1.00 / 1.00 | accepted, 1.00 / 1.00 |
| `LC08_L2SP_202037_20261016_02_T1` | ok, 0.98 / 0.79 | rejected_coverage, 0.00 / 0.01 |
| `LC08_L2SP_202038_20261016_02_T1` | ok, 0.98 / 0.79 | accepted, 1.00 / 0.97 |

Les écarts de fractions pour un même produit viennent de la règle (ajout de la neige/glace et de l'aérosol élevé pour HLS, fill compté comme manquant) et de la fenêtre de lecture ; les nouveaux statuts « ne couvre pas la zone » concernent des produits d'une autre tuile ou d'une autre ligne WRS.


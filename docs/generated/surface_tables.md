# Tables de l'étude de surface — exécution 20261118T020728Z

Générées par `scripts/report_surface_tables.py` à partir de `study.json` ; aucun nombre n'est saisi à la main.

## Dates et lots

| Lot | Collection / CRID | Acquisitions | Utilisables | Fenêtres | Calculées | Lacunes |
|---|---|---:|---:|---:|---:|---|
| asc_T044_F018_P05023 | NISAR_L2_GCOV_PROVISIONAL_V1 / P05023 | 10 | 10 | 9 | 9 | 2026-07-23 → 2026-08-16 (24 j) |
| desc_T023_F072_P05023 | NISAR_L2_GCOV_PROVISIONAL_V1 / P05023 | 9 | 8 | 8 | 6 | 2026-07-21 → 2026-08-14 (24 j) |
| desc_T023_F072_P05036 | NISAR_L2_GCOV_V1 / P05036 | 2 | 2 | 1 | 1 | — |

## Fenêtres (HH, observable principal)

| Fenêtre | Orbite | Durée | Δ périmètre (dB) | Δ périmètre − témoin (dB) | Couples de référence | σ témoin (dB) | Fraction signalée périmètre | témoin | Rapport (IC 95 %) | Dév. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| 2026-06-17 → 2026-06-29 | ascending | 12 | -0.11 | -0.03 | 4 | 1.21 | 0.0195 | 0.0096 | 2.03 [1.46 ; 2.80] | oui |
| 2026-06-29 → 2026-07-11 | ascending | 12 | -0.03 | -0.04 | 3 | 1.26 | 0.0141 | 0.0091 | 1.55 [0.96 ; 2.29] |  |
| 2026-07-11 → 2026-07-23 | ascending | 12 | 0.04 | -0.01 | 4 | 1.16 | 0.0181 | 0.0110 | 1.65 [0.90 ; 2.64] |  |
| 2026-07-23 → 2026-08-16 | ascending | 24 | 0.29 | -0.01 | insufficient_baseline | — | — | — | —  |  |
| 2026-08-16 → 2026-08-28 | ascending | 12 | 0.02 | 0.02 | 4 | 1.14 | 0.0136 | 0.0106 | 1.29 [0.71 ; 2.05] | oui |
| 2026-08-28 → 2026-09-09 | ascending | 12 | -0.14 | -0.21 | 3 | 1.24 | 0.0154 | 0.0101 | 1.52 [1.01 ; 2.15] |  |
| 2026-09-09 → 2026-09-21 | ascending | 12 | -0.08 | -0.07 | 4 | 1.18 | 0.0131 | 0.0100 | 1.31 [0.80 ; 2.01] |  |
| 2026-09-21 → 2026-10-03 | ascending | 12 | 0.22 | 0.24 | 3 | 1.20 | 0.0162 | 0.0099 | 1.64 [1.01 ; 2.48] |  |
| 2026-10-03 → 2026-10-15 | ascending | 12 | 0.18 | 0.01 | 4 | 1.27 | 0.0128 | 0.0080 | 1.61 [0.93 ; 2.52] |  |
| 2026-06-27 → 2026-07-09 | descending | 12 | 0.04 | -0.04 | insufficient_baseline | — | — | — | —  |  |
| 2026-07-09 → 2026-07-21 | descending | 12 | 0.01 | 0.02 | insufficient_baseline | — | — | — | —  |  |
| 2026-07-21 → 2026-08-14 | descending | 24 | 0.23 | 0.00 | insufficient_baseline | — | — | — | —  |  |
| 2026-08-14 → 2026-08-26 | descending | 12 | -0.09 | -0.09 | insufficient_baseline | — | — | — | —  |  |
| 2026-08-26 → 2026-09-07 (rejetée) | descending | 12 | — | — | not_applicable | — | — | — | —  |  |
| 2026-09-07 → 2026-09-19 (rejetée) | descending | 12 | — | — | not_applicable | — | — | — | —  |  |
| 2026-09-19 → 2026-10-01 | descending | 12 | 0.16 | 0.09 | insufficient_baseline | — | — | — | —  |  |
| 2026-10-01 → 2026-10-13 | descending | 12 | 0.25 | -0.13 | insufficient_baseline | — | — | — | —  |  |
| 2026-10-25 → 2026-11-06 | descending | 12 | 0.70 | 0.14 | insufficient_baseline | — | — | — | —  |  |

## Δγ⁰ HH agrégé par zone et par fenêtre (dB, puissance linéaire avant conversion)

| Fenêtre | Orbite | Durée | study | control_1_2km | control_2_4km | panels_outside | Z1 | N1 | N2 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-06-17 → 2026-06-29 | ascending | 12 | -0.11 | -0.09 | -0.08 | -0.11 | 0.96 | -2.48 | -2.26 |
| 2026-06-29 → 2026-07-11 | ascending | 12 | -0.03 | 0.00 | 0.02 | -0.02 | 0.94 | 3.38 | 0.08 |
| 2026-07-11 → 2026-07-23 | ascending | 12 | 0.04 | 0.06 | 0.04 | -0.03 | -1.65 | -0.87 | -0.86 |
| 2026-07-23 → 2026-08-16 | ascending | 24 | 0.29 | 0.31 | 0.30 | 0.40 | 3.82 | 2.30 | 0.31 |
| 2026-08-16 → 2026-08-28 | ascending | 12 | 0.02 | -0.02 | 0.01 | -0.03 | -2.01 | -6.59 | 3.49 |
| 2026-08-28 → 2026-09-09 | ascending | 12 | -0.14 | 0.08 | 0.08 | -0.11 | 0.19 | -1.49 | -0.83 |
| 2026-09-09 → 2026-09-21 | ascending | 12 | -0.08 | 0.02 | -0.03 | -0.01 | -0.44 | 1.17 | -0.43 |
| 2026-09-21 → 2026-10-03 | ascending | 12 | 0.22 | -0.05 | -0.01 | 0.10 | -2.82 | 4.15 | -0.74 |
| 2026-10-03 → 2026-10-15 | ascending | 12 | 0.18 | 0.17 | 0.17 | 0.20 | -0.51 | -0.94 | 3.04 |
| 2026-06-27 → 2026-07-09 | descending | 12 | 0.04 | 0.05 | 0.08 | 0.04 | 1.41 | 3.63 | -0.66 |
| 2026-07-09 → 2026-07-21 | descending | 12 | 0.01 | 0.01 | -0.01 | 0.03 | -2.78 | 0.80 | -2.83 |
| 2026-07-21 → 2026-08-14 | descending | 24 | 0.23 | 0.25 | 0.22 | 0.18 | 3.93 | 1.03 | 0.54 |
| 2026-08-14 → 2026-08-26 | descending | 12 | -0.09 | 0.00 | -0.00 | -0.09 | -1.68 | -5.28 | 0.13 |
| 2026-08-26 → 2026-09-07 | descending | 12 | — | — | — | — | — | — | — |
| 2026-09-07 → 2026-09-19 | descending | 12 | — | — | — | — | — | — | — |
| 2026-09-19 → 2026-10-01 | descending | 12 | 0.16 | 0.05 | 0.08 | -0.00 | -3.36 | 4.06 | -0.34 |
| 2026-10-01 → 2026-10-13 | descending | 12 | 0.25 | 0.41 | 0.37 | 0.02 | 0.59 | -0.49 | 1.34 |
| 2026-10-25 → 2026-11-06 | descending | 12 | 0.70 | 0.54 | 0.57 | 0.72 | 1.10 | 0.03 | 0.31 |

## Z1 : signe de Δγ⁰ HH sur des fenêtres des deux orbites qui se recouvrent (≥ 6 jours) — même signe : 4/5

| Ascendante | Descendante | Z1 asc. (dB) | Z1 desc. (dB) | Même signe |
|---|---|---:|---:|---|
| 2026-06-29 → 2026-07-11 | 2026-06-27 → 2026-07-09 | 0.94 | 1.41 | oui |
| 2026-07-11 → 2026-07-23 | 2026-07-09 → 2026-07-21 | -1.65 | -2.78 | oui |
| 2026-08-16 → 2026-08-28 | 2026-08-14 → 2026-08-26 | -2.01 | -1.68 | oui |
| 2026-09-21 → 2026-10-03 | 2026-09-19 → 2026-10-01 | -2.82 | -3.36 | oui |
| 2026-10-03 → 2026-10-15 | 2026-10-01 → 2026-10-13 | -0.51 | 0.59 | non |

## Appui optique par couple Sentinel-2 distinct

| Mode | Comparaisons radar | Couples optiques distincts | Couples avec IC > 1 |
|---|---:|---:|---:|
| strict | 2 | 2 | 2 |
| exploratory | 5 | 5 | 5 |

| Groupe | Avant | Après | Fenêtres radar |
|---|---|---|---|
| O1_strict | S2C_29SPR_20260614_0_L2A | S2B_29SPR_20260629_0_L2A | GCOV_044A_F018_20260617_20260629_P05023 |
| O2_strict | S2C_29SPR_20260813_0_L2A | S2B_29SPR_20260828_0_L2A | GCOV_044A_F018_20260816_20260828_P05023 |
| O1_exploratory | S2C_29SPR_20260614_0_L2A | S2B_29SPR_20260629_0_L2A | GCOV_044A_F018_20260617_20260629_P05023 |
| O2_exploratory | S2A_29SPR_20260626_1_L2A | S2C_29SPR_20260714_0_L2A | GCOV_044A_F018_20260629_20260711_P05023 |
| O3_exploratory | S2C_29SPR_20260704_0_L2A | S2B_29SPR_20260729_0_L2A | GCOV_044A_F018_20260711_20260723_P05023 |
| O4_exploratory | S2C_29SPR_20260813_0_L2A | S2B_29SPR_20260828_0_L2A | GCOV_044A_F018_20260816_20260828_P05023 |
| O5_exploratory | S2A_29SPR_20260825_1_L2A | S2C_29SPR_20260912_0_L2A | GCOV_044A_F018_20260828_20260909_P05023 |

## Conclusion par zone

| Zone | Surface (km²) | Radar | Fenêtres au-dessus du témoin | Fraction signalée médiane | Δ médian vs témoin (dB) | Optique | Couples optiques jugés / élevés | Sélection |
|---|---:|---|---:|---:|---:|---|---:|---|
| study | 39.544 | measured | 1/8 | 0.0147 | -0.02 | one_optical_pair | 1/2 | perimeter_definition |
| control_1_2km | 41.303 | measured | 0/8 | 0.0083 | -0.00 | not_elevated | 0/2 | perimeter_definition |
| control_2_4km | 105.156 | measured | 0/8 | 0.0104 | 0.00 | not_elevated | 0/2 | perimeter_definition |
| panels_outside | 2.389 | measured | 1/8 | 0.0137 | -0.03 | one_optical_pair | 1/2 | perimeter_definition |
| Z1 | 0.306 | measured | 8/8 | 0.2084 | -0.55 | corroborated_two_or_more_optical_pairs | 2/2 | v2_coherence_recurrence |
| N1 | 0.051 | measured | 8/8 | 0.6677 | -0.69 | corroborated_two_or_more_optical_pairs | 2/2 | recurrence_of_the_same_flags |
| N2 | 0.040 | measured | 8/8 | 0.6465 | -0.41 | corroborated_two_or_more_optical_pairs | 2/2 | recurrence_of_the_same_flags |

## Références indépendantes

État : **awaiting_annotations** ; annotations comptées : 0 ; unités tirées : {'flagged_study': 82, 'unflagged_study': 82, 'flagged_control': 2, 'unflagged_control': 82, 'not_observable': 39} ; manque : no strict optical pair outside the development windows and their shared scenes, independent_groups>=3 (frame holds 0).


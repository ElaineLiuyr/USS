# RSC 2025 Data Closure

## What Was Closed

- Downloaded the official RSC ESI PDF for DOI `10.1039/D5MR00006H`.
- Extracted ESI Tables S3-S6 into a setting-level SL/SCL table.
- Kept KI/I3-, H2O2, and total ROS at the reported-correlation level because the ESI does not publish setting-level raw dosimetry values.

## Outputs

- Setting-level SL/SCL table: `data/literature/rsc_2025.csv`.
- Closure summary: `data/literature/extracted/rsc_2025_data_closure_summary.csv`.
- Reported multi-observable correlation table: `data/literature/extracted/rsc_2025_reported_correlations.csv`.

## Source Scope

- Article: https://pubs.rsc.org/en/content/articlehtml/2025/mr/d5mr00006h
- ESI: https://www.rsc.org/suppdata/d5/mr/d5mr00006h/d5mr00006h1.pdf

## Summary

| metric                        |     value | notes                                                                                                    |
|:------------------------------|----------:|:---------------------------------------------------------------------------------------------------------|
| setting_rows                  |    120    | 3 volumes x 4 powers x 10 frequencies from ESI SL/SCL tables.                                            |
| sl_scl_complete_rows          |    120    | Rows with setting-level SL and SCL ASA values.                                                           |
| dosimetry_setting_level_rows  |      0    | KI/H2O2/ROS raw setting-level data are not published in ESI; Fig.12 is graphical only.                   |
| reported_correlation_rows     |     20    | Pearson and Spearman values transcribed in data/literature/extracted/rsc_2025_reported_correlations.csv. |
| middle_frequency_peak_support |     48    | Rows in RSC middle-frequency band 200-760 kHz.                                                           |
| SL_raw_max                    | 160905    | Maximum SL_raw in extracted ESI setting-level table.                                                     |
| SCL_raw_max                   | 256041    | Maximum SCL_raw in extracted ESI setting-level table.                                                    |
| SL_Peff_pct_mean_max          |    134.21 | Maximum SL_Peff_pct_mean in extracted ESI setting-level table.                                           |
| SCL_Peff_pct_mean_max         |    198.57 | Maximum SCL_Peff_pct_mean in extracted ESI setting-level table.                                          |

## Use In This Project

Use `data/literature/rsc_2025.csv` for setting-level SL/SCL trend context only. Use `data/literature/extracted/rsc_2025_reported_correlations.csv` for the multi-observable RSC model-checking in Figure 7. Do not claim that full setting-level KI/H2O2/ROS raw data have been extracted.

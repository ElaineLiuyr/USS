# Energy Budget Diagnostic and No-Energy Ablation

The energy-budget model computes an uncapped absorbed-energy proxy from the latent bubble population and single-bubble `E_abs_proxy_J`, compares it with an available acoustic-energy proxy, and scales the local bubble number density when the budget is exceeded. The no-energy ablation uses the same sampled worlds and acoustic fields but disables this scaling.

- Figure: `figures/draft/no_energy_budget_ablation_v1.png`

## Paired Macro Metrics

|   paired_rows |   budget_active_rows |   budget_active_fraction |   median_energy_scale |   min_energy_scale |   median_uncapped_budget_ratio |   p90_uncapped_budget_ratio |   p99_uncapped_budget_ratio |   max_uncapped_budget_ratio |   Y_SL_median_log10_shift |   Y_SL_p90_log10_shift |   Y_SL_paired_log10_mae |   Y_SL_active_median_log10_shift |   Y_SL_active_p90_log10_shift |   Y_OH_median_log10_shift |   Y_OH_p90_log10_shift |   Y_OH_paired_log10_mae |   Y_OH_active_median_log10_shift |   Y_OH_active_p90_log10_shift |   Y_H2O2_median_log10_shift |   Y_H2O2_p90_log10_shift |   Y_H2O2_paired_log10_mae |   Y_H2O2_active_median_log10_shift |   Y_H2O2_active_p90_log10_shift |   Y_KI_median_log10_shift |   Y_KI_p90_log10_shift |   Y_KI_paired_log10_mae |   Y_KI_active_median_log10_shift |   Y_KI_active_p90_log10_shift |
|--------------:|---------------------:|-------------------------:|----------------------:|-------------------:|-------------------------------:|----------------------------:|----------------------------:|----------------------------:|--------------------------:|-----------------------:|------------------------:|---------------------------------:|------------------------------:|--------------------------:|-----------------------:|------------------------:|---------------------------------:|------------------------------:|----------------------------:|-------------------------:|--------------------------:|-----------------------------------:|--------------------------------:|--------------------------:|-----------------------:|------------------------:|---------------------------------:|------------------------------:|
|          2160 |                  414 |                 0.191667 |                     1 |         0.00455908 |                      0.0515799 |                     3.82722 |                     45.0456 |                     219.343 |                         0 |               0.582876 |                0.136165 |                         0.623364 |                       1.47914 |                         0 |               0.582876 |                0.136165 |                         0.623364 |                       1.47914 |                           0 |                 0.508894 |                  0.122146 |                           0.549245 |                         1.39876 |                         0 |              0.0245393 |               0.0694473 |                        0.0544221 |                        1.1609 |

## Energy-Budget Quantiles

|   rows |   budget_active_fraction |   ratio_q50 |   ratio_q75 |   ratio_q90 |   ratio_q95 |   ratio_q99 |   ratio_max |   scale_q01 |   scale_q05 |   scale_q10 |   scale_min |
|-------:|-------------------------:|------------:|------------:|------------:|------------:|------------:|------------:|------------:|------------:|------------:|------------:|
|   2160 |                 0.191667 |   0.0515799 |    0.490735 |     3.82722 |     10.3535 |     45.0456 |     219.343 |   0.0222038 |   0.0965857 |    0.261295 |  0.00455908 |

## Budget Activation by Pressure

|   pressure_Pa |   budget_active_fraction |
|--------------:|-------------------------:|
|        120000 |                 0.113889 |
|        200000 |                 0.136111 |
|        350000 |                 0.238889 |
|        500000 |                 0.236111 |
|        650000 |                 0.205556 |
|        800000 |                 0.219444 |

## Observable Shift on Budget-Active Rows

| subset        | observable   | observable_label   |   rows |   median_log10_shift |   p90_log10_shift |   mean_abs_log10_shift |
|:--------------|:-------------|:-------------------|-------:|---------------------:|------------------:|-----------------------:|
| budget_active | Y_SL         | SL                 |    414 |            0.623364  |           1.47914 |               0.710428 |
| budget_active | Y_OH         | OH                 |    414 |            0.623364  |           1.47914 |               0.710428 |
| budget_active | Y_H2O2       | H2O2               |    414 |            0.549245  |           1.39876 |               0.637282 |
| budget_active | Y_KI         | KI                 |    414 |            0.0544221 |           1.1609  |               0.362334 |

## Correlation Metrics

| model                      |   corr_frobenius_distance |   corr_mean_abs_error |
|:---------------------------|--------------------------:|----------------------:|
| no_energy_vs_energy_budget |                 0.0205745 |            0.00377003 |

## Latent Fraction Metrics

|   paired_worlds |   state_fraction_mae |   state_fraction_rmse |
|----------------:|---------------------:|----------------------:|
|            2160 |          4.93661e-18 |            2.0296e-17 |

|   paired_cells |   radius_state_fraction_mae |   radius_state_fraction_rmse |
|---------------:|----------------------------:|-----------------------------:|
|         129600 |                 4.23336e-19 |                  6.60107e-18 |

## Pressure Trend Summary

| model         | observable   |   median_increment_650_to_800kPa |   median_increment_120_to_800kPa |
|:--------------|:-------------|---------------------------------:|---------------------------------:|
| energy_budget | Y_H2O2       |                       -0.102812  |                          4.06987 |
| energy_budget | Y_KI         |                        0         |                          7.85039 |
| energy_budget | Y_OH         |                       -0.0865322 |                          4.81916 |
| energy_budget | Y_SL         |                        0.223726  |                          9.21877 |
| no_energy     | Y_H2O2       |                       -0.0919132 |                          4.06987 |
| no_energy     | Y_KI         |                        0         |                          7.85039 |
| no_energy     | Y_OH         |                       -0.098966  |                          4.81916 |
| no_energy     | Y_SL         |                        0.269697  |                          9.21958 |

## Interpretation

- The energy cap is active only for worlds whose uncapped absorbed-energy proxy exceeds available acoustic energy.
- Removing the cap inflates absolute observables on budget-active worlds, especially high-ratio cases.
- State and radius-state fractions remain nearly unchanged because this v1 energy budget scales the whole population in a world uniformly; it constrains magnitude rather than state composition.
- This is an energy-budget diagnostic for virtual prior worlds, not a calibrated acoustic power balance for a specific reactor.

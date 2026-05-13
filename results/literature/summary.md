# Literature Model-Checking v1

## Outputs

- `kanthale/kanthale_model_check_points.csv` and `kanthale/kanthale_model_check_metrics.csv`
- `rsc_2025/correlation_pair_comparison.csv` and `rsc_2025/correlation_metrics.csv`
- `juretic/juretic_model_check_points.csv` and `juretic/juretic_model_check_metrics.csv`
- `juretic/juretic_flow_rate_metrics.csv` and `juretic/juretic_flow_rate_pivot.csv`
- `figures/draft/Fig7_external_literature_checks_v1.png`
- `figures/draft/juretic_fig6_flow_rate_rtd_proxy_v1.png`

## Kanthale 2008

Mapping audit: reported power is linearly mapped to the virtual pressure grid before nearest-neighbor pressure selection; one-point calibration is reported only as a raw-scale diagnostic.

| observable   | scope             | series_id   |   rows |   spearman |   normalized_rmse |   trend_sign_accuracy |   peak_power_exp_W |   peak_power_model_W |
|:-------------|:------------------|:------------|-------:|-----------:|------------------:|----------------------:|-------------------:|---------------------:|
| H2O2         | global_observable | all         |     22 |   0.897618 |          0.189133 |                   nan |               29   |                 15   |
| SL           | global_observable | all         |     22 |   0.962575 |          0.351466 |                   nan |               19.5 |                 19.5 |

## RSC 2025

This is a summary-statistic correlation check against reported Fig. 15 correlations, not a setting-level validation of the 114 settings.

Selected SCL proxy variant: `population_fraction_v2`.

| correlation_type   |   pair_count |   pair_mae |   pair_rmse |   matrix_frobenius_distance |   matrix_mean_abs_error |   matrix_pairs |
|:-------------------|-------------:|-----------:|------------:|----------------------------:|------------------------:|---------------:|
| Pearson_r          |           10 |   0.239574 |    0.276718 |                    1.23752  |                0.191659 |             25 |
| Spearman_rho       |           10 |   0.183404 |    0.215185 |                    0.962336 |                0.146723 |             25 |

SCL proxy sensitivity, Spearman rows:

| scl_variant            | correlation_type   |   pair_mae |   pair_rmse |    SCL_SL |     SCL_I3 |   SCL_H2O2 |   SCL_total_ROS |   matrix_frobenius_distance |   matrix_mean_abs_error |   matrix_pairs |
|:-----------------------|:-------------------|-----------:|------------:|----------:|-----------:|-----------:|----------------:|----------------------------:|------------------------:|---------------:|
| population_fraction_v2 | Spearman_rho       |   0.183404 |    0.215185 |  0.681584 |  0.408822  |   0.678905 |        0.681787 |                    0.962336 |                0.146723 |             25 |
| inverse_radius_v2      | Spearman_rho       |   0.187868 |    0.241129 |  0.296401 |  0.3418    |   0.40665  |        0.420222 |                    1.07836  |                0.150295 |             25 |
| surface_window_v2      | Spearman_rho       |   0.189865 |    0.219846 |  0.601789 |  0.42742   |   0.678658 |        0.68544  |                    0.983179 |                0.151892 |             25 |
| surface_saturating_v2  | Spearman_rho       |   0.199429 |    0.22624  |  0.602782 |  0.376842  |   0.702517 |        0.707643 |                    1.01178  |                0.159543 |             25 |
| surface_fraction_v2    | Spearman_rho       |   0.199681 |    0.227119 |  0.565152 |  0.145462  |   0.576712 |        0.566957 |                    1.01571  |                0.159745 |             25 |
| flux_v1                | Spearman_rho       |   0.275665 |    0.323462 |  0.967552 |  0.687726  |   0.998471 |        0.999145 |                    1.44657  |                0.220532 |             25 |
| interface_contrast_v2  | Spearman_rho       |   0.399921 |    0.491049 | -0.24169  | -0.0516275 |  -0.180622 |       -0.181511 |                    2.19604  |                0.319937 |             25 |

## Juretic 2015

| metric                                      | reactor_mode     |       value | scope          |   amplitude_um |   flow_rate_L_min |
|:--------------------------------------------|:-----------------|------------:|:---------------|---------------:|------------------:|
| rows                                        | batch_small_35mL |   17        | nan            |            nan |             nan   |
| median_OH_TA_nmol_L                         | batch_small_35mL |  720        | nan            |            nan |             nan   |
| max_OH_TA_nmol_L                            | batch_small_35mL | 1460        | nan            |            nan |             nan   |
| spearman_energy_vs_OH                       | batch_small_35mL |    0.958333 | nan            |            nan |             nan   |
| rows                                        | continuous_flow  |   12        | nan            |            nan |             nan   |
| median_OH_TA_nmol_L                         | continuous_flow  |  117.5      | nan            |            nan |             nan   |
| max_OH_TA_nmol_L                            | continuous_flow  |  370        | nan            |            nan |             nan   |
| spearman_energy_vs_OH                       | continuous_flow  |    0.875658 | nan            |            nan |             nan   |
| batch_to_flow_median_OH_ratio               | batch_vs_flow    |    6.12766  | nan            |            nan |             nan   |
| batch_to_flow_max_OH_ratio                  | batch_vs_flow    |    3.94595  | nan            |            nan |             nan   |
| same_energy_bin_batch_gt_flow_fraction      | batch_vs_flow    |    1        | nan            |            nan |             nan   |
| rows                                        | continuous_flow  |   16        | fig6_flow_rate |            nan |             nan   |
| spearman_flow_rate_vs_OH_global             | continuous_flow  |   -0.916246 | fig6_flow_rate |            nan |             nan   |
| spearman_residence_proxy_vs_OH_global       | continuous_flow  |    0.916246 | fig6_flow_rate |            nan |             nan   |
| spearman_flow_rate_vs_OH_by_amplitude       | continuous_flow  |   -1        | fig6_flow_rate |              3 |             nan   |
| spearman_residence_proxy_vs_OH_by_amplitude | continuous_flow  |    1        | fig6_flow_rate |              3 |             nan   |
| spearman_flow_rate_vs_OH_by_amplitude       | continuous_flow  |   -1        | fig6_flow_rate |              6 |             nan   |
| spearman_residence_proxy_vs_OH_by_amplitude | continuous_flow  |    1        | fig6_flow_rate |              6 |             nan   |
| spearman_flow_rate_vs_OH_by_amplitude       | continuous_flow  |   -1        | fig6_flow_rate |              9 |             nan   |
| spearman_residence_proxy_vs_OH_by_amplitude | continuous_flow  |    1        | fig6_flow_rate |              9 |             nan   |
| spearman_flow_rate_vs_OH_by_amplitude       | continuous_flow  |   -1        | fig6_flow_rate |             12 |             nan   |
| spearman_residence_proxy_vs_OH_by_amplitude | continuous_flow  |    1        | fig6_flow_rate |             12 |             nan   |
| low_flow_gt_high_flow_pair_fraction         | continuous_flow  |    1        | fig6_flow_rate |            nan |             nan   |
| low_flow_pair_count                         | continuous_flow  |   24        | fig6_flow_rate |            nan |             nan   |
| peak_amplitude_um_by_flow_rate              | continuous_flow  |    6        | fig6_flow_rate |            nan |               0.3 |
| max_OH_TA_nmol_L_by_flow_rate               | continuous_flow  |  372        | fig6_flow_rate |            nan |               0.3 |
| peak_amplitude_um_by_flow_rate              | continuous_flow  |    9        | fig6_flow_rate |            nan |               1   |
| max_OH_TA_nmol_L_by_flow_rate               | continuous_flow  |  166        | fig6_flow_rate |            nan |               1   |
| peak_amplitude_um_by_flow_rate              | continuous_flow  |    9        | fig6_flow_rate |            nan |               2.1 |
| max_OH_TA_nmol_L_by_flow_rate               | continuous_flow  |   98        | fig6_flow_rate |            nan |               2.1 |
| peak_amplitude_um_by_flow_rate              | continuous_flow  |   12        | fig6_flow_rate |            nan |               3.3 |
| max_OH_TA_nmol_L_by_flow_rate               | continuous_flow  |   68        | fig6_flow_rate |            nan |               3.3 |

Fig. 6 flow-rate/residence proxy metrics:

| metric                                      | scope          | reactor_mode    |   amplitude_um |   flow_rate_L_min |      value |
|:--------------------------------------------|:---------------|:----------------|---------------:|------------------:|-----------:|
| rows                                        | fig6_flow_rate | continuous_flow |            nan |             nan   |  16        |
| spearman_flow_rate_vs_OH_global             | fig6_flow_rate | continuous_flow |            nan |             nan   |  -0.916246 |
| spearman_residence_proxy_vs_OH_global       | fig6_flow_rate | continuous_flow |            nan |             nan   |   0.916246 |
| spearman_flow_rate_vs_OH_by_amplitude       | fig6_flow_rate | continuous_flow |              3 |             nan   |  -1        |
| spearman_residence_proxy_vs_OH_by_amplitude | fig6_flow_rate | continuous_flow |              3 |             nan   |   1        |
| spearman_flow_rate_vs_OH_by_amplitude       | fig6_flow_rate | continuous_flow |              6 |             nan   |  -1        |
| spearman_residence_proxy_vs_OH_by_amplitude | fig6_flow_rate | continuous_flow |              6 |             nan   |   1        |
| spearman_flow_rate_vs_OH_by_amplitude       | fig6_flow_rate | continuous_flow |              9 |             nan   |  -1        |
| spearman_residence_proxy_vs_OH_by_amplitude | fig6_flow_rate | continuous_flow |              9 |             nan   |   1        |
| spearman_flow_rate_vs_OH_by_amplitude       | fig6_flow_rate | continuous_flow |             12 |             nan   |  -1        |
| spearman_residence_proxy_vs_OH_by_amplitude | fig6_flow_rate | continuous_flow |             12 |             nan   |   1        |
| low_flow_gt_high_flow_pair_fraction         | fig6_flow_rate | continuous_flow |            nan |             nan   |   1        |
| low_flow_pair_count                         | fig6_flow_rate | continuous_flow |            nan |             nan   |  24        |
| peak_amplitude_um_by_flow_rate              | fig6_flow_rate | continuous_flow |            nan |               0.3 |   6        |
| max_OH_TA_nmol_L_by_flow_rate               | fig6_flow_rate | continuous_flow |            nan |               0.3 | 372        |
| peak_amplitude_um_by_flow_rate              | fig6_flow_rate | continuous_flow |            nan |               1   |   9        |
| max_OH_TA_nmol_L_by_flow_rate               | fig6_flow_rate | continuous_flow |            nan |               1   | 166        |
| peak_amplitude_um_by_flow_rate              | fig6_flow_rate | continuous_flow |            nan |               2.1 |   9        |
| max_OH_TA_nmol_L_by_flow_rate               | fig6_flow_rate | continuous_flow |            nan |               2.1 |  98        |
| peak_amplitude_um_by_flow_rate              | fig6_flow_rate | continuous_flow |            nan |               3.3 |  12        |
| max_OH_TA_nmol_L_by_flow_rate               | fig6_flow_rate | continuous_flow |            nan |               3.3 |  68        |

## Interpretation

- These checks use approximate literature extraction and idealized mapping from reported power to pressure.
- SCL is checked only through predefined state-derived correlation proxies, consistent with the manuscript plan.
- Full Kanthale mapping/calibration and RSC SCL proxy-sensitivity audits are stored in `results/literature/external_mapping_audit/`.
- Juretic Fig. 6 now supports a residence-time proxy check through flow-rate ordering; a calibrated RTD head still needs chamber-volume/RTD details.

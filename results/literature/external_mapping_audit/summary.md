# External Check Mapping Audit v1

This audit documents how external literature checks are mapped to the simulated prior-world outputs. Literature values are not used for training.

## Kanthale 2008 Mapping Rule

| check         | reactor_proxy   |   power_min_W |   power_max_W |   pressure_min_MPa |   pressure_max_MPa | pressure_grid_MPa                  | mapping_formula                                                                                           | primary_metrics                                                                      | one_point_rule                                                                                                                                                   |
|:--------------|:----------------|--------------:|--------------:|-------------------:|-------------------:|:-----------------------------------|:----------------------------------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Kanthale 2008 | standing_wave   |           2.4 |            29 |               0.12 |                0.8 | 0.12, 0.20, 0.35, 0.50, 0.65, 0.80 | P_map = P_min + clip((W-W_min)/(W_max-W_min),0,1)*(P_max-P_min); nearest pressure grid point is then used | global min-max normalized Spearman/RMSE; within-frequency trends reported separately | one scale per observable-frequency series, using the first finite positive experimental/model pair in ascending digitized power order; raw-scale diagnostic only |

## Kanthale Frequency Mapping

| observable   | series_id   |   frequency_kHz |   model_frequency_kHz |   frequency_error_kHz |
|:-------------|:------------|----------------:|----------------------:|----------------------:|
| H2O2         | 213_kHz     |             213 |                   150 |                   -63 |
| H2O2         | 355_kHz     |             355 |                   300 |                   -55 |
| H2O2         | 647_kHz     |             647 |                   500 |                  -147 |
| H2O2         | 1056_kHz    |            1056 |                  1000 |                   -56 |
| SL           | 213_kHz     |             213 |                   150 |                   -63 |
| SL           | 355_kHz     |             355 |                   300 |                   -55 |
| SL           | 647_kHz     |             647 |                   500 |                  -147 |
| SL           | 1056_kHz    |            1056 |                  1000 |                   -56 |

## Kanthale Power-to-Pressure Mapping

The full machine-readable table is stored in `results/literature/external_mapping_audit/kanthale_power_pressure_mapping.csv`. A compact preview is shown below.

|   acoustic_power_raw |   mapped_pressure_MPa |   model_pressure_MPa |   pressure_rounding_error_MPa |
|---------------------:|----------------------:|---------------------:|------------------------------:|
|                  2.4 |              0.12     |                 0.12 |                    0          |
|                  2.6 |              0.125113 |                 0.12 |                   -0.00511278 |
|                  2.9 |              0.132782 |                 0.12 |                   -0.012782   |
|                  3   |              0.135338 |                 0.12 |                   -0.0153383  |
|                  3.8 |              0.155789 |                 0.12 |                   -0.0357895  |
|                  3.9 |              0.158346 |                 0.12 |                   -0.0383459  |
|                  4.3 |              0.168571 |                 0.2  |                    0.0314286  |
|                  4.5 |              0.173684 |                 0.2  |                    0.0263158  |
|                 11.5 |              0.352632 |                 0.35 |                   -0.00263158 |
|                 12   |              0.365414 |                 0.35 |                   -0.0154135  |
|                 13.5 |              0.403759 |                 0.35 |                   -0.0537594  |
|                 15   |              0.442105 |                 0.5  |                    0.0578947  |
|                 19.5 |              0.557143 |                 0.5  |                   -0.0571429  |
|                 20.5 |              0.582707 |                 0.65 |                    0.0672932  |
|                 21   |              0.595489 |                 0.65 |                    0.0545113  |
|                 29   |              0.8      |                 0.8  |                    0          |

## Kanthale One-Point Calibration Diagnostics

One-point scales are diagnostics only; the primary reported trend metrics use normalized curves.

| observable   | series_id   |   rows |   calibration_power_W |   calibration_exp_raw |   calibration_model_median |   one_point_scale |   within_series_spearman |   within_series_norm_rmse |   within_series_trend_sign_accuracy |   exp_peak_power_W |   model_peak_power_W |
|:-------------|:------------|-------:|----------------------:|----------------------:|---------------------------:|------------------:|-------------------------:|--------------------------:|------------------------------------:|-------------------:|---------------------:|
| H2O2         | 1056_kHz    |      6 |                   8.5 |                     3 |                1.21648e-17 |       2.46613e+17 |                 0.927634 |                  0.374538 |                                 0.6 |               29   |                 21   |
| H2O2         | 213_kHz     |      5 |                   3.8 |                     7 |                6.63472e-19 |       1.05506e+19 |                 0.948683 |                  0.184871 |                                 0.5 |               19.5 |                 15   |
| H2O2         | 355_kHz     |      5 |                   2.6 |                     6 |                1.11195e-18 |       5.39591e+18 |                 0.948683 |                  0.267847 |                                 0.5 |               10.7 |                  9   |
| H2O2         | 647_kHz     |      6 |                   4.5 |                     7 |                1.66093e-17 |       4.21451e+17 |                 0.92582  |                  0.185806 |                                 0.4 |                9.5 |                  8.8 |
| SL           | 1056_kHz    |      6 |                   8.5 |                     2 |                1.33233e-31 |       1.50113e+31 |                 0.941124 |                  0.144281 |                                 0.6 |               29   |                 29   |
| SL           | 213_kHz     |      6 |                   4.5 |                    55 |                7.18451e-29 |       7.65536e+29 |                 0.971008 |                  0.247436 |                                 0.6 |               19.5 |                 19.5 |
| SL           | 355_kHz     |      5 |                   4.3 |                    10 |                1.52553e-30 |       6.55509e+30 |                 0.948683 |                  0.404453 |                                 0.5 |               10.7 |                  9.5 |
| SL           | 647_kHz     |      5 |                   5.4 |                     5 |                1.85953e-31 |       2.68885e+31 |                 0.948683 |                  0.283603 |                                 0.5 |               10   |                  9   |

## RSC 2025 Summary-Statistic Correlation Check

| check    | data_level                                 | variables                    | selected_display_proxy   | selection_reason                                                                              |   spearman_pair_mae |   spearman_frobenius |   pearson_pair_mae |   pearson_frobenius |   spearman_proxy_variants | spearman_pair_mae_range   | spearman_scl_envelope_inclusion   |   pearson_proxy_variants | pearson_pair_mae_range   | pearson_scl_envelope_inclusion   | interpretation                                                                           |
|:---------|:-------------------------------------------|:-----------------------------|:-------------------------|:----------------------------------------------------------------------------------------------|--------------------:|---------------------:|-------------------:|--------------------:|--------------------------:|:--------------------------|:----------------------------------|-------------------------:|:-------------------------|:---------------------------------|:-----------------------------------------------------------------------------------------|
| RSC 2025 | reported Fig. 15 summary correlations only | SL, SCL, I3, H2O2, total ROS | population_fraction_v2   | predefined default relative s1 interfacial-ROS population fraction; all variants are reported |            0.183404 |             0.962336 |           0.239574 |             1.23752 |                         7 | 0.183-0.400               | 4/4                               |                        7 | 0.215-0.353              | 3/4                              | summary-statistic correlation check, not setting-level validation of the 114 experiments |

## RSC SCL Proxy Sensitivity

All SCL proxies are predefined correlation-only diagnostics. They are not fitted SCL intensity heads.

| scl_variant            | correlation_type   |   pair_mae |   matrix_frobenius_distance |     SCL_SL |     SCL_I3 |   SCL_H2O2 |   SCL_total_ROS |
|:-----------------------|:-------------------|-----------:|----------------------------:|-----------:|-----------:|-----------:|----------------:|
| surface_window_v2      | Pearson_r          |   0.21542  |                    1.11338  |  0.383528  |  0.361621  |   0.524432 |        0.574317 |
| surface_saturating_v2  | Pearson_r          |   0.227386 |                    1.19219  |  0.355244  |  0.283019  |   0.497202 |        0.559918 |
| flux_v1                | Pearson_r          |   0.237647 |                    1.18309  |  0.934339  |  0.618163  |   0.971649 |        0.999409 |
| population_fraction_v2 | Pearson_r          |   0.239574 |                    1.23752  |  0.339083  |  0.262255  |   0.470702 |        0.501456 |
| inverse_radius_v2      | Pearson_r          |   0.275957 |                    1.37906  |  0.196168  |  0.319563  |   0.334107 |        0.359834 |
| surface_fraction_v2    | Pearson_r          |   0.281385 |                    1.47036  |  0.299563  |  0.0713385 |   0.363887 |        0.420605 |
| interface_contrast_v2  | Pearson_r          |   0.353113 |                    1.86158  | -0.0560911 |  0.121991  |   0.227051 |        0.145162 |
| population_fraction_v2 | Spearman_rho       |   0.183404 |                    0.962336 |  0.681584  |  0.408822  |   0.678905 |        0.681787 |
| inverse_radius_v2      | Spearman_rho       |   0.187868 |                    1.07836  |  0.296401  |  0.3418    |   0.40665  |        0.420222 |
| surface_window_v2      | Spearman_rho       |   0.189865 |                    0.983179 |  0.601789  |  0.42742   |   0.678658 |        0.68544  |
| surface_saturating_v2  | Spearman_rho       |   0.199429 |                    1.01178  |  0.602782  |  0.376842  |   0.702517 |        0.707643 |
| surface_fraction_v2    | Spearman_rho       |   0.199681 |                    1.01571  |  0.565152  |  0.145462  |   0.576712 |        0.566957 |
| flux_v1                | Spearman_rho       |   0.275665 |                    1.44657  |  0.967552  |  0.687726  |   0.998471 |        0.999145 |
| interface_contrast_v2  | Spearman_rho       |   0.399921 |                    2.19604  | -0.24169   | -0.0516275 |  -0.180622 |       -0.181511 |

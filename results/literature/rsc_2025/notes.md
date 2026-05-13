# RSC 2025 Correlation Model Check

- Reported correlations are manually transcribed from Fig. 15.
- This is a summary-statistic correlation check, not a setting-level validation of the 114 experimental settings.
- Model variables use log10 virtual-world observables; selected SCL proxy variant: `population_fraction_v2`.
- The selected display proxy is the predefined default relative s1 interfacial-ROS population fraction; all predefined SCL variants are reported below.
- SCL variants are diagnostic proxies derived from interfacial state/radius information and are not trained quantitative heads.
- This check targets correlation structure, not absolute SCL intensity.
- Full proxy sensitivity and proxy-envelope tables are stored in `results/literature/rsc_2025/` and `manuscript/supplementary_tables/external_check_mapping_audit_v1.*`.

## Metrics

| correlation_type   |   pair_count |   pair_mae |   pair_rmse |   matrix_frobenius_distance |   matrix_mean_abs_error |   matrix_pairs |
|:-------------------|-------------:|-----------:|------------:|----------------------------:|------------------------:|---------------:|
| Pearson_r          |           10 |   0.239574 |    0.276718 |                    1.23752  |                0.191659 |             25 |
| Spearman_rho       |           10 |   0.183404 |    0.215185 |                    0.962336 |                0.146723 |             25 |

## SCL Spearman comparison

| correlation_type   | variable_x    | variable_y      |   reported_value |   model_value |   abs_error |
|:-------------------|:--------------|:----------------|-----------------:|--------------:|------------:|
| Spearman_rho       | SL_intensity  | SCL_intensity   |             0.77 |      0.681584 |   0.0884163 |
| Spearman_rho       | SCL_intensity | I3_yield        |             0.46 |      0.408822 |   0.0511777 |
| Spearman_rho       | SCL_intensity | H2O2_yield      |             0.41 |      0.678905 |   0.268905  |
| Spearman_rho       | SCL_intensity | total_ROS_yield |             0.48 |      0.681787 |   0.201787  |

## SCL proxy sensitivity

| scl_variant            | correlation_type   |   pair_mae |   pair_rmse |     SCL_SL |     SCL_I3 |   SCL_H2O2 |   SCL_total_ROS |   matrix_frobenius_distance |   matrix_mean_abs_error |   matrix_pairs |
|:-----------------------|:-------------------|-----------:|------------:|-----------:|-----------:|-----------:|----------------:|----------------------------:|------------------------:|---------------:|
| surface_window_v2      | Pearson_r          |   0.21542  |    0.248959 |  0.383528  |  0.361621  |   0.524432 |        0.574317 |                    1.11338  |                0.172336 |             25 |
| surface_saturating_v2  | Pearson_r          |   0.227386 |    0.266583 |  0.355244  |  0.283019  |   0.497202 |        0.559918 |                    1.19219  |                0.181908 |             25 |
| flux_v1                | Pearson_r          |   0.237647 |    0.264546 |  0.934339  |  0.618163  |   0.971649 |        0.999409 |                    1.18309  |                0.190118 |             25 |
| population_fraction_v2 | Pearson_r          |   0.239574 |    0.276718 |  0.339083  |  0.262255  |   0.470702 |        0.501456 |                    1.23752  |                0.191659 |             25 |
| inverse_radius_v2      | Pearson_r          |   0.275957 |    0.308368 |  0.196168  |  0.319563  |   0.334107 |        0.359834 |                    1.37906  |                0.220765 |             25 |
| surface_fraction_v2    | Pearson_r          |   0.281385 |    0.328782 |  0.299563  |  0.0713385 |   0.363887 |        0.420605 |                    1.47036  |                0.225108 |             25 |
| interface_contrast_v2  | Pearson_r          |   0.353113 |    0.416262 | -0.0560911 |  0.121991  |   0.227051 |        0.145162 |                    1.86158  |                0.28249  |             25 |
| population_fraction_v2 | Spearman_rho       |   0.183404 |    0.215185 |  0.681584  |  0.408822  |   0.678905 |        0.681787 |                    0.962336 |                0.146723 |             25 |
| inverse_radius_v2      | Spearman_rho       |   0.187868 |    0.241129 |  0.296401  |  0.3418    |   0.40665  |        0.420222 |                    1.07836  |                0.150295 |             25 |
| surface_window_v2      | Spearman_rho       |   0.189865 |    0.219846 |  0.601789  |  0.42742   |   0.678658 |        0.68544  |                    0.983179 |                0.151892 |             25 |
| surface_saturating_v2  | Spearman_rho       |   0.199429 |    0.22624  |  0.602782  |  0.376842  |   0.702517 |        0.707643 |                    1.01178  |                0.159543 |             25 |
| surface_fraction_v2    | Spearman_rho       |   0.199681 |    0.227119 |  0.565152  |  0.145462  |   0.576712 |        0.566957 |                    1.01571  |                0.159745 |             25 |
| flux_v1                | Spearman_rho       |   0.275665 |    0.323462 |  0.967552  |  0.687726  |   0.998471 |        0.999145 |                    1.44657  |                0.220532 |             25 |
| interface_contrast_v2  | Spearman_rho       |   0.399921 |    0.491049 | -0.24169   | -0.0516275 |  -0.180622 |       -0.181511 |                    2.19604  |                0.319937 |             25 |

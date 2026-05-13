# Literature Uncertainty and Ordering Coverage

This file summarizes the uncertainty-band and ordering diagnostics used for external model checking. The bands are not calibrated experimental confidence intervals. They are induced by virtual-world nuisance variation, predefined SCL proxy choices, or monotonic ordering rules. Therefore the numbers should be reported as model-check inclusion diagnostics rather than as statistical coverage probabilities.

## Summary

| diagnostic                                       | scope                            |   items |   included |   fraction | median_band_width   | notes                                                                                                                    |
|:-------------------------------------------------|:---------------------------------|--------:|-----------:|-----------:|:--------------------|:-------------------------------------------------------------------------------------------------------------------------|
| Kanthale nuisance-prior band inclusion           | global_normalized:H2O2           |      22 |          8 |     0.3636 | 0.01508             | q10-q90 model band after the same normalization used in the trend check.                                                 |
| Kanthale nuisance-prior band inclusion           | global_normalized:SL             |      22 |          7 |     0.3182 | 0.0002697           | q10-q90 model band after the same normalization used in the trend check.                                                 |
| Kanthale nuisance-prior band inclusion           | within_frequency_normalized:H2O2 |      22 |         22 |     1      | 5.853               | q10-q90 model band after the same normalization used in the trend check.                                                 |
| Kanthale nuisance-prior band inclusion           | within_frequency_normalized:SL   |      22 |         20 |     0.9091 | 7.258               | q10-q90 model band after the same normalization used in the trend check.                                                 |
| Kanthale one-point calibrated raw-band inclusion | H2O2                             |      22 |         15 |     0.6818 | 832.5               | Raw q10-q90 model band after the one-point scale diagnostic; not an absolute-yield fit.                                  |
| Kanthale one-point calibrated raw-band inclusion | SL                               |      22 |         15 |     0.6818 | 8276                | Raw q10-q90 model band after the one-point scale diagnostic; not an absolute-yield fit.                                  |
| RSC 2025 SCL proxy-envelope inclusion            | Pearson_r                        |       4 |          3 |     0.75   | 0.7994              | Only SCL-involving reported correlations have a proxy envelope; selected-proxy pair MAE=0.240, Frobenius distance=1.238. |
| RSC 2025 SCL proxy-envelope inclusion            | Spearman_rho                     |       4 |          4 |     1      | 1.18                | Only SCL-involving reported correlations have a proxy envelope; selected-proxy pair MAE=0.183, Frobenius distance=0.962. |
| Juretic batch-flow ordering                      | same_energy_bins                 |       4 |          4 |     1      | not applicable      | Ordering check: batch OH/TA exceeds continuous-flow OH/TA in matched energy-density bins.                                |
| Juretic residence-time ordering                  | same_amplitude_flow_pairs        |      24 |         24 |     1      | not applicable      | Ordering check: lower flow rate / longer residence proxy gives higher OH/TA within same-amplitude pairs.                 |

## Kanthale 2008: nuisance-prior bands

For normalized SL and H2O2 trends, each literature point was mapped to the nearest simulated frequency-pressure condition. The model band is the 10th-90th percentile over nuisance worlds. Band inclusion was evaluated after applying the same normalization or one-point calibration used for the trend checks.

| diagnostic                                       | scope                            |   items |   included |   fraction |   median_band_width | notes                                                                                   |
|:-------------------------------------------------|:---------------------------------|--------:|-----------:|-----------:|--------------------:|:----------------------------------------------------------------------------------------|
| Kanthale nuisance-prior band inclusion           | global_normalized:H2O2           |      22 |          8 |     0.3636 |           0.01508   | q10-q90 model band after the same normalization used in the trend check.                |
| Kanthale nuisance-prior band inclusion           | global_normalized:SL             |      22 |          7 |     0.3182 |           0.0002697 | q10-q90 model band after the same normalization used in the trend check.                |
| Kanthale nuisance-prior band inclusion           | within_frequency_normalized:H2O2 |      22 |         22 |     1      |           5.853     | q10-q90 model band after the same normalization used in the trend check.                |
| Kanthale nuisance-prior band inclusion           | within_frequency_normalized:SL   |      22 |         20 |     0.9091 |           7.258     | q10-q90 model band after the same normalization used in the trend check.                |
| Kanthale one-point calibrated raw-band inclusion | H2O2                             |      22 |         15 |     0.6818 |         832.5       | Raw q10-q90 model band after the one-point scale diagnostic; not an absolute-yield fit. |
| Kanthale one-point calibrated raw-band inclusion | SL                               |      22 |         15 |     0.6818 |        8276         | Raw q10-q90 model band after the one-point scale diagnostic; not an absolute-yield fit. |

## RSC 2025: SCL proxy-envelope diagnostic

The RSC setting-level ESI does not provide raw KI, H2O2 and ROS values for every setting. The check therefore uses reported correlation coefficients. Only SCL-involving pairs receive a proxy-envelope diagnostic, because SCL is represented through predefined correlation-only proxies rather than a fitted quantitative head.

| diagnostic                            | scope        |   items |   included |   fraction |   median_band_width | notes                                                                                                                    |
|:--------------------------------------|:-------------|--------:|-----------:|-----------:|--------------------:|:-------------------------------------------------------------------------------------------------------------------------|
| RSC 2025 SCL proxy-envelope inclusion | Pearson_r    |       4 |          3 |       0.75 |              0.7994 | Only SCL-involving reported correlations have a proxy envelope; selected-proxy pair MAE=0.240, Frobenius distance=1.238. |
| RSC 2025 SCL proxy-envelope inclusion | Spearman_rho |       4 |          4 |       1    |              1.18   | Only SCL-involving reported correlations have a proxy envelope; selected-proxy pair MAE=0.183, Frobenius distance=0.962. |

## Juretic 2015: ordering checks

Juretic OH/TA checks are treated as ordering diagnostics because the digitized literature values and the reduced-order RTD head do not provide calibrated uncertainty bands.

| diagnostic                      | scope                     |   items |   included |   fraction | median_band_width   | notes                                                                                                    |
|:--------------------------------|:--------------------------|--------:|-----------:|-----------:|:--------------------|:---------------------------------------------------------------------------------------------------------|
| Juretic batch-flow ordering     | same_energy_bins          |       4 |          4 |          1 | not applicable      | Ordering check: batch OH/TA exceeds continuous-flow OH/TA in matched energy-density bins.                |
| Juretic residence-time ordering | same_amplitude_flow_pairs |      24 |         24 |          1 | not applicable      | Ordering check: lower flow rate / longer residence proxy gives higher OH/TA within same-amplitude pairs. |

## Virtual-world nuisance band widths

The following widths summarize the spread over 15 nuisance worlds per operating condition in the 2160-world population-prior ensemble.

| value_column                         |   conditions |   median_band_width |   p90_band_width |   median_std |
|:-------------------------------------|-------------:|--------------------:|-----------------:|-------------:|
| log10_Y_SL                           |          144 |           5.341     |         13.28    |     2.152    |
| log10_Y_OH                           |          144 |           3.418     |          7.141   |     1.38     |
| log10_Y_H2O2                         |          144 |           3.145     |         11.49    |     1.258    |
| log10_Y_KI                           |          144 |           2.889     |          9.848   |     1.268    |
| state_fraction_s0_low_activity       |          144 |           0.1794    |          0.3402  |     0.07836  |
| state_fraction_s1_interfacial_ros    |          144 |           0.05578   |          0.2376  |     0.02412  |
| state_fraction_s2_radical_producing  |          144 |           0.06711   |          0.1189  |     0.02748  |
| state_fraction_s3_sl_active          |          144 |           0.06841   |          0.1769  |     0.02989  |
| state_fraction_s4_over_hot_consuming |          144 |           0.0004415 |          0.00199 |     0.000182 |

## Reporting rule

Use these diagnostics only with the phrasing `nuisance-prior band inclusion`, `proxy-envelope inclusion` or `ordering consistency`. Do not describe them as calibrated prediction-interval coverage unless future experiments provide calibrated pressure, nuclei, optical and chemical uncertainty models.

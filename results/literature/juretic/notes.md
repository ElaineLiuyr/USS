# Juretic 2015 Batch/Flow OH Model Check

- Points are approximate visual digitizations from Fig. 9 and Fig. 6.
- This check targets the external trend that batch systems produce higher 2-HTA/OH signal than continuous-flow systems at comparable energy density.
- Fig. 6 is used as a residence-time proxy check because lower volumetric flow rate implies longer residence in the continuous chamber.
- This is still not a calibrated RTD flow-head validation because point-level residence-time distributions are not reported.
- Flow-rate/residence proxy figure: `figures/draft/juretic_fig6_flow_rate_rtd_proxy_v1.png`.

## Fig. 9 points

- Digitized rows: 29.

## Metrics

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

## Same-energy-bin comparison

| energy_bin   |   batch_median_OH_TA |   flow_median_OH_TA |   batch_to_flow_ratio | batch_gt_flow   |
|:-------------|---------------------:|--------------------:|----------------------:|:----------------|
| 0-50         |                  265 |                70   |               3.78571 | True            |
| 50-100       |                  835 |               237.5 |               3.51579 | True            |
| 100-150      |                 1010 |               232.5 |               4.34409 | True            |
| 150-250      |                 1405 |               325   |               4.32308 | True            |

## Fig. 6 flow-rate/residence proxy

- Digitized rows: 16.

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

## Fig. 6 OH by amplitude and flow rate

|   amplitude_um |   flow_0p3_L_min_OH_TA_nmol_L |   flow_1_L_min_OH_TA_nmol_L |   flow_2p1_L_min_OH_TA_nmol_L |   flow_3p3_L_min_OH_TA_nmol_L |
|---------------:|------------------------------:|----------------------------:|------------------------------:|------------------------------:|
|              3 |                           310 |                          98 |                            43 |                            37 |
|              6 |                           372 |                         150 |                            64 |                            48 |
|              9 |                           328 |                         166 |                            98 |                            58 |
|             12 |                           178 |                         106 |                            94 |                            68 |

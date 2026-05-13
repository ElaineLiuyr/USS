# LABP Grouped / Out-of-Prior Validation

These folds train the radius-binned LABP closure on all worlds outside a held-out group and evaluate on the held-out group. This is a stricter diagnostic than the random train/validation/test split because the test set contains an unseen frequency, reactor type or nuclei family.

## Fold Summary

| fold_id                       | fold_type       | holdout_column   | holdout_value   |   test_rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   radius_state_fraction_mae_mean |   observable_corr_distance |
|:------------------------------|:----------------|:-----------------|:----------------|------------:|---------------------:|----------------------:|--------------:|--------------------------:|---------------------------------:|---------------------------:|
| leave_frequency_20_kHz        | leave_frequency | frequency_Hz     | 20000.0         |         270 |               3.005  |                4.22   |    -3.599e+15 |                  0.04912  |                         0.004603 |                    0.05531 |
| leave_frequency_40_kHz        | leave_frequency | frequency_Hz     | 40000.0         |         270 |               2.202  |                2.906  |     0.651     |                  0.02102  |                         0.002977 |                    0.2506  |
| leave_frequency_80_kHz        | leave_frequency | frequency_Hz     | 80000.0         |         270 |               1.066  |                1.735  |     0.7463    |                  0.02231  |                         0.00345  |                    0.5405  |
| leave_frequency_150_kHz       | leave_frequency | frequency_Hz     | 150000.0        |         270 |               0.6202 |                1.002  |     0.8971    |                  0.014    |                         0.004178 |                    0.12    |
| leave_frequency_300_kHz       | leave_frequency | frequency_Hz     | 300000.0        |         270 |               0.403  |                0.6481 |     0.9513    |                  0.008948 |                         0.004512 |                    0.06613 |
| leave_frequency_500_kHz       | leave_frequency | frequency_Hz     | 500000.0        |         270 |               0.3129 |                0.5305 |     0.9661    |                  0.007088 |                         0.004211 |                    0.09678 |
| leave_frequency_1000_kHz      | leave_frequency | frequency_Hz     | 1000000.0       |         270 |               0.6583 |                0.9635 |     0.9187    |                  0.008653 |                         0.006001 |                    0.09876 |
| leave_frequency_2000_kHz      | leave_frequency | frequency_Hz     | 2000000.0       |         270 |               1.604  |                2.001  |     0.6688    |                  0.01462  |                         0.009367 |                    0.1449  |
| leave_reactor_horn_near_field | leave_reactor   | reactor_type     | horn_near_field |         720 |               1.924  |                3.041  |     0.4175    |                  0.04561  |                         0.005247 |                    0.3291  |
| leave_reactor_standing_wave   | leave_reactor   | reactor_type     | standing_wave   |         720 |               1.932  |                3.691  |     0.3628    |                  0.03289  |                         0.004136 |                    0.2139  |
| leave_reactor_uniform         | leave_reactor   | reactor_type     | uniform         |         720 |               2.199  |                4.676  |     0.3222    |                  0.02996  |                         0.005457 |                    0.4435  |
| leave_nuclei_broad_tail       | leave_nuclei    | nuclei_mode      | broad_tail      |         720 |               0.9384 |                1.494  |     0.8918    |                  0.02055  |                         0.007016 |                    0.1884  |
| leave_nuclei_resonant         | leave_nuclei    | nuclei_mode      | resonant        |         720 |               1.306  |                2.024  |     0.803     |                  0.03906  |                         0.009567 |                    0.1892  |
| leave_nuclei_small_nuclei     | leave_nuclei    | nuclei_mode      | small_nuclei    |         720 |               1.226  |                2.349  |     0.769     |                  0.04136  |                         0.01204  |                    0.1734  |

## Mean By Fold Type

| fold_type       |   obs_log10_mae_mean |   state_fraction_mae_mean |   radius_state_fraction_mae_mean |   observable_corr_distance |
|:----------------|---------------------:|--------------------------:|---------------------------------:|---------------------------:|
| leave_frequency |                1.234 |                   0.01822 |                         0.004912 |                     0.1716 |
| leave_nuclei    |                1.157 |                   0.03366 |                         0.009542 |                     0.1837 |
| leave_reactor   |                2.019 |                   0.03615 |                         0.004947 |                     0.3289 |

## Observable Metrics

| fold_id                       | fold_type       | holdout_value   | split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:------------------------------|:----------------|:----------------|:--------|:-------------|------------:|-------------:|-----------:|
| leave_frequency_20_kHz        | leave_frequency | 20000.0         | test    | Y_SL         |      3.284  |       5.393  |   0.775    |
| leave_frequency_20_kHz        | leave_frequency | 20000.0         | test    | Y_OH         |      1.14   |       1.683  |   0.8293   |
| leave_frequency_20_kHz        | leave_frequency | 20000.0         | test    | Y_H2O2       |      1.586  |       2.503  |   0.8006   |
| leave_frequency_20_kHz        | leave_frequency | 20000.0         | test    | Y_KI         |      6.012  |       7.302  |  -1.44e+16 |
| leave_frequency_40_kHz        | leave_frequency | 40000.0         | test    | Y_SL         |      2.284  |       2.803  |   0.9198   |
| leave_frequency_40_kHz        | leave_frequency | 40000.0         | test    | Y_OH         |      0.9836 |       1.175  |   0.9066   |
| leave_frequency_40_kHz        | leave_frequency | 40000.0         | test    | Y_H2O2       |      1.455  |       2.41   |   0.7835   |
| leave_frequency_40_kHz        | leave_frequency | 40000.0         | test    | Y_KI         |      4.088  |       5.236  |  -0.00566  |
| leave_frequency_80_kHz        | leave_frequency | 80000.0         | test    | Y_SL         |      1.194  |       1.864  |   0.7644   |
| leave_frequency_80_kHz        | leave_frequency | 80000.0         | test    | Y_OH         |      0.561  |       0.7526 |   0.8689   |
| leave_frequency_80_kHz        | leave_frequency | 80000.0         | test    | Y_H2O2       |      0.7963 |       1.353  |   0.7532   |
| leave_frequency_80_kHz        | leave_frequency | 80000.0         | test    | Y_KI         |      1.712  |       2.971  |   0.5988   |
| leave_frequency_150_kHz       | leave_frequency | 150000.0        | test    | Y_SL         |      0.5505 |       0.7092 |   0.9663   |
| leave_frequency_150_kHz       | leave_frequency | 150000.0        | test    | Y_OH         |      0.3782 |       0.4851 |   0.9547   |
| leave_frequency_150_kHz       | leave_frequency | 150000.0        | test    | Y_H2O2       |      0.4977 |       0.9832 |   0.8617   |
| leave_frequency_150_kHz       | leave_frequency | 150000.0        | test    | Y_KI         |      1.054  |       1.829  |   0.8059   |
| leave_frequency_300_kHz       | leave_frequency | 300000.0        | test    | Y_SL         |      0.4401 |       0.6014 |   0.9751   |
| leave_frequency_300_kHz       | leave_frequency | 300000.0        | test    | Y_OH         |      0.2514 |       0.3392 |   0.9773   |
| leave_frequency_300_kHz       | leave_frequency | 300000.0        | test    | Y_H2O2       |      0.2682 |       0.5845 |   0.9348   |
| leave_frequency_300_kHz       | leave_frequency | 300000.0        | test    | Y_KI         |      0.6523 |       1.067  |   0.9179   |
| leave_frequency_500_kHz       | leave_frequency | 500000.0        | test    | Y_SL         |      0.3289 |       0.4838 |   0.9853   |
| leave_frequency_500_kHz       | leave_frequency | 500000.0        | test    | Y_OH         |      0.1853 |       0.2657 |   0.9874   |
| leave_frequency_500_kHz       | leave_frequency | 500000.0        | test    | Y_H2O2       |      0.2597 |       0.5366 |   0.949    |
| leave_frequency_500_kHz       | leave_frequency | 500000.0        | test    | Y_KI         |      0.4777 |       0.8359 |   0.9429   |
| leave_frequency_1000_kHz      | leave_frequency | 1000000.0       | test    | Y_SL         |      0.8594 |       1.298  |   0.9256   |
| leave_frequency_1000_kHz      | leave_frequency | 1000000.0       | test    | Y_OH         |      0.5611 |       0.7979 |   0.9202   |
| leave_frequency_1000_kHz      | leave_frequency | 1000000.0       | test    | Y_H2O2       |      0.5872 |       0.8713 |   0.9036   |
| leave_frequency_1000_kHz      | leave_frequency | 1000000.0       | test    | Y_KI         |      0.6254 |       0.8866 |   0.9253   |
| leave_frequency_2000_kHz      | leave_frequency | 2000000.0       | test    | Y_SL         |      2.187  |       2.691  |   0.7477   |
| leave_frequency_2000_kHz      | leave_frequency | 2000000.0       | test    | Y_OH         |      1.501  |       1.812  |   0.6627   |
| leave_frequency_2000_kHz      | leave_frequency | 2000000.0       | test    | Y_H2O2       |      1.453  |       1.795  |   0.6119   |
| leave_frequency_2000_kHz      | leave_frequency | 2000000.0       | test    | Y_KI         |      1.275  |       1.705  |   0.6528   |
| leave_reactor_horn_near_field | leave_reactor   | horn_near_field | test    | Y_SL         |      2.886  |       4.466  |   0.299    |
| leave_reactor_horn_near_field | leave_reactor   | horn_near_field | test    | Y_OH         |      1.4    |       2.091  |   0.5576   |
| leave_reactor_horn_near_field | leave_reactor   | horn_near_field | test    | Y_H2O2       |      1.684  |       2.819  |   0.28     |
| leave_reactor_horn_near_field | leave_reactor   | horn_near_field | test    | Y_KI         |      1.725  |       2.786  |   0.5337   |
| leave_reactor_standing_wave   | leave_reactor   | standing_wave   | test    | Y_SL         |      3.04   |       6.829  |  -0.2443   |
| leave_reactor_standing_wave   | leave_reactor   | standing_wave   | test    | Y_OH         |      1.358  |       2.29   |   0.5572   |
| leave_reactor_standing_wave   | leave_reactor   | standing_wave   | test    | Y_H2O2       |      1.756  |       2.907  |   0.5028   |
| leave_reactor_standing_wave   | leave_reactor   | standing_wave   | test    | Y_KI         |      1.575  |       2.738  |   0.6354   |
| leave_reactor_uniform         | leave_reactor   | uniform         | test    | Y_SL         |      3.484  |       9.149  |   0.0551   |
| leave_reactor_uniform         | leave_reactor   | uniform         | test    | Y_OH         |      1.553  |       2.864  |   0.4074   |
| leave_reactor_uniform         | leave_reactor   | uniform         | test    | Y_H2O2       |      1.781  |       3.3    |   0.3886   |
| leave_reactor_uniform         | leave_reactor   | uniform         | test    | Y_KI         |      1.979  |       3.39   |   0.4378   |
| leave_nuclei_broad_tail       | leave_nuclei    | broad_tail      | test    | Y_SL         |      1.263  |       1.887  |   0.9274   |
| leave_nuclei_broad_tail       | leave_nuclei    | broad_tail      | test    | Y_OH         |      0.6089 |       0.8096 |   0.9469   |
| leave_nuclei_broad_tail       | leave_nuclei    | broad_tail      | test    | Y_H2O2       |      0.8388 |       1.534  |   0.8485   |
| leave_nuclei_broad_tail       | leave_nuclei    | broad_tail      | test    | Y_KI         |      1.043  |       1.746  |   0.8445   |
| leave_nuclei_resonant         | leave_nuclei    | resonant        | test    | Y_SL         |      1.822  |       2.674  |   0.858    |
| leave_nuclei_resonant         | leave_nuclei    | resonant        | test    | Y_OH         |      0.9544 |       1.278  |   0.8527   |
| leave_nuclei_resonant         | leave_nuclei    | resonant        | test    | Y_H2O2       |      1.121  |       1.802  |   0.7741   |
| leave_nuclei_resonant         | leave_nuclei    | resonant        | test    | Y_KI         |      1.325  |       2.341  |   0.7271   |
| leave_nuclei_small_nuclei     | leave_nuclei    | small_nuclei    | test    | Y_SL         |      1.786  |       4.107  |   0.6974   |
| leave_nuclei_small_nuclei     | leave_nuclei    | small_nuclei    | test    | Y_OH         |      0.9054 |       1.473  |   0.817    |
| leave_nuclei_small_nuclei     | leave_nuclei    | small_nuclei    | test    | Y_H2O2       |      1.091  |       1.949  |   0.7567   |
| leave_nuclei_small_nuclei     | leave_nuclei    | small_nuclei    | test    | Y_KI         |      1.12   |       1.865  |   0.805    |

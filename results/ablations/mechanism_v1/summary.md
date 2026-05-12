# Mechanism Ablations v1

## Paired Macro Metrics

| ablation           |   paired_rows |   Y_SL_paired_log10_mae |   Y_SL_median_log10_shift |   Y_SL_high_pressure_median_log10_shift |   Y_OH_paired_log10_mae |   Y_OH_median_log10_shift |   Y_OH_high_pressure_median_log10_shift |   Y_H2O2_paired_log10_mae |   Y_H2O2_median_log10_shift |   Y_H2O2_high_pressure_median_log10_shift |   Y_KI_paired_log10_mae |   Y_KI_median_log10_shift |   Y_KI_high_pressure_median_log10_shift |   Pa_eff_max_median_log10_shift |
|:-------------------|--------------:|------------------------:|--------------------------:|----------------------------------------:|------------------------:|--------------------------:|----------------------------------------:|--------------------------:|----------------------------:|------------------------------------------:|------------------------:|--------------------------:|----------------------------------------:|--------------------------------:|
| no_shielding       |          2160 |                2.07485  |                  0.350296 |                                0.122696 |                0.863468 |                  0.224514 |                                0.12817  |                  0.978336 |                    0.188454 |                                  0.117579 |                0.796655 |                0.0385996  |                               0.0857101 |                       0.0231739 |
| fixed_distribution |          2160 |                0.939417 |                 -0.445061 |                               -0.433643 |                0.795851 |                 -0.679333 |                               -0.697459 |                  0.697522 |                   -0.481993 |                                 -0.593501 |                0.412213 |               -0.00953008 |                              -0.267816  |                       0         |

## No-Shielding High-Attenuation Strata

|   attenuation_strength_min |   pressure_min_Pa |   rows |   Y_SL_median_log10_shift |   Y_SL_p90_log10_shift |   Y_SL_log10_mae |   Y_OH_median_log10_shift |   Y_OH_p90_log10_shift |   Y_OH_log10_mae |   Y_H2O2_median_log10_shift |   Y_H2O2_p90_log10_shift |   Y_H2O2_log10_mae |   Y_KI_median_log10_shift |   Y_KI_p90_log10_shift |   Y_KI_log10_mae |   Pa_eff_max_median_log10_shift |   Pa_eff_max_p90_log10_shift |
|---------------------------:|------------------:|-------:|--------------------------:|-----------------------:|-----------------:|--------------------------:|-----------------------:|-----------------:|----------------------------:|-------------------------:|-------------------:|--------------------------:|-----------------------:|-----------------:|--------------------------------:|-----------------------------:|
|                       0.5  |            650000 |    478 |                  0.205846 |                1.50172 |          2.91751 |                  0.204032 |               0.838336 |         0.979042 |                    0.203045 |                 0.722043 |            1.02399 |                  0.184576 |               0.742421 |         0.907999 |                       0.0319718 |                     0.187211 |
|                       1    |            650000 |    234 |                  0.294636 |                1.78528 |          3.95236 |                  0.2615   |               0.945187 |         1.30816  |                    0.25823  |                 0.809694 |            1.38574 |                  0.243652 |               0.8449   |         1.19694  |                       0.0396271 |                     0.204673 |
|                       1.25 |            650000 |    105 |                  0.364884 |                1.54487 |          4.38597 |                  0.306143 |               0.938679 |         1.42005  |                    0.283876 |                 0.835107 |            1.49113 |                  0.277157 |               0.848522 |         1.14303  |                       0.0402886 |                     0.223453 |

## Correlation Metrics

| model              |   corr_frobenius_distance_to_full |   corr_mean_abs_error_to_full |
|:-------------------|----------------------------------:|------------------------------:|
| full               |                         0         |                     0         |
| no_shielding       |                         0.0980457 |                     0.0171575 |
| fixed_distribution |                         0.176957  |                     0.0352741 |

## Pressure Trend Summary

| model              | observable   |   log10_increment_650_to_800kPa |   log10_increment_120_to_800kPa |
|:-------------------|:-------------|--------------------------------:|--------------------------------:|
| fixed_distribution | Y_H2O2       |                    -0.0216693   |                         4.04009 |
| fixed_distribution | Y_KI         |                     0           |                         8.28767 |
| fixed_distribution | Y_OH         |                     0.0137694   |                         4.95715 |
| fixed_distribution | Y_SL         |                     0.0753712   |                         9.21956 |
| full               | Y_H2O2       |                    -0.0919132   |                         4.06987 |
| full               | Y_KI         |                     0           |                         8.09173 |
| full               | Y_OH         |                    -0.098966    |                         4.81916 |
| full               | Y_SL         |                     0.269697    |                         9.21958 |
| no_shielding       | Y_H2O2       |                    -0.000125213 |                         3.49641 |
| no_shielding       | Y_KI         |                     0           |                         8.49437 |
| no_shielding       | Y_OH         |                    -0.0997722   |                         4.15937 |
| no_shielding       | Y_SL         |                    -0.043633    |                         7.38216 |

## State Fraction Metrics

| ablation           |   paired_worlds |   state_fraction_mae |   state_fraction_rmse |
|:-------------------|----------------:|---------------------:|----------------------:|
| no_shielding       |            2160 |            0.0248778 |             0.0541363 |
| fixed_distribution |            2160 |            0.0701465 |             0.117456  |

## Radius-State Fraction Metrics

| ablation           |   paired_cells |   radius_state_fraction_mae |   radius_state_fraction_rmse |
|:-------------------|---------------:|----------------------------:|-----------------------------:|
| no_shielding       |         129600 |                  0.00239355 |                    0.0103462 |
| fixed_distribution |         129600 |                  0.0176713  |                    0.0449361 |

## Radius Frequency Response

| model              |   median_radius_frequency_slope |   median_mean_radius_um |
|:-------------------|--------------------------------:|------------------------:|
| fixed_distribution |                       0.0102123 |                 3.86117 |
| full               |                      -0.519494  |                11.7219  |
| no_shielding       |                      -0.518334  |                11.6878  |

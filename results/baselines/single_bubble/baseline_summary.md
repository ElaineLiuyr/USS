# Representative Single-Bubble Baseline

Definition: for each virtual world, choose the Minnaert resonance radius clipped to 0.1-30 um and evaluate the nearest successful single-bubble simulation at Pa_eff_max. The resulting single-bubble proxy is calibrated with one train-split log-scale intercept per observable.

This is intentionally not a population model. It tests whether one representative bubble response can explain macro observables.

## Test Summary

| model                        | source                                              |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   corr_frobenius_distance |   corr_mean_abs_error | has_latent_decomposition   | notes                                                                                                    |
|:-----------------------------|:----------------------------------------------------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|----------------------:|:---------------------------|:---------------------------------------------------------------------------------------------------------|
| single_bubble_representative | data/single_bubble/dataset_v1_100k_low_fidelity.csv |    324 |              3.66001 |               5.29272 |     -0.326747 |                 0.0965501 |             0.0159613 | False                      | Minnaert-radius representative bubble at Pa_eff_max; one train-split log-scale intercept per observable. |

## Split Metrics

| split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |
|:--------|-------:|---------------------:|----------------------:|--------------:|
| train   |   1512 |              3.61304 |               5.31499 |     -0.239237 |
| val     |    324 |              3.38856 |               5.03389 |     -0.225012 |
| test    |    324 |              3.66001 |               5.29272 |     -0.326747 |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |     5.41873 |      8.1997  | -0.462839  |
| test    | Y_OH         |     2.91153 |      4.21557 | -0.543106  |
| test    | Y_H2O2       |     3.00687 |      4.47555 | -0.323964  |
| test    | Y_KI         |     3.30293 |      4.28008 |  0.0229225 |

## Correlation Metrics

| split   |   corr_frobenius_distance |   corr_mean_abs_error |
|:--------|--------------------------:|----------------------:|
| train   |                 0.107656  |             0.0166535 |
| val     |                 0.129535  |             0.0265871 |
| test    |                 0.0965501 |             0.0159613 |

## Nearest-Response Diagnostics

| split   |   rows |   median_abs_log10_frequency_error |   median_abs_log10_pressure_error |   median_abs_log10_radius_error |   median_representative_R0_um |   median_nearest_R0_um |
|:--------|-------:|-----------------------------------:|----------------------------------:|--------------------------------:|------------------------------:|-----------------------:|
| train   |   1512 |                         0.00351297 |                        0.00597651 |                      0.00775366 |                       10.9606 |                11.8409 |
| val     |    324 |                         0.00407635 |                        0.00569712 |                      0.00750836 |                       21.9212 |                20.0646 |
| test    |    324 |                         0.002983   |                        0.00661697 |                      0.0104707  |                       21.9212 |                20.1609 |

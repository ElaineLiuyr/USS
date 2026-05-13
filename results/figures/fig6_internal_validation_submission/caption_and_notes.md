# Figure 6 Submission Notes

Figure 6 submission version separates predictive baselines, latent errors, scalar bottlenecks, grouped holdouts and mechanism diagnostics.

## Panel A Model Families

| model_id                     | label       | family                    | family_short        |   obs_log10_mae_mean |   observable_corr_distance | has_state_decomposition   | note                                                                                                     |
|:-----------------------------|:------------|:--------------------------|:--------------------|---------------------:|---------------------------:|:--------------------------|:---------------------------------------------------------------------------------------------------------|
| direct_mlp                   | Direct      | direct predictor          | Direct              |              0.648   |                  0.1011    | False                     | Packaged from no-states direct MLP ablation; predicts observables only.                                  |
|                              | MLP         |                           |                     |                      |                            |                           |                                                                                                          |
| hgb_pi_like                  | Dim.-group  | direct predictor          | Direct              |              0.7074  |                  0.1301    | False                     | hist_gradient_boosting direct observable baseline using pi_like descriptors.                             |
|                              | tree        |                           |                     |                      |                            |                           |                                                                                                          |
| single_bubble_representative | Rep.        | single-bubble             | Single bubble       |              3.66    |                  0.09655   | False                     | Minnaert-radius representative bubble at Pa_eff_max; one train-split log-scale intercept per observable. |
|                              | bubble      |                           |                     |                      |                            |                           |                                                                                                          |
| radius_no_state              | Radius-only | population without states | Population no-state |              0.6136  |                  0.1222    | False                     | 12 radius bins but collapsed state dimension                                                             |
|                              | no-state    |                           |                     |                      |                            |                           |                                                                                                          |
| radius_binned_labp_v1        | LABP        | state-resolved LABP       | State LABP          |              0.5332  |                  0.1485    | True                      | Reference LABP model for baseline comparison.                                                            |
|                              | R-state     |                           |                     |                      |                            |                           |                                                                                                          |
| integrated_head_v1           | Integrated  | state-resolved LABP       | State LABP          |              0.01697 |                  0.0007188 | True                      | observables computed from predicted radius-state fractions                                               |
|                              | head        |                           |                     |                      |                            |                           |                                                                                                          |

## Panel D/E Grouped Validation

| fold_type       | label           |   folds |   test_rows_total |   obs_log10_mae_mean |   obs_log10_mae_median |   obs_log10_mae_min |   obs_log10_mae_max |   state_fraction_mae_mean |   radius_state_fraction_mae_mean |   observable_corr_distance_mean |
|:----------------|:----------------|--------:|------------------:|---------------------:|-----------------------:|--------------------:|--------------------:|--------------------------:|---------------------------------:|--------------------------------:|
| leave_frequency | Leave frequency |       8 |              2160 |                1.234 |                 0.8621 |              0.3129 |               3.005 |                   0.01822 |                         0.004912 |                          0.1716 |
| leave_reactor   | Leave reactor   |       3 |              2160 |                2.019 |                 1.932  |              1.924  |               2.199 |                   0.03615 |                         0.004947 |                          0.3289 |
| leave_nuclei    | Leave nuclei    |       3 |              2160 |                1.157 |                 1.226  |              0.9384 |               1.306 |                   0.03366 |                         0.009542 |                          0.1837 |

## Panel F Mechanism Summary

| entry              | primary_metric                   |   primary_value |   state_fraction_mae |   radius_state_fraction_mae | interpretation                                                                                                                |
|:-------------------|:---------------------------------|----------------:|---------------------:|----------------------------:|:------------------------------------------------------------------------------------------------------------------------------|
| No shielding       | mean paired observable log10 MAE |          1.178  |            0.02488   |                   0.002394  | Removing shielding increases effective high-density response, especially in high-attenuation/high-pressure subsets.           |
| Fixed distribution | mean paired observable log10 MAE |          0.7113 |            0.07015   |                   0.01767   | Fixed radius priors suppress the radius-frequency response (-0.519 to 0.010).                                                 |
| No energy cap      | budget-active fraction           |          0.1917 |            4.937e-18 |                   4.233e-19 | Energy cap constrains observable magnitudes in 19.17% of worlds; v1 uniform scaling leaves latent fractions unchanged.        |
| Threshold gate     | threshold-active fraction        |          0.9903 |            0.04936   |                   0.004113  | Soft threshold gate selectively suppresses s2/s3/s4 and changes latent composition; it is not a calibrated reactor threshold. |

Interpretation: random held-out virtual-world performance is an interpolation check. Leave-frequency, leave-reactor and leave-nuclei folds are out-of-prior/block-split diagnostics and are intentionally harder.

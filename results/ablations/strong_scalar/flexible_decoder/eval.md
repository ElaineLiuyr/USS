# LABP Closure Evaluation

This amortized closure run evaluates held-out splits with up to 1512 rows per split.
The state-resolved mode predicts standardized log10 observables and integrated latent-state population fractions.
Ablation modes may predict observables only. This is not yet the full radius/space-resolved LABP population model.

- Checkpoint: `models/labp_closure/labp_closure_v1_single_scalar_flexible.pt`

## Split Metrics

| split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   state_fraction_rmse_mean |   state_kl_mean |   radius_state_fraction_mae_mean |   radius_state_kl_mean |   radius_fraction_mae_mean |   radius_kl_mean |
|:--------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|---------------------------:|----------------:|---------------------------------:|-----------------------:|---------------------------:|-----------------:|
| train   |   1512 |             0.949405 |               1.28043 |      0.920516 |                       nan |                        nan |             nan |                              nan |                    nan |                        nan |              nan |
| val     |    324 |             1.24112  |               1.80222 |      0.824644 |                       nan |                        nan |             nan |                              nan |                    nan |                        nan |              nan |
| test    |    324 |             1.38071  |               1.99431 |      0.803117 |                       nan |                        nan |             nan |                              nan |                    nan |                        nan |              nan |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |    1.65933  |      2.60944 |   0.851852 |
| test    | Y_OH         |    0.990304 |      1.2899  |   0.855525 |
| test    | Y_H2O2       |    1.22106  |      1.63698 |   0.822878 |
| test    | Y_KI         |    1.65216  |      2.44093 |   0.682214 |

## Test State Metrics

| split   | state                 |   fraction_mae |   fraction_rmse |   true_mean_fraction |   pred_mean_fraction |   prior_mean_fraction |
|:--------|:----------------------|---------------:|----------------:|---------------------:|---------------------:|----------------------:|
| test    | s0_low_activity       |            nan |             nan |          0.672094    |                  nan |           0.672094    |
| test    | s1_interfacial_ros    |            nan |             nan |          0.108629    |                  nan |           0.108629    |
| test    | s2_radical_producing  |            nan |             nan |          0.116725    |                  nan |           0.116725    |
| test    | s3_sl_active          |            nan |             nan |          0.101607    |                  nan |           0.101607    |
| test    | s4_over_hot_consuming |            nan |             nan |          0.000944797 |                  nan |           0.000944797 |

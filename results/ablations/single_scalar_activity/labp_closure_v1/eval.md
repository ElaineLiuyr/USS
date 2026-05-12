# LABP Closure Evaluation

This amortized closure run evaluates the 2160-world population-prior v1 dataset.
The state-resolved mode predicts standardized log10 observables and integrated latent-state population fractions. Ablation modes predict observables only.
It is not yet the full radius/space-resolved LABP population model.

- Checkpoint: `models/labp_closure/labp_closure_v1_single_scalar.pt`

## Split Metrics

| split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   state_fraction_rmse_mean |   state_kl_mean |
|:--------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|---------------------------:|----------------:|
| train   |   1512 |              1.29779 |               1.82027 |      0.833004 |                       nan |                        nan |             nan |
| val     |    324 |              1.31652 |               1.89843 |      0.803393 |                       nan |                        nan |             nan |
| test    |    324 |              1.38081 |               1.96959 |      0.796666 |                       nan |                        nan |             nan |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |    1.53188  |     2.51609  |   0.862262 |
| test    | Y_OH         |    0.735107 |     0.998944 |   0.91335  |
| test    | Y_H2O2       |    1.01298  |     1.47331  |   0.856527 |
| test    | Y_KI         |    2.24329  |     2.89001  |   0.554523 |

## Test State Metrics

| split   | state                 |   fraction_mae |   fraction_rmse |   true_mean_fraction |   pred_mean_fraction |
|:--------|:----------------------|---------------:|----------------:|---------------------:|---------------------:|
| test    | s0_low_activity       |            nan |             nan |          0.672094    |                  nan |
| test    | s1_interfacial_ros    |            nan |             nan |          0.108629    |                  nan |
| test    | s2_radical_producing  |            nan |             nan |          0.116725    |                  nan |
| test    | s3_sl_active          |            nan |             nan |          0.101607    |                  nan |
| test    | s4_over_hot_consuming |            nan |             nan |          0.000944797 |                  nan |

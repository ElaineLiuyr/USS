# LABP Closure Evaluation

This amortized closure run evaluates the 2160-world population-prior v1 dataset.
The state-resolved mode predicts standardized log10 observables and integrated latent-state population fractions. Ablation modes predict observables only.
It is not yet the full radius/space-resolved LABP population model.

- Checkpoint: `models/labp_closure/labp_closure_v1_no_states.pt`

## Split Metrics

| split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   state_fraction_rmse_mean |   state_kl_mean |
|:--------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|---------------------------:|----------------:|
| train   |   1512 |             0.295769 |              0.435449 |      0.991631 |                       nan |                        nan |             nan |
| val     |    324 |             0.601099 |              1.16229  |      0.922687 |                       nan |                        nan |             nan |
| test    |    324 |             0.648025 |              1.19529  |      0.927373 |                       nan |                        nan |             nan |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |    0.84168  |     1.48292  |   0.952155 |
| test    | Y_OH         |    0.428103 |     0.678501 |   0.960025 |
| test    | Y_H2O2       |    0.562807 |     1.14047  |   0.91403  |
| test    | Y_KI         |    0.759512 |     1.47929  |   0.883284 |

## Test State Metrics

| split   | state                 |   fraction_mae |   fraction_rmse |   true_mean_fraction |   pred_mean_fraction |
|:--------|:----------------------|---------------:|----------------:|---------------------:|---------------------:|
| test    | s0_low_activity       |            nan |             nan |          0.672094    |                  nan |
| test    | s1_interfacial_ros    |            nan |             nan |          0.108629    |                  nan |
| test    | s2_radical_producing  |            nan |             nan |          0.116725    |                  nan |
| test    | s3_sl_active          |            nan |             nan |          0.101607    |                  nan |
| test    | s4_over_hot_consuming |            nan |             nan |          0.000944797 |                  nan |

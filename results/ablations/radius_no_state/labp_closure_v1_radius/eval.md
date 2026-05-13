# LABP Closure Evaluation

This amortized closure run evaluates held-out splits with up to 1512 rows per split.
The state-resolved mode predicts standardized log10 observables and integrated latent-state population fractions.
Ablation modes may predict observables only. This is not yet the full radius/space-resolved LABP population model.

- Checkpoint: `models/labp_closure/labp_closure_v1_radius_no_state.pt`

## Split Metrics

| split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   state_fraction_rmse_mean |   state_kl_mean |   radius_state_fraction_mae_mean |   radius_state_kl_mean |   radius_fraction_mae_mean |   radius_kl_mean |
|:--------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|---------------------------:|----------------:|---------------------------------:|-----------------------:|---------------------------:|-----------------:|
| train   |   1512 |             0.199137 |              0.277734 |      0.996208 |                       nan |                        nan |             nan |                              nan |                    nan |                 0.00404151 |       0.00266176 |
| val     |    324 |             0.672859 |              1.51939  |      0.905077 |                       nan |                        nan |             nan |                              nan |                    nan |                 0.0053974  |       0.00532993 |
| test    |    324 |             0.613604 |              1.28397  |      0.923569 |                       nan |                        nan |             nan |                              nan |                    nan |                 0.00540497 |       0.00506848 |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |    0.716024 |     1.58968  |   0.963039 |
| test    | Y_OH         |    0.344503 |     0.579115 |   0.973714 |
| test    | Y_H2O2       |    0.597662 |     1.3588   |   0.893945 |
| test    | Y_KI         |    0.796228 |     1.60828  |   0.863578 |

## Test State Metrics

| split   | state                 |   fraction_mae |   fraction_rmse |   true_mean_fraction |   pred_mean_fraction |   prior_mean_fraction |
|:--------|:----------------------|---------------:|----------------:|---------------------:|---------------------:|----------------------:|
| test    | s0_low_activity       |            nan |             nan |          0.678278    |                  nan |           0.678278    |
| test    | s1_interfacial_ros    |            nan |             nan |          0.111103    |                  nan |           0.111103    |
| test    | s2_radical_producing  |            nan |             nan |          0.114445    |                  nan |           0.114445    |
| test    | s3_sl_active          |            nan |             nan |          0.0952472   |                  nan |           0.0952472   |
| test    | s4_over_hot_consuming |            nan |             nan |          0.000926764 |                  nan |           0.000926764 |

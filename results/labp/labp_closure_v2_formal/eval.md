# LABP Closure Evaluation

This amortized closure run evaluates held-out splits with up to 1512 rows per split.
The state-resolved mode predicts standardized log10 observables and integrated latent-state population fractions.
Ablation modes may predict observables only. This is not yet the full radius/space-resolved LABP population model.

- Checkpoint: `models/labp_closure/labp_closure_v2_formal.pt`

## Split Metrics

| split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   state_fraction_rmse_mean |   state_kl_mean |   radius_state_fraction_mae_mean |   radius_state_kl_mean |
|:--------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|---------------------------:|----------------:|---------------------------------:|-----------------------:|
| train   |   1512 |             0.815069 |               1.07423 |      0.994115 |                0.00553398 |                 0.00767644 |      0.00102277 |                       0.00115405 |             0.00538686 |
| val     |    324 |             2.27111  |               3.65233 |      0.925799 |                0.00682396 |                 0.00946443 |      0.00146626 |                       0.00176618 |             0.0124829  |
| test    |    324 |             2.6988   |               4.55666 |      0.897829 |                0.00645867 |                 0.00899209 |      0.00131494 |                       0.00184371 |             0.0144801  |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |    0.753447 |      2.12257 |   0.911348 |
| test    | Y_OH         |    4.18312  |      6.74216 |   0.885489 |
| test    | Y_H2O2       |    0.69465  |      1.46256 |   0.941188 |
| test    | Y_KI         |    5.164    |      7.89934 |   0.853292 |

## Test State Metrics

| split   | state                 |   fraction_mae |   fraction_rmse |   true_mean_fraction |   pred_mean_fraction |   prior_mean_fraction |
|:--------|:----------------------|---------------:|----------------:|---------------------:|---------------------:|----------------------:|
| test    | s0_low_activity       |    0.0128231   |      0.0165551  |          0.668651    |          0.666601    |            0.656393   |
| test    | s1_interfacial_ros    |    0.00602985  |      0.0093829  |          0.117729    |          0.117977    |            0.119304   |
| test    | s2_radical_producing  |    0.00740959  |      0.010379   |          0.109162    |          0.111186    |            0.120168   |
| test    | s3_sl_active          |    0.00598103  |      0.00856089 |          0.103501    |          0.103266    |            0.103131   |
| test    | s4_over_hot_consuming |    4.97894e-05 |      8.2586e-05 |          0.000956404 |          0.000969744 |            0.00100337 |

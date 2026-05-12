# LABP Closure Smoke Evaluation

This is a small amortized closure smoke test on 108 population-prior virtual worlds.
It predicts standardized log10 observables and integrated latent-state population fractions.
It is not yet the full radius/space-resolved LABP population model.

- Checkpoint: `models/labp_closure/labp_closure_smoke_v0.pt`

## Split Metrics

| split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   state_fraction_rmse_mean |   state_kl_mean |
|:--------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|---------------------------:|----------------:|
| train   |     76 |             0.529586 |               1.07396 |      0.912354 |                 0.0233672 |                  0.0334752 |       0.0234268 |
| val     |     16 |             1.21537  |               1.75985 |      0.695976 |                 0.0422826 |                  0.060641  |       0.0630977 |
| test    |     16 |             2.27734  |               4.55864 |      0.356854 |                 0.0461965 |                  0.0817402 |       0.095036  |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |     4.50982 |     10.9863  |   0.160307 |
| test    | Y_OH         |     1.60193 |      2.68992 |   0.431629 |
| test    | Y_H2O2       |     1.54255 |      2.54637 |   0.386188 |
| test    | Y_KI         |     1.45506 |      2.01194 |   0.449293 |

## Test State Metrics

| split   | state                 |   fraction_mae |   fraction_rmse |   true_mean_fraction |   pred_mean_fraction |
|:--------|:----------------------|---------------:|----------------:|---------------------:|---------------------:|
| test    | s0_low_activity       |      0.0950224 |       0.165661  |          0.652867    |            0.681421  |
| test    | s1_interfacial_ros    |      0.0583592 |       0.136965  |          0.120212    |            0.0850561 |
| test    | s2_radical_producing  |      0.0305942 |       0.04371   |          0.124892    |            0.113323  |
| test    | s3_sl_active          |      0.0368061 |       0.0504679 |          0.101176    |            0.109146  |
| test    | s4_over_hot_consuming |      0.0102007 |       0.011897  |          0.000852979 |            0.0110537 |

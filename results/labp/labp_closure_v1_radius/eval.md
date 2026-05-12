# LABP Closure Evaluation

This amortized closure run evaluates held-out splits with up to 1512 rows per split.
The state-resolved mode predicts standardized log10 observables and integrated latent-state population fractions.
Ablation modes may predict observables only. This is not yet the full radius/space-resolved LABP population model.

- Checkpoint: `models/labp_closure/labp_closure_v1_radius.pt`

## Split Metrics

| split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   state_fraction_rmse_mean |   state_kl_mean |   radius_state_fraction_mae_mean |   radius_state_kl_mean |
|:--------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|---------------------------:|----------------:|---------------------------------:|-----------------------:|
| train   |   1512 |             0.171093 |              0.244815 |      0.997133 |                0.00526874 |                 0.00734658 |     0.000874875 |                       0.00109064 |             0.00461299 |
| val     |    324 |             0.621255 |              1.50006  |      0.905617 |                0.00766454 |                 0.0125322  |     0.00226644  |                       0.001508   |             0.00930883 |
| test    |    324 |             0.533249 |              1.16341  |      0.93194  |                0.00744526 |                 0.0124193  |     0.00223264  |                       0.00149241 |             0.00910995 |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |    0.589175 |     1.27602  |   0.976186 |
| test    | Y_OH         |    0.281775 |     0.500602 |   0.980359 |
| test    | Y_H2O2       |    0.524411 |     1.27317  |   0.906891 |
| test    | Y_KI         |    0.737634 |     1.60387  |   0.864325 |

## Test State Metrics

| split   | state                 |   fraction_mae |   fraction_rmse |   true_mean_fraction |   pred_mean_fraction |
|:--------|:----------------------|---------------:|----------------:|---------------------:|---------------------:|
| test    | s0_low_activity       |    0.0147293   |     0.0232259   |          0.678278    |          0.675581    |
| test    | s1_interfacial_ros    |    0.00747245  |     0.0126131   |          0.111103    |          0.111024    |
| test    | s2_radical_producing  |    0.00681382  |     0.0114769   |          0.114445    |          0.115092    |
| test    | s3_sl_active          |    0.00804517  |     0.0145316   |          0.0952472   |          0.0974302   |
| test    | s4_over_hot_consuming |    0.000165611 |     0.000248827 |          0.000926764 |          0.000873277 |

# LABP Closure Evaluation

This amortized closure run evaluates the 2160-world population-prior v1 dataset.
The state-resolved mode predicts standardized log10 observables and integrated latent-state population fractions. Ablation modes predict observables only.
It is not yet the full radius/space-resolved LABP population model.

- Checkpoint: `models/labp_closure/labp_closure_v1.pt`

## Split Metrics

| split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   state_fraction_rmse_mean |   state_kl_mean |
|:--------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|---------------------------:|----------------:|
| train   |   1512 |             0.290406 |              0.564338 |      0.986842 |                 0.0081011 |                  0.0126072 |      0.00235286 |
| val     |    324 |             0.584231 |              1.16554  |      0.921159 |                 0.0110043 |                  0.0169792 |      0.0040868  |
| test    |    324 |             0.634493 |              1.32544  |      0.91317  |                 0.0106658 |                  0.0162726 |      0.00393772 |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |    0.850646 |     1.75793  |   0.932764 |
| test    | Y_OH         |    0.430108 |     0.767141 |   0.948899 |
| test    | Y_H2O2       |    0.586492 |     1.34827  |   0.879845 |
| test    | Y_KI         |    0.670725 |     1.42843  |   0.891171 |

## Test State Metrics

| split   | state                 |   fraction_mae |   fraction_rmse |   true_mean_fraction |   pred_mean_fraction |
|:--------|:----------------------|---------------:|----------------:|---------------------:|---------------------:|
| test    | s0_low_activity       |    0.0218998   |     0.0298818   |          0.672094    |          0.672512    |
| test    | s1_interfacial_ros    |    0.0105478   |     0.0216478   |          0.108629    |          0.107822    |
| test    | s2_radical_producing  |    0.00967492  |     0.0135716   |          0.116725    |          0.116964    |
| test    | s3_sl_active          |    0.0109789   |     0.0158544   |          0.101607    |          0.101811    |
| test    | s4_over_hot_consuming |    0.000227619 |     0.000407566 |          0.000944797 |          0.000890725 |

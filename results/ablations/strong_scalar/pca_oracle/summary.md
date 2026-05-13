# Oracle PCA Scalar Bottleneck

This diagnostic fits a one-dimensional PCA bottleneck on train-split observable vectors and reconstructs observables from that scalar. The scalar is computed from true observables, so this is an upper-bound reconstruction test rather than a predictive operating-condition model.

## Split Metrics

| split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   observable_corr_distance |   explained_variance_ratio_train |
|:--------|-------:|---------------------:|----------------------:|--------------:|---------------------------:|---------------------------------:|
| train   |   1512 |                1.269 |                 1.779 |        0.8373 |                     0.9306 |                           0.8373 |
| val     |    324 |                1.193 |                 1.668 |        0.8436 |                     0.8662 |                           0.8373 |
| test    |    324 |                1.244 |                 1.674 |        0.8395 |                     0.9382 |                           0.8373 |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |      1.294  |       1.942  |     0.918  |
| test    | Y_OH         |      0.6116 |       0.7933 |     0.9453 |
| test    | Y_H2O2       |      0.8673 |       1.175  |     0.9088 |
| test    | Y_KI         |      2.204  |       2.786  |     0.5859 |

## PC1 Loadings

| observable   |   pc1_loading |
|:-------------|--------------:|
| Y_SL         |        0.5187 |
| Y_OH         |        0.5316 |
| Y_H2O2       |        0.5206 |
| Y_KI         |        0.421  |

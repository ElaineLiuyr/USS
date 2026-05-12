# CatBoost / Tree Baselines

These are direct observable baselines. They do not predict latent states or radius-state decomposition.
`pi_like` descriptors are dimensionless-inspired engineered groups for internal comparison; they are not a full reproduction of Zhu 2025 Pi groups.

## Test Summary

| model            |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   corr_frobenius_distance |   corr_mean_abs_error | has_latent_decomposition   | notes                                                                        | source                                         |
|:-----------------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|----------------------:|:---------------------------|:-----------------------------------------------------------------------------|:-----------------------------------------------|
| catboost_raw     |    324 |             0.846289 |               2.1418  |      0.795222 |                  0.156946 |             0.0267813 | False                      | catboost direct observable baseline using raw descriptors.                   | results/baselines/catboost_pi/catboost_raw     |
| catboost_pi_like |    324 |             0.738842 |               2.02491 |      0.816383 |                  0.110813 |             0.0189646 | False                      | catboost direct observable baseline using pi_like descriptors.               | results/baselines/catboost_pi/catboost_pi_like |
| hgb_raw          |    324 |             0.93677  |               2.01713 |      0.818382 |                  0.13253  |             0.022083  | False                      | hist_gradient_boosting direct observable baseline using raw descriptors.     | results/baselines/catboost_pi/hgb_raw          |
| hgb_pi_like      |    324 |             0.70735  |               1.78483 |      0.859897 |                  0.130073 |             0.0211304 | False                      | hist_gradient_boosting direct observable baseline using pi_like descriptors. | results/baselines/catboost_pi/hgb_pi_like      |

## Test Observable Metrics

| model            | model_family           | feature_set   | split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:-----------------|:-----------------------|:--------------|:--------|:-------------|------------:|-------------:|-----------:|
| catboost_raw     | catboost               | raw           | test    | Y_SL         |    1.36216  |      4.03672 |   0.645467 |
| catboost_raw     | catboost               | raw           | test    | Y_OH         |    0.497799 |      1.3214  |   0.848381 |
| catboost_raw     | catboost               | raw           | test    | Y_H2O2       |    0.690387 |      1.70734 |   0.807326 |
| catboost_raw     | catboost               | raw           | test    | Y_KI         |    0.834812 |      1.50174 |   0.879714 |
| catboost_pi_like | catboost               | pi_like       | test    | Y_SL         |    1.46009  |      4.06371 |   0.64071  |
| catboost_pi_like | catboost               | pi_like       | test    | Y_OH         |    0.416873 |      1.26666 |   0.860682 |
| catboost_pi_like | catboost               | pi_like       | test    | Y_H2O2       |    0.573504 |      1.51866 |   0.847558 |
| catboost_pi_like | catboost               | pi_like       | test    | Y_KI         |    0.5049   |      1.2506  |   0.916582 |
| hgb_raw          | hist_gradient_boosting | raw           | test    | Y_SL         |    1.52541  |      3.72658 |   0.697851 |
| hgb_raw          | hist_gradient_boosting | raw           | test    | Y_OH         |    0.655237 |      1.24093 |   0.866285 |
| hgb_raw          | hist_gradient_boosting | raw           | test    | Y_H2O2       |    0.79358  |      1.62274 |   0.825947 |
| hgb_raw          | hist_gradient_boosting | raw           | test    | Y_KI         |    0.772852 |      1.47827 |   0.883444 |
| hgb_pi_like      | hist_gradient_boosting | pi_like       | test    | Y_SL         |    1.29268  |      3.55076 |   0.725689 |
| hgb_pi_like      | hist_gradient_boosting | pi_like       | test    | Y_OH         |    0.436539 |      1.01473 |   0.910591 |
| hgb_pi_like      | hist_gradient_boosting | pi_like       | test    | Y_H2O2       |    0.567569 |      1.24753 |   0.897131 |
| hgb_pi_like      | hist_gradient_boosting | pi_like       | test    | Y_KI         |    0.532616 |      1.32631 |   0.906176 |

## Correlation Metrics

| model            | model_family           | feature_set   | split   |   corr_frobenius_distance |   corr_mean_abs_error |
|:-----------------|:-----------------------|:--------------|:--------|--------------------------:|----------------------:|
| catboost_raw     | catboost               | raw           | test    |                  0.156946 |             0.0267813 |
| catboost_pi_like | catboost               | pi_like       | test    |                  0.110813 |             0.0189646 |
| hgb_raw          | hist_gradient_boosting | raw           | test    |                  0.13253  |             0.022083  |
| hgb_pi_like      | hist_gradient_boosting | pi_like       | test    |                  0.130073 |             0.0211304 |

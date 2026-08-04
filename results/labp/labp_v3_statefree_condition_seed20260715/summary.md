# Strict latent-to-observable LABP

- Seed: `20260715`; best epoch: `76`.
- Split: `stratified_group_random`; test conditions: `24`.
- Observable path: **integral**; auxiliary supervision: **none**.
- Graph: descriptors -> unsupervised factors learned only from macroscopic observables -> nonnegative population integral -> observables.
- Source integral closure: not applicable (generator response factors are absent).
- Test mean log10 MAE: `1.0571`; mean R²: `0.8494`.
- Test radius-state fraction MAE: `nan`.
- Factor labels are absent; interface placeholders are excluded from factor metrics (N/A).

## Test observables

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |     1.7457  |       3.3694 |    0.81868 |
| test    | Y_OH         |     0.90218 |       1.3984 |    0.87801 |
| test    | Y_H2O2       |     0.76976 |       1.5119 |    0.85231 |
| test    | Y_KI         |     0.81077 |       1.6319 |    0.84859 |

## Test states

| split   | state       | diagnostic_role      |   fraction_mae |   fraction_rmse |   true_mean_fraction |   true_p95_fraction |   true_max_fraction |   pred_mean_fraction |
|:--------|:------------|:---------------------|---------------:|----------------:|---------------------:|--------------------:|--------------------:|---------------------:|
| test    | radius_mass | factor_labels_absent |            nan |             nan |                  nan |                 nan |                 nan |                  nan |

Config: `labp_v3_statefree_condition`.

# Strict latent-to-observable LABP

- Seed: `20260718`; best epoch: `417`.
- Split: `stratified_group_random`; test conditions: `24`.
- Observable path: **integral**; auxiliary supervision: **none**.
- Graph: descriptors -> unsupervised factors learned only from macroscopic observables -> nonnegative population integral -> observables.
- Source integral closure: not applicable (generator response factors are absent).
- Test mean log10 MAE: `0.7993`; mean R²: `0.8300`.
- Test radius-state fraction MAE: `nan`.
- Factor labels are absent; interface placeholders are excluded from factor metrics (N/A).

## Test observables

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |     1.2793  |       3.2848 |    0.82373 |
| test    | Y_OH         |     0.57102 |       1.0885 |    0.90243 |
| test    | Y_H2O2       |     0.71652 |       1.7821 |    0.78626 |
| test    | Y_KI         |     0.63042 |       1.5453 |    0.80764 |

## Test states

| split   | state       | diagnostic_role      |   fraction_mae |   fraction_rmse |   true_mean_fraction |   true_p95_fraction |   true_max_fraction |   pred_mean_fraction |
|:--------|:------------|:---------------------|---------------:|----------------:|---------------------:|--------------------:|--------------------:|---------------------:|
| test    | radius_mass | factor_labels_absent |            nan |             nan |                  nan |                 nan |                 nan |                  nan |

Config: `labp_v3_statefree_condition`.

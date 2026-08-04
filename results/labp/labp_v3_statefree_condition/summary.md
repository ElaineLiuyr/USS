# Strict latent-to-observable LABP

- Seed: `20260716`; best epoch: `205`.
- Split: `stratified_group_random`; test conditions: `24`.
- Observable path: **integral**; auxiliary supervision: **none**.
- Graph: descriptors -> unsupervised factors learned only from macroscopic observables -> nonnegative population integral -> observables.
- Source integral closure: not applicable (generator response factors are absent).
- Test mean log10 MAE: `1.0042`; mean R²: `0.7294`.
- Test radius-state fraction MAE: `nan`.
- Factor labels are absent; interface placeholders are excluded from factor metrics (N/A).

## Test observables

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |     1.457   |       2.8804 |    0.7771  |
| test    | Y_OH         |     0.67023 |       1.1781 |    0.84588 |
| test    | Y_H2O2       |     0.91658 |       2.1217 |    0.64524 |
| test    | Y_KI         |     0.97305 |       2.2595 |    0.64936 |

## Test states

| split   | state       | diagnostic_role      |   fraction_mae |   fraction_rmse |   true_mean_fraction |   true_p95_fraction |   true_max_fraction |   pred_mean_fraction |
|:--------|:------------|:---------------------|---------------:|----------------:|---------------------:|--------------------:|--------------------:|---------------------:|
| test    | radius_mass | factor_labels_absent |            nan |             nan |                  nan |                 nan |                 nan |                  nan |

Config: `labp_v3_statefree_condition`.

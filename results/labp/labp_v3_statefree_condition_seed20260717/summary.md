# Strict latent-to-observable LABP

- Seed: `20260717`; best epoch: `477`.
- Split: `stratified_group_random`; test conditions: `24`.
- Observable path: **integral**; auxiliary supervision: **none**.
- Graph: descriptors -> unsupervised factors learned only from macroscopic observables -> nonnegative population integral -> observables.
- Source integral closure: not applicable (generator response factors are absent).
- Test mean log10 MAE: `0.7376`; mean R²: `0.8374`.
- Test radius-state fraction MAE: `nan`.
- Factor labels are absent; interface placeholders are excluded from factor metrics (N/A).

## Test observables

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |     1.0379  |      1.7396  |    0.90733 |
| test    | Y_OH         |     0.53069 |      0.87375 |    0.91914 |
| test    | Y_H2O2       |     0.7322  |      1.9617  |    0.74802 |
| test    | Y_KI         |     0.64951 |      1.6717  |    0.77528 |

## Test states

| split   | state       | diagnostic_role      |   fraction_mae |   fraction_rmse |   true_mean_fraction |   true_p95_fraction |   true_max_fraction |   pred_mean_fraction |
|:--------|:------------|:---------------------|---------------:|----------------:|---------------------:|--------------------:|--------------------:|---------------------:|
| test    | radius_mass | factor_labels_absent |            nan |             nan |                  nan |                 nan |                 nan |                  nan |

Config: `labp_v3_statefree_condition`.

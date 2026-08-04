# Strict latent-to-observable LABP

- Seed: `20260719`; best epoch: `159`.
- Split: `stratified_group_random`; test conditions: `24`.
- Observable path: **integral**; auxiliary supervision: **none**.
- Graph: descriptors -> unsupervised factors learned only from macroscopic observables -> nonnegative population integral -> observables.
- Source integral closure: not applicable (generator response factors are absent).
- Test mean log10 MAE: `0.8664`; mean R²: `0.8093`.
- Test radius-state fraction MAE: `nan`.
- Factor labels are absent; interface placeholders are excluded from factor metrics (N/A).

## Test observables

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |     1.4201  |       2.81   |    0.75512 |
| test    | Y_OH         |     0.72509 |       1.2564 |    0.83367 |
| test    | Y_H2O2       |     0.71064 |       1.7644 |    0.81613 |
| test    | Y_KI         |     0.60981 |       1.4605 |    0.83223 |

## Test states

| split   | state       | diagnostic_role      |   fraction_mae |   fraction_rmse |   true_mean_fraction |   true_p95_fraction |   true_max_fraction |   pred_mean_fraction |
|:--------|:------------|:---------------------|---------------:|----------------:|---------------------:|--------------------:|--------------------:|---------------------:|
| test    | radius_mass | factor_labels_absent |            nan |             nan |                  nan |                 nan |                 nan |                  nan |

Config: `labp_v3_statefree_condition`.

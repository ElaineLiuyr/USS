# Direct MLP Baseline

This baseline is the no-states observable-only MLP repackaged as the formal direct-ML baseline.
It uses the same operating and nuisance descriptors as LABP but predicts only macroscopic observables.
It does not output latent state or radius-state decomposition.

- Source: `results/ablations/no_states/labp_closure_v1`
- Copied files: eval.md, metrics.csv, metrics_by_observable.csv, metrics_by_state.csv, predictions_test.csv, run_summary.json, history.csv

## Test Summary

| model      | source                                      |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   corr_frobenius_distance |   corr_mean_abs_error | has_latent_decomposition   | notes                                                                   |
|:-----------|:--------------------------------------------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|----------------------:|:---------------------------|:------------------------------------------------------------------------|
| direct_mlp | results/ablations/no_states/labp_closure_v1 |    324 |             0.648025 |               1.19529 |      0.927373 |                   0.10108 |             0.0184594 | False                      | Packaged from no-states direct MLP ablation; predicts observables only. |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |    0.84168  |     1.48292  |   0.952155 |
| test    | Y_OH         |    0.428103 |     0.678501 |   0.960025 |
| test    | Y_H2O2       |    0.562807 |     1.14047  |   0.91403  |
| test    | Y_KI         |    0.759512 |     1.47929  |   0.883284 |

# LABP Closure v1 Internal Comparison

## Test split summary

| model                  |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   state_kl_mean |
|:-----------------------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|----------------:|
| state_resolved_labp_v1 |    324 |             0.634493 |               1.32544 |      0.91317  |                 0.0106658 |      0.00393772 |
| no_states_direct_mlp   |    324 |             0.648025 |               1.19529 |      0.927373 |               nan         |    nan          |
| single_scalar_activity |    324 |             1.38081  |               1.96959 |      0.796666 |               nan         |    nan          |

## Test correlation structure

| model                  |   corr_frobenius_distance |   corr_mean_abs_error |
|:-----------------------|--------------------------:|----------------------:|
| state_resolved_labp_v1 |                 0.0937823 |             0.0169789 |
| no_states_direct_mlp   |                 0.10108   |             0.0184594 |
| single_scalar_activity |                 0.938154  |             0.165893  |

## Test observable metrics

| model                  | split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:-----------------------|:--------|:-------------|------------:|-------------:|-----------:|
| state_resolved_labp_v1 | test    | Y_SL         |    0.850646 |     1.75793  |   0.932764 |
| state_resolved_labp_v1 | test    | Y_OH         |    0.430108 |     0.767141 |   0.948899 |
| state_resolved_labp_v1 | test    | Y_H2O2       |    0.586492 |     1.34827  |   0.879845 |
| state_resolved_labp_v1 | test    | Y_KI         |    0.670725 |     1.42843  |   0.891171 |
| no_states_direct_mlp   | test    | Y_SL         |    0.84168  |     1.48292  |   0.952155 |
| no_states_direct_mlp   | test    | Y_OH         |    0.428103 |     0.678501 |   0.960025 |
| no_states_direct_mlp   | test    | Y_H2O2       |    0.562807 |     1.14047  |   0.91403  |
| no_states_direct_mlp   | test    | Y_KI         |    0.759512 |     1.47929  |   0.883284 |
| single_scalar_activity | test    | Y_SL         |    1.53188  |     2.51609  |   0.862262 |
| single_scalar_activity | test    | Y_OH         |    0.735107 |     0.998944 |   0.91335  |
| single_scalar_activity | test    | Y_H2O2       |    1.01298  |     1.47331  |   0.856527 |
| single_scalar_activity | test    | Y_KI         |    2.24329  |     2.89001  |   0.554523 |

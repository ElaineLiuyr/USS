# LABP v1 vs v2 Comparison

- Diagnostic figure: `figures/draft/labp_v1_v2_comparison.png`.
- v1 is the radius-binned low-fidelity LABP closure.
- v2 is the residual-corrected, formal state-correction LABP closure.

## Key Interpretation

v2 increases the test observable log10 MAE from 0.533 to 2.699, while keeping state-fraction MAE low (0.00646) and radius-state MAE low (0.00184).
This supports treating v2 as a high-fidelity residual-correction sensitivity/stress test rather than replacing v1 as the main predictive closure.

## Model-Level Test Metrics

| model                  | split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   state_fraction_rmse_mean |   state_kl_mean |   radius_state_fraction_mae_mean |   radius_state_kl_mean |
|:-----------------------|:--------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|---------------------------:|----------------:|---------------------------------:|-----------------------:|
| v1_radius_low_fidelity | test    |    324 |             0.533249 |               1.16341 |      0.93194  |                0.00744526 |                 0.0124193  |      0.00223264 |                       0.00149241 |             0.00910995 |
| v2_formal_corrected    | test    |    324 |             2.6988   |               4.55666 |      0.897829 |                0.00645867 |                 0.00899209 |      0.00131494 |                       0.00184371 |             0.0144801  |

## Observable Error

| model                  | split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:-----------------------|:--------|:-------------|------------:|-------------:|-----------:|
| v1_radius_low_fidelity | test    | Y_SL         |    0.589175 |     1.27602  |   0.976186 |
| v1_radius_low_fidelity | test    | Y_OH         |    0.281775 |     0.500602 |   0.980359 |
| v1_radius_low_fidelity | test    | Y_H2O2       |    0.524411 |     1.27317  |   0.906891 |
| v1_radius_low_fidelity | test    | Y_KI         |    0.737634 |     1.60387  |   0.864325 |
| v2_formal_corrected    | test    | Y_SL         |    0.753447 |     2.12257  |   0.911348 |
| v2_formal_corrected    | test    | Y_OH         |    4.18312  |     6.74216  |   0.885489 |
| v2_formal_corrected    | test    | Y_H2O2       |    0.69465  |     1.46256  |   0.941188 |
| v2_formal_corrected    | test    | Y_KI         |    5.164    |     7.89934  |   0.853292 |

## Latent Metrics

| model                  | metric                         |      value |
|:-----------------------|:-------------------------------|-----------:|
| v1_radius_low_fidelity | state_fraction_mae_mean        | 0.00744526 |
| v1_radius_low_fidelity | radius_state_fraction_mae_mean | 0.00149241 |
| v1_radius_low_fidelity | state_kl_mean                  | 0.00223264 |
| v1_radius_low_fidelity | radius_state_kl_mean           | 0.00910995 |
| v2_formal_corrected    | state_fraction_mae_mean        | 0.00645867 |
| v2_formal_corrected    | radius_state_fraction_mae_mean | 0.00184371 |
| v2_formal_corrected    | state_kl_mean                  | 0.00131494 |
| v2_formal_corrected    | radius_state_kl_mean           | 0.0144801  |

## OH/KI Dynamic Range

| model                  | observable   |   rows |   log10_min |   log10_q05 |   log10_q10 |   log10_median |   log10_q90 |   log10_q95 |   log10_max |   robust_range_q95_q05 |   robust_range_q90_q10 |
|:-----------------------|:-------------|-------:|------------:|------------:|------------:|---------------:|------------:|------------:|------------:|-----------------------:|-----------------------:|
| v1_radius_low_fidelity | Y_OH         |   2160 |    -29.6158 |    -24.6136 |    -22.594  |       -16.7224 |    -13.8261 |    -13.2583 |    -11.3512 |                11.3552 |                8.76795 |
| v1_radius_low_fidelity | Y_KI         |   2160 |    -23.6162 |    -23.6162 |    -23.6162 |       -16.8887 |    -13.1276 |    -12.4939 |    -10.31   |                11.1222 |               10.4886  |
| v2_formal_corrected    | Y_OH         |   2160 |   -105.612  |    -96.0985 |    -79.5052 |       -30.001  |    -21.5122 |    -19.8035 |    -16.0581 |                76.295  |               57.993   |
| v2_formal_corrected    | Y_KI         |   2160 |   -115.461  |   -115.461  |   -111.645  |       -31.3386 |    -22.8415 |    -21.2755 |    -16.4807 |                94.1857 |               88.8038  |

## Paired Observable Shift

| observable   |   rows |      median |        q10 |       q90 |       mean |      std |
|:-------------|-------:|------------:|-----------:|----------:|-----------:|---------:|
| Y_H2O2       |   2160 | -17.6387    | -22.5243   | -16.3923  | -18.5876   |  2.74025 |
| Y_KI         |   2160 | -14.9638    | -88.4446   |  -7.71209 | -27.0049   | 26.1401  |
| Y_OH         |   2160 | -12.8417    | -59.6993   |  -6.06022 | -22.363    | 19.8368  |
| Y_SL         |   2160 |   0.0208384 |  -0.793227 |   1.38209 |   0.165906 |  1.08756 |

## Residual Correction Shift

| correction_target   |   rows |     mean |   median |      q10 |      q90 |      min |      max |
|:--------------------|-------:|---------:|---------:|---------:|---------:|---------:|---------:|
| OH                  |   2160 | -61.8041 | -65.5721 | -77.2221 | -40.3083 | -79.9802 | -22.632  |
| H2O2                |   2160 | -65.8579 | -68.0216 | -76.8085 | -51.4439 | -79.7979 | -34.9742 |

## State Prior to Corrected Target Shift

| split   | state                 |   rows |   mean_abs_shift |   median_shift |    q10_shift |   q90_shift |   max_abs_shift |
|:--------|:----------------------|-------:|-----------------:|---------------:|-------------:|------------:|----------------:|
| train   | s0_low_activity       |   1512 |      0.0291021   |    0.00618172  | -0.0268371   | 0.0739394   |      0.131541   |
| train   | s1_interfacial_ros    |   1512 |      0.0120656   |    0.00393304  | -0.0256309   | 0.0128891   |      0.0988895  |
| train   | s2_radical_producing  |   1512 |      0.0150564   |   -0.0113453   | -0.0308768   | 0.00594506  |      0.0672791  |
| train   | s3_sl_active          |   1512 |      0.0138824   |    0.00400291  | -0.0255613   | 0.0177341   |      0.0755471  |
| train   | s4_over_hot_consuming |   1512 |      0.000114987 |    2.7651e-05  | -0.00030997  | 9.32518e-05 |      0.00117593 |
| val     | s0_low_activity       |    324 |      0.0301935   |    0.00419309  | -0.0354399   | 0.0700167   |      0.132436   |
| val     | s1_interfacial_ros    |    324 |      0.0112623   |    0.00506685  | -0.0203563   | 0.0153314   |      0.0991696  |
| val     | s2_radical_producing  |    324 |      0.0159518   |   -0.0127403   | -0.0338915   | 0.006698    |      0.053375   |
| val     | s3_sl_active          |    324 |      0.0149891   |    0.00491918  | -0.0220814   | 0.0216501   |      0.0740625  |
| val     | s4_over_hot_consuming |    324 |      0.000104862 |    3.09864e-05 | -0.000224188 | 0.000105238 |      0.00116369 |
| test    | s0_low_activity       |    324 |      0.0282559   |    0.00522084  | -0.0270184   | 0.0712592   |      0.132356   |
| test    | s1_interfacial_ros    |    324 |      0.0122871   |    0.00399197  | -0.0260252   | 0.0142536   |      0.0875953  |
| test    | s2_radical_producing  |    324 |      0.0148809   |   -0.00982827  | -0.0306555   | 0.00634731  |      0.0672367  |
| test    | s3_sl_active          |    324 |      0.0141304   |    0.00378238  | -0.0243113   | 0.0197608   |      0.0712529  |
| test    | s4_over_hot_consuming |    324 |      0.000115467 |    2.36804e-05 | -0.000300773 | 9.58575e-05 |      0.00112094 |

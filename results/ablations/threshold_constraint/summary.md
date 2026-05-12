# Cavitation Threshold Constraint Diagnostic

The threshold model applies a Minnaert-radius-aware soft pressure gate to the strong activity states (`s2_radical_producing`, `s3_sl_active`, and `s4_over_hot_consuming`). Below the local threshold, these state probabilities are suppressed and the state probabilities are renormalized before observable integration.

- Figure: `figures/draft/threshold_constraint_diagnostic_v1.png`

## Paired Macro Metrics

|   paired_rows |   threshold_active_rows |   threshold_active_fraction |   median_below_threshold_fraction |   median_gate_weighted_mean |   median_strong_suppressed_fraction |   p90_strong_suppressed_fraction |   median_threshold_ratio |   Y_SL_median_log10_shift |   Y_SL_p10_log10_shift |   Y_SL_paired_log10_mae |   Y_SL_active_median_log10_shift |   Y_SL_active_p10_log10_shift |   Y_OH_median_log10_shift |   Y_OH_p10_log10_shift |   Y_OH_paired_log10_mae |   Y_OH_active_median_log10_shift |   Y_OH_active_p10_log10_shift |   Y_H2O2_median_log10_shift |   Y_H2O2_p10_log10_shift |   Y_H2O2_paired_log10_mae |   Y_H2O2_active_median_log10_shift |   Y_H2O2_active_p10_log10_shift |   Y_KI_median_log10_shift |   Y_KI_p10_log10_shift |   Y_KI_paired_log10_mae |   Y_KI_active_median_log10_shift |   Y_KI_active_p10_log10_shift |
|--------------:|------------------------:|----------------------------:|----------------------------------:|----------------------------:|------------------------------------:|---------------------------------:|-------------------------:|--------------------------:|-----------------------:|------------------------:|---------------------------------:|------------------------------:|--------------------------:|-----------------------:|------------------------:|---------------------------------:|------------------------------:|----------------------------:|-------------------------:|--------------------------:|-----------------------------------:|--------------------------------:|--------------------------:|-----------------------:|------------------------:|---------------------------------:|------------------------------:|
|          2160 |                    2139 |                    0.990278 |                                 1 |                    0.118941 |                            0.710705 |                          0.94697 |                 0.318027 |                 -0.442783 |               -1.01364 |                 0.47494 |                        -0.448823 |                      -1.01495 |                 -0.101401 |              -0.405204 |                0.158867 |                        -0.102431 |                     -0.406218 |                  -0.0212314 |                -0.203147 |                  0.285376 |                         -0.0220399 |                       -0.203473 |               -0.00371876 |             -0.0902858 |               0.0272552 |                      -0.00391102 |                    -0.0907761 |

## Threshold Quantiles

|   rows |   threshold_active_fraction |   below_fraction_q50 |   below_fraction_q90 |   gate_q10 |   gate_q50 |   gate_q90 |   suppressed_fraction_q50 |   suppressed_fraction_q90 |   suppressed_fraction_q99 |
|-------:|----------------------------:|---------------------:|---------------------:|-----------:|-----------:|-----------:|--------------------------:|--------------------------:|--------------------------:|
|   2160 |                    0.990278 |                    1 |                    1 |  0.0302527 |   0.118941 |   0.674002 |                  0.710705 |                   0.94697 |                  0.972419 |

## Threshold Activation by Pressure

|   pressure_Pa |   threshold_active_fraction |   median_strong_suppressed_fraction |   median_gate_weighted_mean |
|--------------:|----------------------------:|------------------------------------:|----------------------------:|
|        120000 |                    1        |                            0.922573 |                   0.0479404 |
|        200000 |                    1        |                            0.872897 |                   0.0626107 |
|        350000 |                    1        |                            0.686198 |                   0.137401  |
|        500000 |                    0.997222 |                            0.558522 |                   0.234485  |
|        650000 |                    0.983333 |                            0.406736 |                   0.377846  |
|        800000 |                    0.961111 |                            0.302131 |                   0.494482  |

## Observable Shift on Threshold-Active Rows

| subset           | observable   | observable_label   |   rows |   median_log10_shift |   p10_log10_shift |   mean_abs_log10_shift |
|:-----------------|:-------------|:-------------------|-------:|---------------------:|------------------:|-----------------------:|
| threshold_active | Y_SL         | SL                 |   2139 |          -0.448823   |        -1.01495   |               0.479596 |
| threshold_active | Y_OH         | OH                 |   2139 |          -0.102431   |        -0.406218  |               0.160426 |
| threshold_active | Y_H2O2       | H2O2               |   2139 |          -0.0220399  |        -0.203473  |               0.288176 |
| threshold_active | Y_KI         | KI                 |   2139 |          -0.00391102 |        -0.0907761 |               0.027522 |

## Correlation Metrics

| model                     |   corr_frobenius_distance |   corr_mean_abs_error |
|:--------------------------|--------------------------:|----------------------:|
| threshold_vs_no_threshold |                 0.0659278 |             0.0117103 |

## Latent Fraction Metrics

|   paired_worlds |   state_fraction_mae |   state_fraction_rmse |
|----------------:|---------------------:|----------------------:|
|            2160 |            0.0493618 |              0.074313 |

|   paired_cells |   radius_state_fraction_mae |   radius_state_fraction_rmse |
|---------------:|----------------------------:|-----------------------------:|
|         129600 |                  0.00411348 |                     0.014691 |

## Global State-Fraction Shift

| state                 |   threshold_fraction |   no_threshold_fraction |   fraction_shift |
|:----------------------|---------------------:|------------------------:|-----------------:|
| s0_low_activity       |          0.696946    |              0.615839   |      0.081107    |
| s1_interfacial_ros    |          0.175102    |              0.142176   |      0.0329256   |
| s2_radical_producing  |          0.067504    |              0.130573   |     -0.063069    |
| s3_sl_active          |          0.0599015   |              0.11024    |     -0.0503388   |
| s4_over_hot_consuming |          0.000546584 |              0.00117142 |     -0.000624836 |

## Pressure Trend Summary

| model        | observable   |   median_increment_120_to_350kPa |   median_increment_120_to_800kPa |
|:-------------|:-------------|---------------------------------:|---------------------------------:|
| no_threshold | Y_H2O2       |                          3.66197 |                          4.06987 |
| no_threshold | Y_KI         |                          7.55738 |                          7.98419 |
| no_threshold | Y_OH         |                          4.30039 |                          4.81916 |
| no_threshold | Y_SL         |                          7.81437 |                          9.21958 |
| threshold    | Y_H2O2       |                          3.84179 |                          4.28384 |
| threshold    | Y_KI         |                          7.50381 |                          7.97858 |
| threshold    | Y_OH         |                          4.51473 |                          5.12728 |
| threshold    | Y_SL         |                          8.33491 |                          9.76867 |

## Interpretation

- The constraint is most active in worlds where the effective pressure lies below the radius/frequency-dependent threshold.
- Unlike the v1 energy budget, the threshold constraint changes state and radius-state composition because it selectively suppresses strong states before renormalization.
- Observable shifts are reported as threshold minus no-threshold in log10 space; negative values indicate suppression by the threshold gate.
- This is an idealized soft threshold for virtual prior worlds, not a calibrated experimental cavitation threshold for a specific reactor.

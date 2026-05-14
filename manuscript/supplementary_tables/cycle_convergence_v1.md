# Cycle-Convergence Diagnostic v1

The formal low-fidelity dataset uses four acoustic cycles and analyzes the final three cycles. This diagnostic reruns representative cases with 4, 8 and 12 total cycles while keeping the final-three-cycle analysis window fixed.

## Case Selection

| source_state          |   cases |
|:----------------------|--------:|
| s2_radical_producing  |       8 |
| s4_over_hot_consuming |       8 |
| s3_sl_active          |       8 |
| s0_low_activity       |       5 |
| s1_interfacial_ros    |       5 |

## Dominant-State Match by Source State

|   cycles | source_state          |   state_match_fraction |   paired_cases |
|---------:|:----------------------|-----------------------:|---------------:|
|        4 | s0_low_activity       |                  1     |              5 |
|        4 | s1_interfacial_ros    |                  1     |              5 |
|        4 | s2_radical_producing  |                  0.375 |              8 |
|        4 | s3_sl_active          |                  1     |              8 |
|        4 | s4_over_hot_consuming |                  1     |              8 |
|        8 | s0_low_activity       |                  1     |              5 |
|        8 | s1_interfacial_ros    |                  1     |              5 |
|        8 | s2_radical_producing  |                  0.375 |              8 |
|        8 | s3_sl_active          |                  1     |              8 |
|        8 | s4_over_hot_consuming |                  1     |              8 |

## Compact Summary

| metric                              | scope   |     value | unit        |
|:------------------------------------|:--------|----------:|:------------|
| dominant_state_match_fraction       | 4_vs_12 | 0.8529    | fraction    |
| Rmax_over_R0_relative_delta_median  | 4_vs_12 | 2.522e-13 | fraction    |
| Rmax_over_R0_relative_delta_p90     | 4_vs_12 | 0.09972   | fraction    |
| Tmax_K_relative_delta_median        | 4_vs_12 | 1.75e-13  | fraction    |
| Tmax_K_relative_delta_p90           | 4_vs_12 | 1.365     | fraction    |
| log10_Phi_OH_low_abs_delta_median   | 4_vs_12 | 5.903e-11 | log10 units |
| log10_Phi_OH_low_abs_delta_p90      | 4_vs_12 | 5.022     | log10 units |
| log10_Phi_H2O2_low_abs_delta_median | 4_vs_12 | 4.149e-11 | log10 units |
| log10_Phi_H2O2_low_abs_delta_p90    | 4_vs_12 | 3.92      | log10 units |
| log10_Phi_SL_low_abs_delta_median   | 4_vs_12 | 1.871e-10 | log10 units |
| log10_Phi_SL_low_abs_delta_p90      | 4_vs_12 | 8.615     | log10 units |
| dominant_state_match_fraction       | 8_vs_12 | 0.8529    | fraction    |
| Rmax_over_R0_relative_delta_median  | 8_vs_12 | 9.801e-16 | fraction    |
| Rmax_over_R0_relative_delta_p90     | 8_vs_12 | 0.08241   | fraction    |
| Tmax_K_relative_delta_median        | 8_vs_12 | 1.225e-14 | fraction    |
| Tmax_K_relative_delta_p90           | 8_vs_12 | 0.7113    | fraction    |
| log10_Phi_OH_low_abs_delta_median   | 8_vs_12 | 3.624e-13 | log10 units |
| log10_Phi_OH_low_abs_delta_p90      | 8_vs_12 | 3.723     | log10 units |
| log10_Phi_H2O2_low_abs_delta_median | 8_vs_12 | 3.268e-13 | log10 units |
| log10_Phi_H2O2_low_abs_delta_p90    | 8_vs_12 | 2.883     | log10 units |
| log10_Phi_SL_low_abs_delta_median   | 8_vs_12 | 6.75e-14  | log10 units |
| log10_Phi_SL_low_abs_delta_p90      | 8_vs_12 | 6.412     | log10 units |

## Dominant-State Switches Relative to 12 Cycles

| case_id   |   cycles | source_state         |   frequency_kHz |   pressure_MPa |   R0_um | state_4_or_8    | state_12        |
|:----------|---------:|:---------------------|----------------:|---------------:|--------:|:----------------|:----------------|
| case_010  |        4 | s2_radical_producing |           500   |         0.3    |   3.236 | s0_low_activity | s3_sl_active    |
| case_010  |        8 | s2_radical_producing |           500   |         0.3    |   3.236 | s0_low_activity | s3_sl_active    |
| case_011  |        4 | s2_radical_producing |           500   |         0.3909 |   5.436 | s0_low_activity | s3_sl_active    |
| case_011  |        8 | s2_radical_producing |           500   |         0.3909 |   5.436 | s0_low_activity | s3_sl_active    |
| case_012  |        8 | s2_radical_producing |           573.9 |         0.4414 |   5.325 | s0_low_activity | s3_sl_active    |
| case_013  |        4 | s2_radical_producing |           701.3 |         0.3903 |   4.058 | s0_low_activity | s3_sl_active    |
| case_013  |        8 | s2_radical_producing |           701.3 |         0.3903 |   4.058 | s0_low_activity | s3_sl_active    |
| case_015  |        4 | s2_radical_producing |           810.1 |         0.4755 |   3.242 | s3_sl_active    | s0_low_activity |
| case_016  |        4 | s2_radical_producing |          1000   |         0.7167 |   3.236 | s0_low_activity | s3_sl_active    |
| case_016  |        8 | s2_radical_producing |          1000   |         0.7167 |   3.236 | s0_low_activity | s3_sl_active    |

## Interpretation

This is a low-fidelity numerical protocol check, not a chemical-yield validation. No selected run failed numerically. The median feature deltas are small, and the s0, s1, s3 and s4 representative cases keep the same dominant state as the 12-cycle reference. The state switches are concentrated in s2 radical-producing boundary cases, where longer runs can move the dominant label toward s0 or s3 under the current soft state prior. Large p90 log-proxy deltas mainly reflect near-threshold or near-floor proxy values. The four-cycle protocol is therefore adequate for broad phase-map construction in stable regimes, but radical-producing boundary regions should be described as cycle-sensitive.

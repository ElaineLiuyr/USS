# Observable Head Weight Sensitivity

Weights in the SL, OH, H2O2 and KI heads were perturbed independently by log-uniform factors in [0.5, 1.5].
The analysis reuses the state-decomposition components from the population-prior worlds and checks whether the qualitative observable-state interpretation is stable.

- Figure: `figures/draft/head_weight_sensitivity_v1.png`

## Dominant-State Stability

| observable   |   scenarios |   dominant_match_fraction | dominant_states_seen                    |
|:-------------|------------:|--------------------------:|:----------------------------------------|
| SL           |         512 |                  1        | s3_sl_active                            |
| OH           |         512 |                  1        | s2_radical_producing                    |
| H2O2         |         512 |                  0.941406 | s1_interfacial_ros;s2_radical_producing |
| KI           |         512 |                  0.953125 | s1_interfacial_ros;s2_radical_producing |

## Observable Shift Summary

| observable   |   median_of_median_abs_log10_shift |   p90_of_median_abs_log10_shift |   median_of_p90_abs_log10_shift |
|:-------------|-----------------------------------:|--------------------------------:|--------------------------------:|
| SL           |                          0.122907  |                        0.247382 |                       0.123129  |
| OH           |                          0.0767216 |                        0.181188 |                       0.0868333 |
| H2O2         |                          0.0716386 |                        0.163774 |                       0.0929959 |
| KI           |                          0.0714287 |                        0.175309 |                       0.0844804 |

## Correlation-Distance Summary

|   scenarios |   median_corr_frobenius_distance |   p90_corr_frobenius_distance |   max_corr_frobenius_distance |   median_corr_mean_abs_error |   p90_corr_mean_abs_error |
|------------:|---------------------------------:|------------------------------:|------------------------------:|-----------------------------:|--------------------------:|
|         512 |                        0.0180861 |                     0.0501023 |                     0.0769008 |                   0.00306288 |                0.00798237 |

## Global Fraction Quantiles

| observable   | state                 |         q05 |        q50 |        q95 |
|:-------------|:----------------------|------------:|-----------:|-----------:|
| H2O2         | s0_low_activity       | 0           | 0          | 0          |
| H2O2         | s1_interfacial_ros    | 0.16038     | 0.278011   | 0.426087   |
| H2O2         | s2_radical_producing  | 0.391172    | 0.552361   | 0.710515   |
| H2O2         | s3_sl_active          | 0.0914903   | 0.159583   | 0.282223   |
| H2O2         | s4_over_hot_consuming | 0           | 0          | 0          |
| KI           | s0_low_activity       | 0           | 0          | 0          |
| KI           | s1_interfacial_ros    | 0.161844    | 0.279015   | 0.425626   |
| KI           | s2_radical_producing  | 0.408144    | 0.570016   | 0.718849   |
| KI           | s3_sl_active          | 0.0793944   | 0.141949   | 0.240302   |
| KI           | s4_over_hot_consuming | 0           | 0          | 0          |
| OH           | s0_low_activity       | 0           | 0          | 0          |
| OH           | s1_interfacial_ros    | 0.110107    | 0.193474   | 0.337315   |
| OH           | s2_radical_producing  | 0.45953     | 0.611216   | 0.753389   |
| OH           | s3_sl_active          | 0.104499    | 0.180242   | 0.296124   |
| OH           | s4_over_hot_consuming | 0           | 0          | 0          |
| SL           | s0_low_activity       | 0           | 0          | 0          |
| SL           | s1_interfacial_ros    | 0           | 0          | 0          |
| SL           | s2_radical_producing  | 0           | 0          | 0          |
| SL           | s3_sl_active          | 0.996789    | 0.998379   | 0.999241   |
| SL           | s4_over_hot_consuming | 0.000758685 | 0.00162061 | 0.00321098 |

## Interpretation

- The sensitivity test is intended to check mechanism robustness, not to fit head weights.
- Stable dominant states support the claim that observable decomposition is not an artifact of one exact weight set.
- Large log-shifts indicate that absolute magnitudes remain head-weight dependent and should not be overclaimed.

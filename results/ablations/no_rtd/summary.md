# No-RTD Flow OH Ablation

This ablation uses the digitized Juretic Fig. 6 continuous-flow points. The no-RTD proxy is amplitude-only, so points at the same amplitude but different flow rates receive identical predictions.

## Key Result

- Same-amplitude pair count: 24.
- RTD/residence proxy strict ordering accuracy: 1.000.
- No-RTD strict ordering accuracy: 0.000; tie-aware score: 0.500.
- Spearman(no-RTD amplitude-only, OH): 0.218.
- Spearman(residence proxy, OH): 0.916.

## Metrics

| metric                                   |     value |
|:-----------------------------------------|----------:|
| rows                                     | 16        |
| spearman_no_rtd_amplitude_only_vs_OH     |  0.218443 |
| spearman_rtd_residence_only_vs_OH        |  0.916246 |
| spearman_rtd_amplitude_x_residence_vs_OH |  0.941869 |
| same_amplitude_pair_count                | 24        |
| observed_low_flow_higher_fraction        |  1        |
| rtd_same_amplitude_strict_accuracy       |  1        |
| no_rtd_same_amplitude_strict_accuracy    |  0        |
| no_rtd_same_amplitude_tie_aware_score    |  0.5      |

## Same-Amplitude Pair Ordering

|   amplitude_um |   low_flow_L_min |   high_flow_L_min |   low_flow_OH_TA |   high_flow_OH_TA | observed_low_flow_higher   | rtd_predicts_low_flow_higher   | no_rtd_predicts_tie   | rtd_strict_correct   | no_rtd_strict_correct   |   no_rtd_tie_aware_score |
|---------------:|-----------------:|------------------:|-----------------:|------------------:|:---------------------------|:-------------------------------|:----------------------|:---------------------|:------------------------|-------------------------:|
|              3 |              0.3 |               1   |              310 |                98 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              3 |              0.3 |               2.1 |              310 |                43 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              3 |              0.3 |               3.3 |              310 |                37 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              3 |              1   |               2.1 |               98 |                43 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              3 |              1   |               3.3 |               98 |                37 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              3 |              2.1 |               3.3 |               43 |                37 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              6 |              0.3 |               1   |              372 |               150 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              6 |              0.3 |               2.1 |              372 |                64 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              6 |              0.3 |               3.3 |              372 |                48 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              6 |              1   |               2.1 |              150 |                64 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              6 |              1   |               3.3 |              150 |                48 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              6 |              2.1 |               3.3 |               64 |                48 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              9 |              0.3 |               1   |              328 |               166 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              9 |              0.3 |               2.1 |              328 |                98 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              9 |              0.3 |               3.3 |              328 |                58 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              9 |              1   |               2.1 |              166 |                98 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              9 |              1   |               3.3 |              166 |                58 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|              9 |              2.1 |               3.3 |               98 |                58 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|             12 |              0.3 |               1   |              178 |               106 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|             12 |              0.3 |               2.1 |              178 |                94 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|             12 |              0.3 |               3.3 |              178 |                68 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|             12 |              1   |               2.1 |              106 |                94 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|             12 |              1   |               3.3 |              106 |                68 | True                       | True                           | True                  | True                 | False                   |                      0.5 |
|             12 |              2.1 |               3.3 |               94 |                68 | True                       | True                           | True                  | True                 | False                   |                      0.5 |

## Interpretation

Ignoring residence/flow cannot distinguish the core Juretic Fig. 6 trend within fixed-amplitude groups. This supports keeping a flow/RTD term for OH/TA validation, while still treating it as a proxy because full RTD measurements are unavailable.

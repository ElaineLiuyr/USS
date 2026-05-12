# OH/TA Flow RTD Head Check

## Head definition

The formal flow head converts a local OH/TA source-rate proxy into a continuous-flow outlet signal by integrating the cumulative unit-rate response over a normalized residence-time distribution:

`Y_OH,flow = source_rate * int A(t) E(t) dt`

For Juretic Fig. 6 the point-level RTD is unavailable, so the check uses a mean residence-time proxy from `reactor_volume / flow_rate`. The no-RTD baseline keeps only the amplitude/source-rate term.

## Configuration

- RTD model: `exponential`.
- Reactor-volume proxy: `1 L`.
- Accumulation model: `linear`.
- Amplitude source-rate exponent: `0.5`.

## Results

- Rows: 16.
- Spearman(RTD head, OH): 0.960.
- Spearman(no-RTD head, OH): 0.218.
- Same-amplitude pair count: 24.
- RTD strict ordering accuracy: 1.000.
- No-RTD strict ordering accuracy: 0.000.

## Metrics

| metric                                |     value |
|:--------------------------------------|----------:|
| rows                                  | 16        |
| spearman_rtd_head_vs_OH               |  0.959529 |
| spearman_no_rtd_head_vs_OH            |  0.218443 |
| spearman_residence_proxy_vs_OH        |  0.916246 |
| same_amplitude_pair_count             | 24        |
| observed_low_flow_higher_fraction     |  1        |
| rtd_same_amplitude_strict_accuracy    |  1        |
| no_rtd_same_amplitude_strict_accuracy |  0        |
| no_rtd_same_amplitude_tie_aware_score |  0.5      |

## Same-amplitude pair ordering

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

This completes the formal OH/TA flow head at the reduced-order/proxy level. It supports the required mechanism claim that continuous-flow OH/TA checks need residence-time information, while the manuscript should still state that Juretic Fig. 6 does not provide a calibrated point-level RTD.

# Figure 5 Observable Decomposition v1

## Inputs

- `data/virtual_worlds/population_prior_v1_2k/latent_state_decomposition.csv`

## Outputs

- `figures/draft/Fig5_observable_decomposition_v1.png`
- `figures/draft/Fig5_observable_decomposition_v1.pdf`
- panel CSV files in `results/figures/fig5_observable_decomposition_v1/`

## Main Global Fractions

| state_label   |         SL |       OH |     H2O2 |       KI |   SCL* |
|:--------------|-----------:|---------:|---------:|---------:|-------:|
| s0 low        | 0          | 0        | 0        | 0        |      0 |
| s1 interface  | 0          | 0.199932 | 0.27823  | 0.27866  |      1 |
| s2 radical    | 0          | 0.613603 | 0.554257 | 0.579643 |      0 |
| s3 SL         | 0.998397   | 0.186465 | 0.167513 | 0.141697 |      0 |
| s4 over-hot   | 0.00160253 | 0        | 0        | 0        |      0 |

## Population Fractions

| state                 | state_label   |   population_fraction |   population_contribution |
|:----------------------|:--------------|----------------------:|--------------------------:|
| s0_low_activity       | s0 low        |            0.615839   |               7.80897e+11 |
| s1_interfacial_ros    | s1 interface  |            0.142176   |               1.80282e+11 |
| s2_radical_producing  | s2 radical    |            0.130573   |               1.65569e+11 |
| s3_sl_active          | s3 SL         |            0.11024    |               1.39787e+11 |
| s4_over_hot_consuming | s4 over-hot   |            0.00117142 |               1.48539e+09 |

## Notes

- SL/OH/H2O2/KI use state contribution proxies from the virtual observable heads.
- `SCL*` is not a trained quantitative target. It is shown as a correlation-only interfacial response tied to `s1_interfacial_ros`.
- Enrichment is `log10(observable fraction / population fraction)` and highlights states that contribute disproportionately to an observable.

# Surrogate v1 OOD Evaluation

## Scope

This report evaluates the first `S_phi` regression baselines trained on `dataset_v1_100k_low_fidelity.csv`.

Failure rows are excluded from the regression loss and retained in metadata. A separate failure classifier has not yet been trained.

## Split Sizes

| split | total rows | valid regression rows | failure rows |
|---|---:|---:|---:|
| train | 67900 | 67779 | 121 |
| val | 14550 | 14531 | 19 |
| test | 14550 | 14524 | 26 |
| ood_frequency | 1500 | 1498 | 2 |
| ood_radius | 1500 | 1498 | 2 |

## Extended Baseline Comparison

Metrics are reported in target log10 space after inverse standardization.

| model | split | rows | mean log10 MAE | mean log10 RMSE | mean log10 R2 |
|---|---|---:|---:|---:|---:|
| MLP | val | 14531 | 1.2423 | 2.2711 | 0.9150 |
| MLP | test | 14524 | 1.2405 | 2.2634 | 0.9164 |
| MLP | ood_frequency | 1498 | 0.9443 | 1.8336 | 0.9207 |
| MLP | ood_radius | 1498 | 1.2079 | 1.9343 | 0.9086 |
| Target-weighted MLP | val | 14531 | 1.2120 | 2.2620 | 0.9141 |
| Target-weighted MLP | test | 14524 | 1.2028 | 2.2340 | 0.9173 |
| Target-weighted MLP | ood_frequency | 1498 | 0.8364 | 1.6602 | 0.9311 |
| Target-weighted MLP | ood_radius | 1498 | 1.1359 | 1.9409 | 0.8918 |
| MoE MLP | val | 14531 | 1.1863 | 2.2276 | 0.9168 |
| MoE MLP | test | 14524 | 1.1843 | 2.2164 | 0.9187 |
| MoE MLP | ood_frequency | 1498 | 0.8395 | 1.6587 | 0.9329 |
| MoE MLP | ood_radius | 1498 | 1.1189 | 1.9353 | 0.8716 |
| Target-weighted MoE MLP | val | 14531 | 1.1739 | 2.2367 | 0.9148 |
| Target-weighted MoE MLP | test | 14524 | 1.1743 | 2.2266 | 0.9168 |
| Target-weighted MoE MLP | ood_frequency | 1498 | 0.7515 | 1.6020 | 0.9304 |
| Target-weighted MoE MLP | ood_radius | 1498 | 1.0334 | 1.8813 | 0.8634 |
| Target+sample weighted MLP | val | 14531 | 1.3247 | 2.3745 | 0.9037 |
| Target+sample weighted MLP | test | 14524 | 1.3202 | 2.3656 | 0.9049 |
| Target+sample weighted MLP | ood_frequency | 1498 | 0.9734 | 1.8633 | 0.9119 |
| Target+sample weighted MLP | ood_radius | 1498 | 1.3681 | 2.1120 | 0.8781 |
| Fourier-feature MLP | val | 14531 | 1.4338 | 2.5678 | 0.8857 |
| Fourier-feature MLP | test | 14524 | 1.4466 | 2.5992 | 0.8831 |
| Fourier-feature MLP | ood_frequency | 1498 | 1.2175 | 2.1949 | 0.8904 |
| Fourier-feature MLP | ood_radius | 1498 | 1.4905 | 2.3698 | 0.8415 |

The plain-loss MoE MLP is the current best balanced candidate for in-domain test R2 and mean MAE. It improves every test target by MAE relative to the plain MLP baseline, including `Phi_SL_low` and `Phi_collapse_work_low`.

The target-weighted MoE MLP gives the lowest mean MAE and the strongest SL / collapse-work improvements, especially in frequency-OOD and radius-OOD MAE. Its radius-OOD mean R2 is lower, mainly because `Rmax_over_R0` is degraded in the radius holdout. The target+sample weighted MLP is not recommended: the strong sample weighting degraded all evaluated splits.

## MoE Gate Usage

The plain-loss MoE did not collapse to a single expert. Hard expert usage on the test split was:

| expert | hard fraction |
|---|---:|
| 0 | 0.4466 |
| 1 | 0.1567 |
| 2 | 0.1625 |
| 3 | 0.2342 |

OOD splits shift toward experts 2 and 3, indicating that the gate responds to held-out frequency/radius regimes.

## Plain MLP Target-Level Notes

Worst validation targets by log10 MAE:

| target | log10 MAE | log10 RMSE | log10 R2 |
|---|---:|---:|---:|
| `Phi_collapse_work_low` | 7.1108 | 14.6639 | 0.8410 |
| `Phi_SL_low` | 4.1308 | 7.3741 | 0.8796 |
| `Phi_H2O2_recomb_low` | 2.6084 | 4.2407 | 0.9043 |
| `Phi_OH_low` | 1.2656 | 2.0675 | 0.9053 |
| `Phi_H2O2_bubble_low` | 0.9773 | 1.5825 | 0.9111 |
| `Phi_H2O2_low` | 0.9765 | 1.5818 | 0.9112 |

Best validation targets by log10 R2:

| target | log10 MAE | log10 RMSE | log10 R2 |
|---|---:|---:|---:|
| `Phi_consume_low` | 0.1459 | 0.2598 | 0.9879 |
| `Phi_red_low` | 0.1463 | 0.2600 | 0.9879 |
| `E_abs_proxy_J` | 0.1491 | 0.2939 | 0.9807 |
| `Rmax_over_R0` | 0.0425 | 0.0899 | 0.9792 |
| `Phi_interface_low` | 0.4175 | 0.6832 | 0.9471 |
| `max_wall_velocity_m_s` | 0.1761 | 0.2435 | 0.9377 |

## Conclusion

Use `surrogate_v1_moe_mlp_baseline` as the current balanced candidate checkpoint. Use `surrogate_v1_moe_mlp_target_weighted` when the priority is lowest MAE for SL / collapse-work proxies. Keep `surrogate_v1_mlp_baseline` as a conservative fallback because it has better radius-OOD mean R2 for mechanical outputs.

Before freezing the production `S_phi`, the next useful step is either a small failure classifier or a two-checkpoint policy for LABP integration: balanced MoE for mechanical/state features and target-weighted MoE for chemical/light proxy sensitivity checks.

## Failure-Risk Model

A separate failure-risk model was trained after the surrogate regressors. The recommended checkpoint is:

```text
models/single_bubble_surrogate/surrogate_v1_failure_risk_hgb.joblib
```

It should be used as a soft risk-ranking signal, not as a hard rejection gate. Test ROC-AUC is `0.7977`, but test average precision is only `0.0063` because the solver failure rate is about `0.17%`. See `results/surrogate/failure_classifier_eval.md` for details.

# LABP v1 vs v2 Comparison

## 做了什么

- 新增 `scripts/compare_labp_v1_v2.py`。
- 对比 `labp_closure_v1_radius` 与 `labp_closure_v2_formal`。
- 生成 v1/v2 对比表和 6-panel 诊断图。

## 输出

- `results/labp/v1_v2_comparison/model_metric_comparison.csv`
- `results/labp/v1_v2_comparison/observable_error_comparison.csv`
- `results/labp/v1_v2_comparison/latent_metric_comparison.csv`
- `results/labp/v1_v2_comparison/oh_ki_dynamic_range_comparison.csv`
- `results/labp/v1_v2_comparison/paired_observable_log10_shift.csv`
- `results/labp/v1_v2_comparison/paired_observable_log10_shift_summary.csv`
- `results/labp/v1_v2_comparison/residual_correction_shift_summary.csv`
- `results/labp/v1_v2_comparison/state_prior_to_corrected_shift_summary.csv`
- `results/labp/v1_v2_comparison/summary.md`
- `figures/draft/labp_v1_v2_comparison.png`
- `figures/draft/labp_v1_v2_comparison.pdf`

## 关键结果

| item | v1 radius low-fidelity | v2 formal corrected |
|---|---:|---:|
| test observable log10 MAE mean | 0.533 | 2.699 |
| test observable log10 RMSE mean | 1.163 | 4.557 |
| test observable R2 mean | 0.932 | 0.898 |
| test state-fraction MAE mean | 0.00745 | 0.00646 |
| test radius-state MAE mean | 0.00149 | 0.00184 |

Observable-level test log10 MAE:

| observable | v1 | v2 |
|---|---:|---:|
| SL | 0.589 | 0.753 |
| OH | 0.282 | 4.183 |
| H2O2 | 0.524 | 0.695 |
| KI | 0.738 | 5.164 |

OH/KI robust dynamic range (`q95-q05` in log10 units):

| observable | v1 | v2 |
|---|---:|---:|
| OH | 11.36 | 76.30 |
| KI | 11.12 | 94.19 |

Residual correction weighted shift:

| target | median Delta log10 | q10 | q90 |
|---|---:|---:|---:|
| OH | -65.57 | -77.22 | -40.31 |
| H2O2 | -68.02 | -76.81 | -51.44 |

Paired observable shift `log10(v2)-log10(v1)`:

| observable | median shift |
|---|---:|
| SL | 0.021 |
| OH | -12.842 |
| H2O2 | -17.639 |
| KI | -14.964 |

## 结论

v2 的 latent prediction 质量仍然稳定，但 corrected residual model 显著扩大 OH/KI 的目标动态范围，并把 OH/H2O2/KI 整体向低数量级移动。因此 v2 不应替代 v1/radius closure 作为主预测模型；更合适的定位是 high-fidelity residual-correction sensitivity / stress test，用来说明化学机制不确定性会显著影响净氧化 observables。

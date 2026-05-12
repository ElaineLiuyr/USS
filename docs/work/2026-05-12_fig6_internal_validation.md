# Figure 6 Internal Validation and Ablation Draft

## 做了什么

- 整理已有内部验证与消融结果，生成 Figure 6 草图。
- 图中合并展示：
  - LABP / radius-binned LABP / direct MLP / best tree baseline / single-scalar / representative single-bubble 的 observable 预测误差；
  - 多 observable correlation matrix recovery；
  - latent state 与 radius-state reconstruction error；
  - no-shielding、fixed-distribution、no-energy 和 threshold gate 对 observables 的影响；
  - high attenuation / high pressure 下 no-shielding 的系统性偏移；
  - full / no-shielding / fixed-distribution 的 radius-frequency response slope。
  - budget-active worlds 中 no-energy 的 observable shift；
  - threshold-active worlds 中 threshold gate 的 observable shift；
  - no-shielding / fixed-distribution / no-energy / threshold gate 对 state fraction 与 radius-state fraction 的影响。

## 主要交付物

- 图 PNG：`figures/draft/Fig6_internal_validation_ablation_v3.png`
- 图 PDF：`figures/draft/Fig6_internal_validation_ablation_v3.pdf`
- 绘图脚本：`scripts/plot_fig6_internal_validation.py`
- panel 数据：`results/figures/fig6_internal_validation_ablation_v3/`
- 内部验证总表：`results/figures/fig6_internal_validation_ablation_v3/internal_validation_summary_table.md`
- caption 草稿：`results/figures/fig6_internal_validation_ablation_v3/caption_and_notes.md`

## 图中关键数值

| item | value |
|---|---:|
| radius-binned LABP observable log10 MAE | 0.533 |
| best tree/Pi baseline observable log10 MAE | 0.707 |
| single-scalar observable log10 MAE | 1.381 |
| representative single-bubble observable log10 MAE | 3.660 |
| radius-binned LABP radius-state MAE | 0.00149 |
| full radius-frequency slope | -0.519 |
| fixed-distribution radius-frequency slope | 0.010 |
| fixed-distribution radius-state MAE vs full | 0.0177 |
| energy cap active fraction | 0.192 |
| no-energy active median log10 shift, SL/OH/H2O2/KI | 0.623 / 0.623 / 0.549 / 0.054 |
| no-energy state-fraction MAE | 4.94e-18 |
| threshold-active fraction | 0.990 |
| threshold-active median log10 shift, SL/OH/H2O2/KI | -0.449 / -0.102 / -0.022 / -0.004 |
| threshold state-fraction MAE | 0.049 |
| threshold radius-state MAE | 0.0041 |

## 判断

这张图已经可以支撑内部验证主线：

- direct no-states MLP 的 observable 误差接近 LABP，但不能输出 latent state decomposition；
- single-scalar activity 明显弱，说明多个声化学 observable 不能被一个活性标量充分表示；
- fixed-distribution 明显破坏半径-频率响应，证明动态半径分布必要；
- no-shielding 在高 attenuation/high pressure 条件下系统性抬高 observable，说明 shielding 在高功率/高气泡密度区间不是可有可无的项。
- no-energy 在 budget-active worlds 中系统性抬高 SL/OH/H2O2，但 state-fraction 和 radius-state fraction 几乎不变，说明当前 v1 energy budget 是 magnitude constraint，不是 state-composition 机制。
- threshold gate 在 threshold-active worlds 中压低 SL/OH/H2O2/KI，并显著改变 state fraction 与 radius-state fraction，说明它是 latent state composition constraint。

## 下一步

- Figure 6 v3 结果已写入 manuscript 内部验证结果段。
- 后续可整理 Supplementary sensitivity tables，或开始全文投稿版压缩。

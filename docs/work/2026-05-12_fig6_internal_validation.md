# Figure 6 Internal Validation and Ablation Draft

## 做了什么

- 整理已有内部验证与消融结果，生成 Figure 6 草图。
- 图中合并展示：
  - LABP / radius-binned LABP / no-states / single-scalar 的 observable 预测误差；
  - 多 observable correlation matrix recovery；
  - latent state 与 radius-state reconstruction error；
  - no-shielding 和 fixed-distribution 对 observables 的影响；
  - high attenuation / high pressure 下 no-shielding 的系统性偏移；
  - full / no-shielding / fixed-distribution 的 radius-frequency response slope。

## 主要交付物

- 图 PNG：`figures/draft/Fig6_internal_validation_ablation_v1.png`
- 图 PDF：`figures/draft/Fig6_internal_validation_ablation_v1.pdf`
- 绘图脚本：`scripts/plot_fig6_internal_validation.py`
- panel 数据：`results/figures/fig6_internal_validation_ablation_v1/`
- caption 草稿：`results/figures/fig6_internal_validation_ablation_v1/caption_and_notes.md`

## 图中关键数值

| item | value |
|---|---:|
| radius-binned LABP observable log10 MAE | 0.533 |
| single-scalar observable log10 MAE | 1.381 |
| radius-binned LABP radius-state MAE | 0.00149 |
| full radius-frequency slope | -0.519 |
| fixed-distribution radius-frequency slope | 0.010 |
| fixed-distribution radius-state MAE vs full | 0.0177 |

## 判断

这张图已经可以支撑内部验证主线：

- direct no-states MLP 的 observable 误差接近 LABP，但不能输出 latent state decomposition；
- single-scalar activity 明显弱，说明多个声化学 observable 不能被一个活性标量充分表示；
- fixed-distribution 明显破坏半径-频率响应，证明动态半径分布必要；
- no-shielding 在高 attenuation/high pressure 条件下系统性抬高 observable，说明 shielding 在高功率/高气泡密度区间不是可有可无的项。

## 下一步

- 对 Figure 6 做版式精修，减少文字密度。
- 开始外部文献 model checking，优先 Kanthale normalized SL/H2O2 与 RSC correlation matrix。

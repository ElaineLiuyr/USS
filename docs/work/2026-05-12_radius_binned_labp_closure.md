# Radius-Binned LABP Closure

## 做了什么

- 在 `population_prior_v1_2k` virtual-world 生成流程中加入 `radius_state_decomposition.csv`。
- 每个 world 输出 12 个半径区间 × 5 个状态的 population fractions，用作 `n(R0,s)` 的离散近似。
- 准备了 `labp_closure_v1_radius` 数据集，包含：
  - 4 个 observable log targets；
  - 5 个 integrated state fractions；
  - 60 个 radius-binned state fractions。
- 实现并训练 `state_resolved_radius` closure，共享 trunk，同时预测 observables、integrated state decomposition 和 radius-binned latent distribution。
- 生成 Fig4-style 半径分箱 latent population 图。

## 主要交付物

- virtual-world 半径分箱数据：`data/virtual_worlds/population_prior_v1_2k/radius_state_decomposition.csv`
- 配置：`configs/labp_closure_v1_radius.yaml`
- 数据集：`data/virtual_worlds/labp_closure_v1_radius/`
- checkpoint：`models/labp_closure/labp_closure_v1_radius.pt`
- 结果：`results/labp/labp_closure_v1_radius/`
- Fig4 草图：`figures/draft/Fig4_radius_binned_latent_population_v1.png`
- 绘图脚本：`scripts/plot_labp_radius_state_predictions.py`

## 关键结果

Test split:

| metric | value |
|---|---:|
| observable log10 MAE mean | 0.533 |
| observable R2 mean | 0.932 |
| integrated state-fraction MAE mean | 0.00745 |
| integrated state KL mean | 0.00223 |
| radius-state fraction MAE mean | 0.00149 |
| radius-state KL mean | 0.00911 |

Test observable metrics:

| observable | log10 MAE | R2 log10 |
|---|---:|---:|
| `Y_SL` | 0.589 | 0.976 |
| `Y_OH` | 0.282 | 0.980 |
| `Y_H2O2` | 0.524 | 0.907 |
| `Y_KI` | 0.738 | 0.864 |

## 判断

加入 radius-binned latent supervision 后，模型不仅可以预测积分状态占比，还能学习半径-状态二维分布。这一步比上一版 integrated state closure 更接近论文中需要展示的 `n(R0,s)`，但仍不是完整空间分辨的 `n(x,R0,s)`。

## 下一步

- 基于 `radius_state_condition_summary.csv` 整理正式 Fig4。
- 做 fixed-distribution / no-shielding 消融，检验动态气泡半径分布和 shielding 是否必要。
- 后续再加入空间分辨输出 `n(x,R0,s)`，如果需要支撑 spatio-temporal distribution 主张。

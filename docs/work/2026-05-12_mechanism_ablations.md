# No-Shielding and Fixed-Distribution Mechanism Ablations

## 做了什么

- 在 virtual-world 生成器中加入两个机制消融开关：
  - `disable_shielding`: 关闭 mean-field attenuation，使 `P_a^eff = P_a^nominal`。
  - `fixed_distribution`: 固定气泡半径分布和空间分布，不再随频率、声压或声场形状动态变化。
- 使用与 `population_prior_v1_2k` 相同的 seed、反应器、频率、声压和 nuisance 采样，分别生成：
  - `population_prior_v1_no_shielding`
  - `population_prior_v1_fixed_distribution`
- 将两个消融与 full v1 按 `world_id` 对齐，比较宏观 observable、状态占比、radius-state 分布、相关矩阵和压力趋势。

## 主要交付物

- no-shielding 配置：`configs/population_prior_v1_no_shielding.yaml`
- fixed-distribution 配置：`configs/population_prior_v1_fixed_distribution.yaml`
- no-shielding 数据：`data/virtual_worlds/population_prior_v1_no_shielding/`
- fixed-distribution 数据：`data/virtual_worlds/population_prior_v1_fixed_distribution/`
- 分析脚本：`scripts/analyze_mechanism_ablations.py`
- 汇总结果：`results/ablations/mechanism_v1/summary.md`
- 压力趋势图：`figures/draft/mechanism_ablation_pressure_trends_v1.png`
- 半径响应图：`figures/draft/mechanism_ablation_radius_response_v1.png`

## 关键结果

Paired macro metrics against full v1:

| ablation | SL log10 MAE | OH log10 MAE | H2O2 log10 MAE | KI log10 MAE |
|---|---:|---:|---:|---:|
| no-shielding | 2.075 | 0.863 | 0.978 | 0.797 |
| fixed-distribution | 0.939 | 0.796 | 0.698 | 0.412 |

No-shielding 在高 attenuation/high pressure 子集上影响更明显：

| attenuation min | rows | SL median shift | OH median shift | H2O2 median shift | KI median shift |
|---:|---:|---:|---:|---:|---:|
| 0.50 | 478 | 0.206 | 0.204 | 0.203 | 0.185 |
| 1.00 | 234 | 0.295 | 0.262 | 0.258 | 0.244 |
| 1.25 | 105 | 0.365 | 0.306 | 0.284 | 0.277 |

Fixed-distribution 的半径响应基本消失：

| model | median radius-frequency slope |
|---|---:|
| full | -0.519 |
| no-shielding | -0.518 |
| fixed-distribution | 0.010 |

State/radius-state differences against full v1:

| ablation | state-fraction MAE | radius-state MAE |
|---|---:|---:|
| no-shielding | 0.0249 | 0.00239 |
| fixed-distribution | 0.0701 | 0.01767 |

## 判断

fixed-distribution 消融给出了强证据：固定气泡群分布无法保持 full LABP 的频率响应，`log R` 对 `log f` 的斜率从约 `-0.52` 变成接近 `0`。这直接支持“动态气泡半径分布不是装饰模块”。

no-shielding 的全局中位数效应较温和，因为数据中包含很多低 attenuation worlds；但在高 attenuation 且高 pressure 子集上，关闭 shielding 会系统性提高 observables，OH/H2O2/KI 的 median log10 shift 约为 `0.24-0.31`，SL 的误差更大。这支持 shielding 至少在高气泡密度/高功率条件下是必要模块。

## 下一步

- 把这两个消融整理进内部验证 Figure 6。
- 后续可增加更强 shielding regime 的 targeted prior worlds，以更清晰展示高功率 plateau 或趋势反转。

# State Prior v2

## 目的

上一轮 over-hot focused preview 证明采样已经能产生 `Tmax >= 5500 K` 样本，但默认 `s4_over_hot_consuming` 得分仍被 `s3_sl_active` 压住。本轮把 `s4` 得分参数化，运行 state-prior sensitivity v2，并选择一个保守的 `state_prior_v2` 默认设置。

## 代码变更

| 文件 | 变更 |
|---|---|
| `src/models/state_prior.py` | `StatePriorParams` 增加 `s4` score 权重、`s4` boost、`s3/s2` over-hot penalty 参数 |
| `scripts/analyze_state_prior_sensitivity.py` | 增加 `s4_boost`、`s3_penalty`、`s2_penalty` 网格搜索 |
| `scripts/rescore_state_priors.py` | 新增脚本，可对已有 low-fidelity 表重算 `pi_phys` |
| `docs/state_definitions.md` | 记录 `state_prior_v2` 的 provisional 设置 |

## 选择的 v2 参数

| 参数 | 值 |
|---|---:|
| `over_hot_T_mid_K` | 5000 K |
| `over_hot_T_width_K` | 500 K |
| `over_hot_score_boost` | 2.0 |
| `sl_over_hot_penalty_weight` | 0.0 |
| `radical_over_hot_penalty_weight` | 0.0 |

选择理由：这是能产生少量高温 `s4` dominant、同时不产生低温 `s4` 误判的最小干预之一。没有使用 `s3/s2` penalty，避免人为压低 SL-active 或 radical-producing 状态。

## Sensitivity v2 结果

输出目录：

`results/states/state_sensitivity_overhot_focused_v2/`

候选参数中，`mid_5000_width_500_boost_2_s3pen_0_s2pen_0` 的结果：

| 指标 | 结果 |
|---|---:|
| valid rows | 4975 |
| `s4` dominant | 4 |
| min `Tmax` among `s4` | 5361.59 K |
| `s4` with `Tmax < 5000 K` | 0 |
| max `p(s4)` | 0.7251 |

## 三个 preview 上的重打分检查

使用 `state_prior_v2` 重新打分，但不覆盖原始数据。

| 数据集 | valid rows | max `Tmax` | `Tmax >= 5000 K` | `s4` dominant | `s4` with `Tmax < 5000 K` |
|---|---:|---:|---:|---:|---:|
| broad 5k preview | 4989 | 5114.46 K | 3 | 0 | 0 |
| targeted 10k preview | 9982 | 5367.70 K | 5 | 1 | 0 |
| overhot-focused 5k preview | 4975 | 5672.09 K | 11 | 4 | 0 |

重打分输出：

| 数据集 | 输出 |
|---|---|
| broad 5k | `data/single_bubble/dataset_v1_low_fidelity_preview_5k_states_v2.csv` |
| targeted 10k | `data/single_bubble/dataset_v1_targeted_low_fidelity_preview_10k_states_v2.csv` |
| overhot-focused 5k | `data/single_bubble/dataset_v1_overhot_focused_low_fidelity_preview_5k_states_v2.csv` |

## 判断

`state_prior_v2` 可以作为后续 low-fidelity dataset generation 的默认状态先验。它不会在宽参数 preview 中制造 `s4`，但会在 targeted high-temperature region 中产生少量可解释的 over-hot edge states。

这个选择仍是 low-fidelity 阶段的 provisional prior。等 reduced-chemistry sensitivity 或 residual correction 可用后，应重新检查 `s4` 与净 OH/H2O2 消耗之间的对应关系。

# Over-Hot Focused Preview and State-Prior Sensitivity

## 目的

在 10k targeted preview 中，`s4_over_hot_consuming` 仍未成为 dominant state，但最高 `Tmax` 已接近 5500 K。本轮继续做一个更窄的 over-hot focused preview，并检查 `s4` 未出现是否仍是采样问题，还是状态先验打分问题。

## 新增产物

| 文件 | 内容 |
|---|---|
| `configs/single_bubble_dataset_v1_overhot_focused_5k.yaml` | over-hot focused 5k 配置 |
| `data/single_bubble/dataset_v1_overhot_focused_sampling_preview_5k.csv` | over-hot focused 采样表 |
| `data/single_bubble/dataset_v1_overhot_focused_low_fidelity_preview_5k.csv` | over-hot focused low-fidelity 输出 |
| `results/single_bubble/dataset_v1_overhot_focused_preview_summary.csv` | 运行摘要 |
| `results/single_bubble/dataset_v1_overhot_focused_preview_coverage/` | 覆盖检查结果 |
| `figures/draft/dataset_v1_overhot_focused_preview_coverage.png` | 覆盖诊断图 |
| `scripts/analyze_state_prior_sensitivity.py` | 状态先验敏感性脚本 |
| `results/states/state_sensitivity_overhot_focused/` | `s4` gate 参数敏感性输出 |

## 采样设计

| stratum | count | f | Pa | R0 |
|---|---:|---:|---:|---:|
| `overhot_focused_lhs` | 2500 | 80-140 kHz | 0.40-0.95 MPa | 14-26 um |
| `overhot_focused_resonance` | 1500 | 80-140 kHz | 0.35-0.95 MPa | `0.45-0.85 * R_res`, clipped to 14-30 um |
| `overhot_hotspot_refine` | 1000 | 95-125 kHz | 0.42-0.85 MPa | 15.5-23.5 um |

## 运行结果

| 指标 | 结果 |
|---|---:|
| rows | 5000 |
| valid rows | 4975 |
| failures | 25 |
| failure_fraction | 0.0050 |
| elapsed_s | 11.514 |
| rows_per_s | 434.25 |

25 个 failure 均已保留，原因主要是强塌陷区的 `solver_exception:OverflowError`。

## 覆盖结果

| 指标 | 结果 |
|---|---:|
| max `Tmax_K` | 5672.09 K |
| p99 `Tmax_K` | 3698.11 K |
| `Tmax >= 5000 K` | 11 |
| `Tmax >= 5500 K` | 1 |
| max `p(s4)` | 0.0395 |
| `p(s4) >= 0.01` | 13 |
| `p(s4) >= 0.05` | 0 |
| `s4` dominant | 0 |

Dominant state 分布：

| state | count | fraction |
|---|---:|---:|
| `s0_low_activity` | 2473 | 0.4971 |
| `s2_radical_producing` | 41 | 0.0082 |
| `s3_sl_active` | 2461 | 0.4947 |
| `s4_over_hot_consuming` | 0 | 0.0000 |

最高温样本：

| sample | stratum | f | Pa | R0 | Tmax | p(s4) | dominant |
|---:|---|---:|---:|---:|---:|---:|---|
| 4745 | `overhot_hotspot_refine` | 104.4 kHz | 0.564 MPa | 20.9 um | 5672.1 K | 0.0380 | s3 |
| 1369 | `overhot_focused_lhs` | 96.8 kHz | 0.692 MPa | 24.1 um | 5456.0 K | 0.0395 | s3 |
| 2636 | `overhot_focused_resonance` | 107.7 kHz | 0.645 MPa | 23.8 um | 5402.4 K | 0.0322 | s3 |

## 状态先验敏感性

只改变 `StatePriorParams(over_hot_T_mid_K, over_hot_T_width_K)`，不改变 ODE 数据，也不改 hard-coded score 权重。

测试范围：

* `over_hot_T_mid_K`: 4800, 5000, 5200, 5500 K
* `over_hot_T_width_K`: 500, 800, 1200 K

结果：

| best case | max `p(s4)` | `p(s4)>=0.05` | `p(s4)>=0.20` | `s4` dominant |
|---|---:|---:|---:|---:|
| `mid_4800_width_500` | 0.3623 | 11 | 4 | 0 |
| `mid_5000_width_500` | 0.2413 | 8 | 2 | 0 |
| current-like `mid_5500_width_1200` | 0.0395 | 0 | 0 | 0 |

即使把 over-hot gate 放宽到 4800 K / 500 K，`s4` 也没有成为 dominant state。这说明当前问题不再只是温度阈值，而是 `s4` score 相对 `s3` score 太弱，尤其是当前 low-fidelity `Phi_red/Phi_consume` proxy 不足以压过 SL-active score。

进一步的 score margin 诊断显示：

| subset | min `max_other_score - s4_score` |
|---|---:|
| all valid rows | 2.059 |
| `Tmax >= 5000 K` | 2.059 |
| `Tmax >= 5500 K` | 2.062 |
| `p(s4) >= 0.01` | 2.059 |

因此，在当前 score 公式下，最高温样本仍需要约 2 个 score units 的额外 `s4` 支持才能变成 dominant。

## 判断

1. over-hot focused sampling 有效地找到了超过 5500 K 的样本，证明采样方向是对的。
2. `s4` 未出现已经不再是纯采样问题；当前 `pi_phys` 对 over-hot consuming 的定义过于保守。
3. 不建议直接用降低温度阈值来制造 `s4` dominant，因为 gate sensitivity 显示只调温度中心/宽度仍不能解决 dominance。
4. 更合理的下一步是重构 `s4` score：让高温 gate、red/consume proxy、OH/H2O2 净产率下降共同定义 over-hot，而不是主要依赖当前弱 red proxy。
5. 在 reduced-chemistry sensitivity 前，`s4` 可以先作为 soft edge state 使用，不强制要求大量 dominant 样本。

## 下一步建议

建议先修改 `state_prior.py` 为参数化 score 权重，新增 `s4_gain` 或增强 `over_hot_gate * red_rank` 项，并跑 `state_prior_sensitivity_v2`。通过敏感性检查后，再决定正式 10^5 数据集中是否需要强制 over-hot dominant 覆盖。

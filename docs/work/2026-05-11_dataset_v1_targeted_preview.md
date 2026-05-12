# Dataset v1 Targeted 10k Preview

## 目的

在 5k preview 发现 `s2_radical_producing` dominant 偏少、`s4_over_hot_consuming` 未出现后，本轮先运行一个 10k targeted preview，用来检查 targeted sampling 是否能改善状态覆盖。

## 新增或更新

| 文件 | 作用 |
|---|---|
| `configs/single_bubble_dataset_v1_targeted_10k.yaml` | 10k targeted preview 配置 |
| `src/single_bubble/dataset_sampling.py` | 增加 `sampling_type` 支持，避免新 stratum 必须硬编码 |
| `data/single_bubble/dataset_v1_targeted_sampling_preview_10k.csv` | targeted 采样表 |
| `data/single_bubble/dataset_v1_targeted_low_fidelity_preview_10k.csv` | targeted low-fidelity 输出 |
| `results/single_bubble/dataset_v1_targeted_preview_summary.csv` | targeted 运行摘要 |
| `results/single_bubble/dataset_v1_targeted_preview_coverage/` | targeted 覆盖分析 |
| `figures/draft/dataset_v1_targeted_preview_coverage.png` | targeted 覆盖诊断图 |

## Targeted 采样设计

| stratum | count | 目的 |
|---|---:|---|
| `radical_window_targeted` | 5000 | 增加 `s2` radical-producing 软候选和 dominant 覆盖 |
| `overhot_edge_targeted` | 3000 | 在低中频、大半径、高声压区域寻找 over-hot 边缘 |
| `overhot_resonance_targeted` | 2000 | 围绕 Minnaert 近似半径加密低中频 over-hot 候选 |

参数范围：

| stratum | f | Pa | R0 |
|---|---:|---:|---:|
| `radical_window_targeted` | 250 kHz-1.8 MHz | 0.18-0.85 MPa | 1.5-15 um |
| `overhot_edge_targeted` | 50-400 kHz | 0.20-0.95 MPa | 5-30 um |
| `overhot_resonance_targeted` | 50-400 kHz | 0.20-0.95 MPa | `0.25-1.2 * R_res`, clipped to 5-30 um |

## 运行结果

CPU SciPy 并发设置与 5k preview 相同：

| 参数 | 值 |
|---|---:|
| workers | 12 |
| cycles | 4 |
| points_per_cycle | 60 |
| cycles_to_analyze | 3 |
| chunk_size | 6 |

运行摘要：

| 指标 | 结果 |
|---|---:|
| rows | 10000 |
| failures | 18 |
| failure_fraction | 0.0018 |
| elapsed_s | 24.952 |
| rows_per_s | 400.77 |

18 个 failure 均为：

`solver_exception:OverflowError`

运行时出现若干 `RuntimeWarning`，主要来自极端塌陷或数值异常区域；这些样本已通过 failure 机制记录，没有静默删除。

## 状态覆盖结果

Dominant state 分布：

| state | 5k preview count | 10k targeted count | 10k targeted fraction |
|---|---:|---:|---:|
| `s0_low_activity` | 3405 | 6515 | 0.6527 |
| `s1_interfacial_ros` | 962 | 837 | 0.0839 |
| `s2_radical_producing` | 54 | 284 | 0.0285 |
| `s3_sl_active` | 568 | 2346 | 0.2350 |
| `s4_over_hot_consuming` | 0 | 0 | 0.0000 |

`s2` 软概率覆盖明显改善：

| 条件 | 5k preview | 10k targeted |
|---|---:|---:|
| `p(s2) >= 0.10` | 2389 | 5865 |
| `p(s2) >= 0.20` | 856 | 3463 |
| `p(s2) >= 0.30` | 419 | 1596 |
| `s2` dominant | 54 | 284 |

`s4` 覆盖仍不足：

| 条件 | 5k preview | 10k targeted |
|---|---:|---:|
| max `Tmax_K` | 5114.46 K | 5367.70 K |
| `Tmax >= 5000 K` | 3 | 5 |
| `Tmax >= 5500 K` | 0 | 0 |
| max `p(s4)` | 0.0177 | 0.0275 |
| `p(s4) >= 0.05` | 0 | 0 |
| `s4` dominant | 0 | 0 |

最高 `p(s4)` 样本为：

| sample | stratum | f | Pa | R0 | Tmax | p(s4) | dominant |
|---:|---|---:|---:|---:|---:|---:|---|
| 9893 | `overhot_resonance_targeted` | 116.3 kHz | 0.463 MPa | 17.0 um | 5367.7 K | 0.0275 | s3 |
| 5651 | `overhot_edge_targeted` | 103.5 kHz | 0.781 MPa | 22.9 um | 5255.6 K | 0.0253 | s3 |
| 6671 | `overhot_edge_targeted` | 99.4 kHz | 0.506 MPa | 21.6 um | 5140.9 K | 0.0208 | s3 |

## 判断

1. `radical_window_targeted` 有效。`s2` dominant 从 54 提升到 284，`p(s2)>=0.3` 从 419 提升到 1596。
2. `overhot_edge_targeted` 和 `overhot_resonance_targeted` 方向有效但还不够。最高温从 5114 K 提高到 5368 K，接近但仍未达到当前 `s4` gate 的 5500 K 中心。
3. 当前不应直接降低 `s4` 阈值。因为 targeted sampling 已经把最高温推近阈值，下一步应先更精细地在 100-130 kHz、15-25 um、0.45-0.85 MPa 附近加密。
4. 10^5 正式数据前，建议增加一个小规模 `overhot_focused` 采样或把正式采样中的 overhot 分层改为更窄的边界搜索，而不是继续扩大宽泛 overhot 范围。

## 下一步建议

正式 10^5 数据集可以采用：

* 保留 `radical_window_targeted`；
* 保留 `overhot_edge_targeted`，但减少宽泛 LHS 比例；
* 新增 `overhot_focused`：`f=80-140 kHz`, `Pa=0.40-0.90 MPa`, `R0=14-26 um`；
* 对 `Tmax > 5200 K` 或 `p(s4)>0.02` 的候选区做二次加密；
* 继续保留 failure 样本，不静默删除。

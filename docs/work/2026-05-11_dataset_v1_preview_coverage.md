# Dataset v1 Preview Coverage Check

## 目的

检查 `dataset_v1` 5k preview 的覆盖质量，重点判断：

1. `s2_radical_producing` dominant 样本偏少是否来自采样不足或状态竞争；
2. `s4_over_hot_consuming` 未出现是否来自采样不足或状态判据过严。

## 产物

| 文件 | 内容 |
|---|---|
| `scripts/analyze_dataset_v1_preview_coverage.py` | 可复用覆盖检查脚本 |
| `results/single_bubble/dataset_v1_preview_coverage/overall_summary.csv` | 总体覆盖摘要 |
| `results/single_bubble/dataset_v1_preview_coverage/dominant_state_counts.csv` | dominant state 计数 |
| `results/single_bubble/dataset_v1_preview_coverage/soft_probability_coverage.csv` | 各状态软概率阈值覆盖 |
| `results/single_bubble/dataset_v1_preview_coverage/candidate_region_counts.csv` | `s2/s4` 候选区域计数 |
| `results/single_bubble/dataset_v1_preview_coverage/top_s2_probability_rows.csv` | `p(s2)` 最高样本 |
| `results/single_bubble/dataset_v1_preview_coverage/top_s4_probability_rows.csv` | `p(s4)` 最高样本 |
| `results/single_bubble/dataset_v1_preview_coverage/top_s2_score_diagnostics.csv` | `s2` score 竞争诊断 |
| `results/single_bubble/dataset_v1_preview_coverage/top_s4_score_diagnostics.csv` | `s4` score 竞争诊断 |
| `figures/draft/dataset_v1_preview_coverage.png` | 状态覆盖诊断图 |

## 总体结果

| 指标 | 结果 |
|---|---:|
| rows | 5000 |
| valid rows | 4989 |
| failure rows | 11 |
| failure fraction | 0.0022 |
| max `Tmax_K` | 5114.46 K |
| p99 `Tmax_K` | 2600.59 K |
| max `Rmax_over_R0` | 3525.36 |
| max `p(s2)` | 0.3837 |
| max `p(s4)` | 0.0177 |

Dominant state 分布：

| state | count | fraction |
|---|---:|---:|
| `s0_low_activity` | 3405 | 0.6825 |
| `s1_interfacial_ros` | 962 | 0.1928 |
| `s3_sl_active` | 568 | 0.1139 |
| `s2_radical_producing` | 54 | 0.0108 |
| `s4_over_hot_consuming` | 0 | 0.0000 |

## `s2` 偏少的原因

`s2` dominant 只有 54 条，但这不等于 radical-producing 区域完全没覆盖。软概率覆盖显示：

| 条件 | count | fraction |
|---|---:|---:|
| `p(s2) >= 0.10` | 2389 | 0.4789 |
| `p(s2) >= 0.20` | 856 | 0.1716 |
| `p(s2) >= 0.30` | 419 | 0.0840 |
| `p(s2) >= 0.50` | 0 | 0.0000 |

这说明当前 preview 已包含不少 radical-producing 软候选，但 `s2` 很少成为最大概率状态。主要原因是 `s2` 与 `s3` 在同一批中等到强塌陷样本上竞争，很多 `p(s2)` 最高的样本同时有接近或更高的 `p(s3)`。

典型最高 `p(s2)` 样本：

| sample | stratum | f | Pa | R0 | Tmax | p(s2) | p(s3) | dominant |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 3892 | threshold_boundary | 584.7 kHz | 0.251 MPa | 3.73 um | 3459.9 K | 0.3837 | 0.3881 | s3 |
| 3094 | phase_map_dense | 500.0 kHz | 0.363 MPa | 5.65 um | 3043.0 K | 0.3727 | 0.3898 | s3 |
| 3857 | threshold_boundary | 864.2 kHz | 0.384 MPa | 3.13 um | 2630.0 K | 0.3676 | 0.3325 | s2 |

`s2` dominant 样本的主要参数区间大致为：

| 特征 | q10 | q50 | q90 |
|---|---:|---:|---:|
| `frequency_Hz` | 365.5 kHz | 568.6 kHz | 1.52 MHz |
| `pressure_amplitude_Pa` | 0.199 MPa | 0.471 MPa | 0.780 MPa |
| `R0_m` | 2.19 um | 4.24 um | 13.0 um |
| `Tmax_K` | 1479 K | 1962 K | 2667 K |
| `Rmax_over_R0` | 2.90 | 3.53 | 4.35 |

结论：`s2` 的物理区域已被软覆盖，但 dominant 覆盖不足。正式数据集不应只依赖自然采样，应该增加 `radical_window_targeted` 采样或用候选池筛选保留 `p(s2)` 较高样本。

## `s4` 未出现的原因

`s4` 不是被 `s3` 简单抢占，而是 over-hot 物理条件基本没有被当前 preview 覆盖。

关键证据：

| 条件 | count | fraction |
|---|---:|---:|
| `Tmax >= 4500 K` | 4 | 0.0008 |
| `Tmax >= 5000 K` | 3 | 0.0006 |
| `Tmax >= 5500 K` | 0 | 0.0000 |
| `p(s4) >= 0.01` | 47 | 0.0094 |
| `p(s4) >= 0.05` | 0 | 0.0000 |

当前 `pi_phys` 的 over-hot gate 中心是 5500 K，而 5k preview 的最高 `Tmax` 只有 5114 K。因此当前没有样本真正进入 `s4` 主导区。

`p(s4)` 最高的样本集中在接近但未达到 over-hot 的边缘：

| sample | stratum | f | Pa | R0 | Tmax | p(s4) | dominant |
|---:|---|---:|---:|---:|---:|---:|---|
| 3707 | threshold_boundary | 353.4 kHz | 0.376 MPa | 5.02 um | 5062.0 K | 0.0177 | s3 |
| 4594 | stress_high_pressure | 145.6 kHz | 0.763 MPa | 18.1 um | 5114.5 K | 0.0171 | s3 |
| 90 | normal_lhs | 73.4 kHz | 0.234 MPa | 15.3 um | 5038.5 K | 0.0152 | s3 |

部分低温微小气泡样本因 `Phi_red_low` 较高也得到约 0.01 的 `p(s4)`，但它们的 `Tmax` 只有约 293-300 K，物理上不是 over-hot；当前 over-hot gate 正确地压住了这些样本。

结论：`s4` 未出现主要是采样覆盖不足，不建议为了让 `s4` 出现而直接降低 over-hot 阈值。更合理的是增加接近 5-30 um、50-400 kHz、0.2-0.95 MPa 的 targeted edge sampling，并保留 solver failure。

## 分层覆盖观察

`threshold_boundary` 对强塌陷状态最有效：

| stratum | s2 fraction | s3 fraction |
|---|---:|---:|
| `normal_lhs` | 0.0080 | 0.0681 |
| `phase_map_dense` | 0.0150 | 0.0501 |
| `stress_high_pressure` | 0.0140 | 0.0540 |
| `threshold_boundary` | 0.0189 | 0.3711 |

单纯增加高声压并没有显著增加 `s2/s4`。相比之下，围绕频率-半径关系的阈值区采样更有效。

按频率看：

* `s2` 主要出现在 200 kHz 以上，尤其 200 kHz-1.5 MHz；
* 低频 <=50 kHz 主要是 `s1` 和 `s3`；
* >1.5 MHz 大多回到 `s0`，只有少量 `s2/s3`。

按半径看：

* `s2` 主要在 2-10 um，少量在 10-30 um；
* `s3` 在 10-30 um 和 >30 um 明显增多；
* <=0.5 um 基本不能提供 `s2/s3` dominant 覆盖。

## 建议

1. 保留当前 5k preview 作为 pipeline preview，不直接作为训练集质量标准。
2. 下一版采样加入 `radical_window_targeted`：
   * `f`: 0.25-1.8 MHz；
   * `Pa`: 0.18-0.85 MPa；
   * `R0`: 1.5-15 um；
   * 目标是提高 `p(s2)>=0.3` 和 `s2` dominant 数量。
3. 下一版采样加入 `overhot_edge_targeted`：
   * `f`: 50-400 kHz；
   * `Pa`: 0.2-0.95 MPa；
   * `R0`: 5-30 um；
   * 目标是覆盖 `Tmax >= 5500 K` 附近，同时记录 failure。
4. 不建议现在修改 `s4` 温度阈值。应先用 targeted sampling 判断 KM + low-fidelity proxy 是否能自然进入 over-hot 区。
5. 可在正式 10^5 前先跑一个 10k targeted preview，比较 state coverage 是否改善。

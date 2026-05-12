# Dataset v1 100k Low-Fidelity Generation

## 目的

记录 `dataset_v1_100k` low-fidelity 单泡数据集的正式生成结果和覆盖质量检查。该数据集用于下一步训练 single-bubble surrogate `S_phi`，不包含文献实验数据。

## 输入与运行

| 项目 | 内容 |
|---|---|
| 配置 | `configs/single_bubble_dataset_v1_100k.yaml` |
| 采样表 | `data/single_bubble/dataset_v1_100k_sampling.csv` |
| 运行环境 | `conda` 环境 `SNN` |
| 后端 | CPU SciPy 并发 |
| workers | 12 |
| chunk size | 6 |
| cycles | 4 |
| points per cycle | 60 |

运行命令：

```bash
conda run -n SNN python scripts/run_dataset_v1_cpu_parallel.py \
  --config configs/single_bubble_dataset_v1_100k.yaml
```

覆盖分析命令：

```bash
conda run -n SNN python scripts/analyze_dataset_v1_preview_coverage.py \
  --input data/single_bubble/dataset_v1_100k_low_fidelity.csv \
  --outdir results/single_bubble/dataset_v1_100k_coverage \
  --figure figures/draft/dataset_v1_100k_coverage.png
```

## 输出文件

| 文件 | 内容 |
|---|---|
| `data/single_bubble/dataset_v1_100k_low_fidelity.csv` | 正式 100k low-fidelity 单泡数据 |
| `results/single_bubble/dataset_v1_100k_summary.csv` | 运行汇总和按 stratum 的失败统计 |
| `results/single_bubble/dataset_v1_100k_coverage/` | 状态覆盖、soft probability、候选区域和分箱统计 |
| `results/single_bubble/dataset_v1_100k_quality_summary.csv` | 本次质量检查的核心指标摘要 |
| `results/single_bubble/dataset_v1_100k_s4_dominant_rows.csv` | `s4_over_hot_consuming` dominant 样本 |
| `figures/draft/dataset_v1_100k_coverage.png` | 覆盖质量诊断图 |

## 运行结果

| 指标 | 值 |
|---|---:|
| rows | 100000 |
| valid rows | 99830 |
| failure rows | 170 |
| failure fraction | 0.0017 |
| elapsed | 972.51 s |
| throughput | 102.83 rows/s |

全部失败均记录为：

```text
solver_exception:OverflowError
```

运行中出现的 `RuntimeWarning` 主要来自极端塌陷样本的中间 RHS 计算溢出或 NaN。由于对应样本已被 failure flag 记录，当前处理方式是保留失败行并在训练时按任务需要过滤或作为 failure 分类标签使用。

## 分层采样构成

| stratum | count |
|---|---:|
| `normal_lhs` | 30000 |
| `radical_window_targeted` | 18000 |
| `threshold_boundary` | 12000 |
| `phase_map_dense` | 10000 |
| `overhot_edge_targeted` | 8000 |
| `stress_high_pressure` | 6000 |
| `overhot_resonance_targeted` | 5000 |
| `overhot_focused_lhs` | 4000 |
| `overhot_focused_resonance` | 2500 |
| `overhot_hotspot_refine` | 1500 |
| `ood_frequency` | 1500 |
| `ood_radius` | 1500 |

## 失败率按 stratum

| stratum | failures | total | failure fraction |
|---|---:|---:|---:|
| `overhot_focused_resonance` | 12 | 2500 | 0.0048 |
| `overhot_focused_lhs` | 17 | 4000 | 0.0043 |
| `threshold_boundary` | 43 | 12000 | 0.0036 |
| `overhot_hotspot_refine` | 5 | 1500 | 0.0033 |
| `overhot_resonance_targeted` | 11 | 5000 | 0.0022 |
| `radical_window_targeted` | 25 | 18000 | 0.0014 |
| `ood_radius` | 2 | 1500 | 0.0013 |
| `ood_frequency` | 2 | 1500 | 0.0013 |
| `overhot_edge_targeted` | 10 | 8000 | 0.0013 |
| `phase_map_dense` | 11 | 10000 | 0.0011 |
| `normal_lhs` | 29 | 30000 | 0.0010 |
| `stress_high_pressure` | 3 | 6000 | 0.0005 |

失败率最高的几个 stratum 都是 threshold / over-hot 加密区域，符合预期。

## 状态覆盖

valid-only dominant state 统计：

| state | count | fraction |
|---|---:|---:|
| `s0_low_activity` | 64262 | 0.6437 |
| `s3_sl_active` | 18977 | 0.1901 |
| `s1_interfacial_ros` | 15471 | 0.1550 |
| `s2_radical_producing` | 1106 | 0.0111 |
| `s4_over_hot_consuming` | 14 | 0.00014 |

soft probability 覆盖：

| 条件 | count |
|---|---:|
| `p(s2) >= 0.30` | 11368 |
| `p(s2) >= 0.20` | 24996 |
| `p(s2) >= 0.10` | 54063 |
| `p(s4) >= 0.20` | 22 |
| `p(s4) >= 0.30` | 14 |
| `p(s4) >= 0.50` | 11 |

`s2` dominant 数量仍然不高，但 soft coverage 足够用于 surrogate 学习连续状态概率和相关代理量。后续如果需要把 `s2` 作为硬分类任务，可以通过 weighted loss 或 targeted resampling 处理。

## s4 检查

核心检查结果：

| 指标 | 值 |
|---|---:|
| max `Tmax_K` | 5947.98 K |
| `Tmax >= 5000 K` | 28 |
| `Tmax >= 5500 K` | 8 |
| `s4` dominant | 14 |
| min `Tmax_K` among `s4` dominant | 5295.74 K |
| max `Tmax_K` among `s4` dominant | 5947.98 K |
| `s4` dominant with `Tmax < 5000 K` | 0 |
| max `p(s4)` | 0.9065 |

结论：`s4_over_hot_consuming` 已出现，但只出现在极端高温塌陷样本中，没有低温 false positive。当前 `state_prior_v2` 对 over-hot 状态的物理门控是可接受的。

## 结论

`dataset_v1_100k` 已满足进入 single-bubble surrogate 阶段的基本要求：

* 正式 100k 数据已生成；
* failure fraction 低于 0.2%，且失败原因已记录；
* `s0/s1/s2/s3/s4` 均有覆盖；
* `s4` 覆盖稀疏但物理位置正确；
* OOD frequency/radius split 已保留。

## 下一步

建议进入 surrogate 数据准备：

1. 定义 `S_phi` 输入输出和 failure handling 规则；
2. 生成 train/val/test/OOD 标准化数据文件；
3. 对产率代理量使用 log-transform；
4. 对 `s4` 和 failure 样本设置权重或单独评估；
5. 实现并训练 MLP / Fourier-feature MLP baseline。

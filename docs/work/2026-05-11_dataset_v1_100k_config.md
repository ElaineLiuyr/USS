# Dataset v1 100k Configuration

## 目的

基于 `state_prior_v2` 设计正式 `dataset_v1_100k` low-fidelity 单泡数据集配置。当前仅生成并校验采样表，不运行 100k ODE。

## 新增产物

| 文件 | 内容 |
|---|---|
| `configs/single_bubble_dataset_v1_100k.yaml` | 正式 100k 配置 |
| `data/single_bubble/dataset_v1_100k_sampling.csv` | 100k 采样表 |
| `data/single_bubble/dataset_v1_100k_sampling_sampling_summary.csv` | 采样摘要 |

## 状态先验

配置中记录 `state_prior_v2` 元数据。实际运行时，`scripts/run_dataset_v1_cpu_parallel.py` 通过 `append_state_priors()` 使用 `src/models/state_prior.py` 的当前默认参数：

| 参数 | 值 |
|---|---:|
| `over_hot_T_mid_K` | 5000 K |
| `over_hot_T_width_K` | 500 K |
| `over_hot_score_boost` | 2.0 |
| `sl_over_hot_penalty_weight` | 0.0 |
| `radical_over_hot_penalty_weight` | 0.0 |

## 采样构成

| stratum | count | 目的 |
|---|---:|---|
| `normal_lhs` | 30000 | 主参数空间宽覆盖 |
| `phase_map_dense` | 10000 | 多频相图规则覆盖 |
| `threshold_boundary` | 12000 | 空化/共振边界附近加密 |
| `stress_high_pressure` | 6000 | 高声压数值和物理应力区 |
| `radical_window_targeted` | 18000 | 增强 `s2_radical_producing` 覆盖 |
| `overhot_edge_targeted` | 8000 | 低中频、大半径、高声压 over-hot 边缘 |
| `overhot_resonance_targeted` | 5000 | 低中频 Minnaert 附近 over-hot 候选 |
| `overhot_focused_lhs` | 4000 | 80-140 kHz、14-26 um focused over-hot 区 |
| `overhot_focused_resonance` | 2500 | 80-140 kHz 共振半径 focused over-hot 区 |
| `overhot_hotspot_refine` | 1500 | 95-125 kHz、15.5-23.5 um 热点精修 |
| `ood_frequency` | 1500 | 频率 OOD holdout |
| `ood_radius` | 1500 | 半径 OOD holdout |
| **Total** | **100000** |  |

## Split

| split | count |
|---|---:|
| train | 67900 |
| val | 14550 |
| test | 14550 |
| ood_frequency | 1500 |
| ood_radius | 1500 |

OOD split 使用精确 stratum 名称 `ood_frequency` 和 `ood_radius`，以匹配现有 `_assign_split()` 逻辑。

## 静态校验

采样表校验结果：

| 检查 | 结果 |
|---|---:|
| rows | 100000 |
| columns | 12 |
| duplicate `sample_id` | 0 |
| NaN count | 0 |
| count sum | 100000 |

各 stratum 的 `frequency_Hz`、`pressure_amplitude_Pa` 和 `R0_m` 均落在配置范围内。

## Solver 设置

当前 100k 配置沿用已验证的 CPU SciPy low-fidelity 设置：

| 参数 | 值 |
|---|---:|
| workers | 12 |
| cycles | 4 |
| points_per_cycle | 60 |
| cycles_to_analyze | 3 |
| method | DOP853 |
| rtol | 1e-6 |
| atol | 1e-9 |
| chunk_size | 6 |

这是 `dataset_v1` low-fidelity 生产设置，不是 reduced-chemistry sensitivity 设置。

## 运行命令

采样表已生成：

```bash
conda run -n SNN python scripts/generate_dataset_v1_samples.py \
  --config configs/single_bubble_dataset_v1_100k.yaml
```

正式 low-fidelity 数据生成命令：

```bash
conda run -n SNN python scripts/run_dataset_v1_cpu_parallel.py \
  --config configs/single_bubble_dataset_v1_100k.yaml
```

## 下一步

建议先运行 100k low-fidelity 生成，再立刻运行覆盖检查：

```bash
conda run -n SNN python scripts/analyze_dataset_v1_preview_coverage.py \
  --input data/single_bubble/dataset_v1_100k_low_fidelity.csv \
  --outdir results/single_bubble/dataset_v1_100k_coverage \
  --figure figures/draft/dataset_v1_100k_coverage.png
```

验收重点：

* failure fraction 是否可接受；
* `s2` 是否有足够 dominant 和 soft coverage；
* `s4` 是否只出现在高温边缘，不出现低温误判；
* OOD frequency/radius 是否保留独立 split。

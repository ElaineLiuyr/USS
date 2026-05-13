# Dataset v1 5k Preview

## 已完成

本轮创建了 `dataset_v1` 的配置、分层采样脚本和 CPU SciPy 并发生成脚本，并完成 5k preview 运行。

## 新增或更新文件

| 文件 | 作用 |
|---|---|
| `configs/single_bubble_dataset_v1.yaml` | dataset_v1 配置，包含 5k preview、10^5 final 目标、分层采样和 CPU 并发 solver 参数 |
| `src/single_bubble/dataset_sampling.py` | dataset_v1 分层采样实现 |
| `src/single_bubble/__init__.py` | 导出 dataset_v1 sampling API |
| `scripts/generate_dataset_v1_samples.py` | 生成采样表和采样摘要 |
| `scripts/run_dataset_v1_cpu_parallel.py` | 使用 CPU SciPy 多进程生成 low-fidelity 特征和 `pi_phys` |

## 采样设计

5k preview 采样分层如下：

| stratum | count | 目的 |
|---|---:|---|
| `normal_lhs` | 2500 | 主参数空间 Latin-hypercube 覆盖 |
| `phase_map_dense` | 800 | 多频相图区域加密 |
| `threshold_boundary` | 800 | Minnaert 近似阈值附近加密 |
| `stress_high_pressure` | 500 | 高声压应力区 |
| `ood_frequency` | 200 | 频率 OOD 检查 |
| `ood_radius` | 200 | 半径 OOD 检查 |

输出采样表：

`data/single_bubble/dataset_v1_sampling_preview_5k.csv`

采样摘要：

`data/single_bubble/dataset_v1_sampling_preview_5k_sampling_summary.csv`

## Preview solver 设置

5k preview 使用 CPU SciPy 并发：

| 参数 | 值 |
|---|---:|
| workers | 12 |
| cycles | 4 |
| points_per_cycle | 60 |
| cycles_to_analyze | 3 |
| chunk_size | 6 |
| method | DOP853 |
| rtol | 1e-6 |
| atol | 1e-9 |

说明：这是 preview 速度设置，不是最终生产数据的保真设置。初始更高保真设置在 5k 规模上过慢，因此先降到 preview 参数以验证采样、并发、failure 记录和状态先验全链路。

## 运行结果

5k preview 已完成：

| 指标 | 结果 |
|---|---:|
| rows | 5000 |
| failures | 11 |
| failure_fraction | 0.0022 |
| elapsed_s | 93.400 |
| rows_per_s | 53.533 |

输出文件：

`data/single_bubble/dataset_v1_low_fidelity_preview_5k.csv`

汇总文件：

`results/single_bubble/dataset_v1_preview_summary.csv`

## 状态分布

| dominant state | count |
|---|---:|
| `s0_low_activity` | 3416 |
| `s1_interfacial_ros` | 962 |
| `s3_sl_active` | 568 |
| `s2_radical_producing` | 54 |
| `s4_over_hot_consuming` | 0 |

当前 preview 参数范围和 `pi_phys` 判据下没有出现 `s4` 主导样本。后续若需要覆盖 over-hot consuming 区，应在 stress/edge sampling 中进一步增加极端塌陷代表点，或在 reduced-chemistry sensitivity 代表点阶段专门加密。

## Failure 记录

11 个 failure 均被保留在输出表中，原因是：

`solver_exception:OverflowError`

分层 failure 情况：

| stratum | failures | count | failure_fraction |
|---|---:|---:|---:|
| `normal_lhs` | 3 | 2500 | 0.00120 |
| `ood_frequency` | 0 | 200 | 0.00000 |
| `ood_radius` | 1 | 200 | 0.00500 |
| `phase_map_dense` | 2 | 800 | 0.00250 |
| `stress_high_pressure` | 0 | 500 | 0.00000 |
| `threshold_boundary` | 5 | 800 | 0.00625 |

## 结论

dataset_v1 的采样、CPU 并发生成、failure 记录、low-fidelity proxy 和 physics-defined state prior 链路已打通。下一步可以基于 5k preview 做质量检查，然后决定是否直接扩展到 10^5 正式数据，或先调整采样以增加 `s2/s4` 覆盖。

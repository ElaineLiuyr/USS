# Surrogate v1 Data Preparation and Baselines

## 目的

进入 single-bubble surrogate `S_phi` 阶段，完成输入输出定义、log-transform、failure handling、train/val/test/OOD 数据文件，并训练 MLP 与 Fourier-feature MLP baseline。

## 新增和更新文件

| 文件 | 内容 |
|---|---|
| `docs/surrogate_spec.md` | `S_phi` 输入、输出、log-transform 和 failure handling 规范 |
| `configs/single_bubble_surrogate_v1.yaml` | surrogate v1 数据和训练配置 |
| `scripts/prepare_single_bubble_surrogate_data.py` | 从 100k low-fidelity CSV 生成标准化 split 文件 |
| `scripts/train_single_bubble_surrogate.py` | 训练 MLP / Fourier-feature MLP baseline |
| `src/models/single_bubble_surrogate.py` | PyTorch surrogate 模型定义 |
| `data/single_bubble/surrogate_v1/` | train/val/test/OOD `.npz` 和 metadata |
| `results/surrogate/surrogate_v1_mlp_baseline/` | MLP 训练记录和评估指标 |
| `results/surrogate/surrogate_v1_fourier_mlp_baseline/` | Fourier-feature MLP 训练记录和评估指标 |
| `models/single_bubble_surrogate/` | baseline checkpoint |
| `results/surrogate/ood_eval.md` | OOD 和 target-level 评估摘要 |

## 输入输出定义

输入特征共 10 个：

* `log10_frequency_Hz`
* `pressure_MPa`
* `log10_R0_m`
* `temperature_K`
* `log10_viscosity_Pa_s`
* `surface_tension_N_m`
* `gas_saturation`
* `log10_R0_over_minnaert`
* `pressure_over_static`
* `mechanical_index_proxy`

回归目标共 15 个：

* `Rmax_over_R0`
* `Rmin_over_R0`
* `Tmax_K`
* `max_wall_velocity_m_s`
* `collapse_severity`
* `E_abs_proxy_J`
* `Phi_OH_low`
* `Phi_H2O2_low`
* `Phi_H2O2_bubble_low`
* `Phi_H2O2_recomb_low`
* `Phi_SL_low`
* `Phi_interface_low`
* `Phi_red_low`
* `Phi_consume_low`
* `Phi_collapse_work_low`

所有 target 使用 `log10(y + eps)` 变换后再用 train split 均值和标准差标准化。动态量使用小 floor，能量项使用 `1e-30`，化学和光学 proxy 默认使用 `1e-80`，避免精确零值把目标压到 `-300`。

## Failure handling

`failure_flag = true` 的 170 行不参与 v1 回归损失，但保留在：

* `data/single_bubble/surrogate_v1/all_rows_metadata.csv`
* `data/single_bubble/surrogate_v1/summary.csv`

当前 baseline 未训练 failure classifier。后续如需要预测 solver failure，可直接复用 metadata 中的 `failure_flag` / `failure_reason`。

## Split 文件

| split | total rows | valid regression rows | excluded rows | failure rows |
|---|---:|---:|---:|---:|
| train | 67900 | 67779 | 121 | 121 |
| val | 14550 | 14531 | 19 | 19 |
| test | 14550 | 14524 | 26 | 26 |
| ood_frequency | 1500 | 1498 | 2 | 2 |
| ood_radius | 1500 | 1498 | 2 | 2 |

## 训练命令

```bash
conda run -n SNN python scripts/prepare_single_bubble_surrogate_data.py \
  --config configs/single_bubble_surrogate_v1.yaml
```

```bash
conda run -n SNN python scripts/train_single_bubble_surrogate.py \
  --config configs/single_bubble_surrogate_v1.yaml \
  --model-type mlp \
  --run-name surrogate_v1_mlp_baseline \
  --epochs 30
```

```bash
conda run -n SNN python scripts/train_single_bubble_surrogate.py \
  --config configs/single_bubble_surrogate_v1.yaml \
  --model-type fourier_mlp \
  --run-name surrogate_v1_fourier_mlp_baseline \
  --epochs 30
```

## Baseline 结果

| model | split | rows | mean log10 MAE | mean log10 RMSE | mean log10 R2 |
|---|---|---:|---:|---:|---:|
| MLP | val | 14531 | 1.2423 | 2.2711 | 0.9150 |
| MLP | test | 14524 | 1.2405 | 2.2634 | 0.9164 |
| MLP | ood_frequency | 1498 | 0.9443 | 1.8336 | 0.9207 |
| MLP | ood_radius | 1498 | 1.2079 | 1.9343 | 0.9086 |
| Fourier-feature MLP | val | 14531 | 1.4338 | 2.5678 | 0.8857 |
| Fourier-feature MLP | test | 14524 | 1.4466 | 2.5992 | 0.8831 |
| Fourier-feature MLP | ood_frequency | 1498 | 1.2175 | 2.1949 | 0.8904 |
| Fourier-feature MLP | ood_radius | 1498 | 1.4905 | 2.3698 | 0.8415 |

当前 plain MLP 优于 Fourier-feature MLP，可作为 v1 baseline checkpoint。

## 主要瓶颈

MLP validation 中误差最大的目标：

| target | log10 MAE | log10 R2 |
|---|---:|---:|
| `Phi_collapse_work_low` | 7.1108 | 0.8410 |
| `Phi_SL_low` | 4.1308 | 0.8796 |
| `Phi_H2O2_recomb_low` | 2.6084 | 0.9043 |
| `Phi_OH_low` | 1.2656 | 0.9053 |

这些目标主要受零值、阈值突变和稀有强塌陷区域影响。下一步如要提升 surrogate，应优先考虑 target weighting、active-region weighting 或 mixture-of-experts。

## 结论

`S_phi` v1 baseline 已可用于后续 LABP pipeline 的原型实验。当前建议先使用：

```text
models/single_bubble_surrogate/surrogate_v1_mlp_baseline.pt
```

但在正式冻结为生产 surrogate 前，仍建议补做 weighted loss 或 MoE 对比。

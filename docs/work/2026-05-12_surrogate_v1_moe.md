# Surrogate v1 Mixture-of-Experts

## 目的

执行 `S_phi` 的 MoE / active-region 改进路线，测试是否能降低 `Phi_SL_low` 和 `Phi_collapse_work_low` 误差，同时保持整体 surrogate 泛化。

## 实现内容

| 文件 | 修改 |
|---|---|
| `src/models/single_bubble_surrogate.py` | 新增 `MixtureOfExpertsRegressor` |
| `scripts/train_single_bubble_surrogate.py` | `--model-type` 新增 `moe_mlp` |
| `configs/single_bubble_surrogate_v1.yaml` | 新增 `models.moe_mlp` 配置 |
| `scripts/analyze_moe_gate_usage.py` | 新增 MoE gate 使用诊断 |

MoE 结构：

* 4 个 MLP experts；
* 每个 expert 输出完整 15 维 `q_phi`；
* gate 网络根据 10 维输入特征输出 softmax 权重；
* 最终输出为专家输出的加权平均。

## 训练命令

Plain-loss MoE:

```bash
conda run -n SNN python scripts/train_single_bubble_surrogate.py \
  --config configs/single_bubble_surrogate_v1.yaml \
  --model-type moe_mlp \
  --run-name surrogate_v1_moe_mlp_baseline \
  --epochs 40 \
  --loss mse
```

Target-weighted MoE:

```bash
conda run -n SNN python scripts/train_single_bubble_surrogate.py \
  --config configs/single_bubble_surrogate_v1.yaml \
  --model-type moe_mlp \
  --run-name surrogate_v1_moe_mlp_target_weighted \
  --epochs 40 \
  --loss weighted_mse \
  --ignore-sample-weights
```

Gate diagnostics:

```bash
conda run -n SNN python scripts/analyze_moe_gate_usage.py \
  --checkpoint models/single_bubble_surrogate/surrogate_v1_moe_mlp_baseline.pt \
  --outdir results/surrogate/surrogate_v1_moe_mlp_baseline/gate_usage
```

## 总体对比

| run | split | mean log10 MAE | mean log10 RMSE | mean log10 R2 |
|---|---|---:|---:|---:|
| plain MLP | test | 1.2405 | 2.2634 | 0.9164 |
| target-weighted MLP | test | 1.2028 | 2.2340 | 0.9173 |
| MoE MLP | test | 1.1843 | 2.2164 | 0.9187 |
| target-weighted MoE MLP | test | 1.1743 | 2.2266 | 0.9168 |

MoE MLP 是当前最好的 balanced candidate：test mean MAE 和 mean R2 均优于 plain MLP 与 target-weighted MLP。

## 关键目标改进

MoE MLP vs plain MLP on test split:

| target | plain MLP MAE | MoE MLP MAE | delta |
|---|---:|---:|---:|
| `Phi_collapse_work_low` | 7.2375 | 6.8752 | -0.3623 |
| `Phi_SL_low` | 4.1104 | 3.9687 | -0.1418 |
| `Phi_H2O2_recomb_low` | 2.5548 | 2.4446 | -0.1103 |
| `Phi_OH_low` | 1.2398 | 1.1890 | -0.0508 |
| `Phi_H2O2_bubble_low` | 0.9578 | 0.9133 | -0.0446 |
| `Phi_H2O2_low` | 0.9572 | 0.9159 | -0.0413 |

Target-weighted MoE gives even lower SL/collapse-work MAE:

| target | target-weighted MoE test MAE |
|---|---:|
| `Phi_collapse_work_low` | 6.5969 |
| `Phi_SL_low` | 3.9277 |

## OOD 表现

Frequency-OOD:

| run | mean log10 MAE | mean log10 R2 |
|---|---:|---:|
| plain MLP | 0.9443 | 0.9207 |
| target-weighted MLP | 0.8364 | 0.9311 |
| MoE MLP | 0.8395 | 0.9329 |
| target-weighted MoE MLP | 0.7515 | 0.9304 |

Radius-OOD:

| run | mean log10 MAE | mean log10 R2 |
|---|---:|---:|
| plain MLP | 1.2079 | 0.9086 |
| target-weighted MLP | 1.1359 | 0.8918 |
| MoE MLP | 1.1189 | 0.8716 |
| target-weighted MoE MLP | 1.0334 | 0.8634 |

MoE improves radius-OOD mean MAE but reduces mean R2, mainly because `Rmax_over_R0` R2 degrades in the radius holdout. This should be kept as a caveat when freezing the production surrogate.

## Gate 使用

Plain-loss MoE test split hard expert fractions:

| expert | fraction |
|---|---:|
| 0 | 0.4466 |
| 1 | 0.1567 |
| 2 | 0.1625 |
| 3 | 0.2342 |

专家没有塌缩到单一 expert。OOD frequency/radius 中 expert 2 和 expert 3 的占比升高，说明 gate 对 held-out regimes 有响应。

## 当前建议

Balanced candidate:

```text
models/single_bubble_surrogate/surrogate_v1_moe_mlp_baseline.pt
```

Chemical/light priority candidate:

```text
models/single_bubble_surrogate/surrogate_v1_moe_mlp_target_weighted.pt
```

Conservative mechanical fallback:

```text
models/single_bubble_surrogate/surrogate_v1_mlp_baseline.pt
```

下一步不建议继续加大 sample weighting。更合理的是进入 LABP integration 前补一个 failure classifier，或者在 LABP 中使用 two-checkpoint sensitivity check。

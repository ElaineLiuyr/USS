# Surrogate v1 Weighted-Loss Experiments

## 目的

在 plain MLP baseline 基础上测试 weighted loss，重点改善 `Phi_SL_low`、`Phi_collapse_work_low` 和强塌陷相关区域。

## 实现内容

| 文件 | 修改 |
|---|---|
| `configs/single_bubble_surrogate_v1.yaml` | 增加 target weights 和 sample weighting 配置 |
| `scripts/prepare_single_bubble_surrogate_data.py` | 为每个 split 保存 `sample_weight` |
| `scripts/train_single_bubble_surrogate.py` | 支持 `--loss weighted_mse` 和 `--ignore-sample-weights` |

## 权重设计

Target weights:

| target | weight |
|---|---:|
| `Phi_collapse_work_low` | 4.0 |
| `Phi_SL_low` | 2.5 |
| `Phi_H2O2_recomb_low` | 1.5 |
| `Phi_OH_low` | 1.25 |
| others | 1.0 |

训练时 target weights 会按平均值归一化。

Sample weights 根据 dominant state、`Tmax_K` 和 `Phi_collapse_work_low` 生成，并按 split 平均值归一化。训练 split 的 sample weight 范围为 `0.7003-36.3026`，均值为 `1.0`。

## 训练命令

Target + sample weighted MLP:

```bash
conda run -n SNN python scripts/train_single_bubble_surrogate.py \
  --config configs/single_bubble_surrogate_v1.yaml \
  --model-type mlp \
  --run-name surrogate_v1_mlp_weighted \
  --epochs 30 \
  --loss weighted_mse
```

Target-only weighted MLP:

```bash
conda run -n SNN python scripts/train_single_bubble_surrogate.py \
  --config configs/single_bubble_surrogate_v1.yaml \
  --model-type mlp \
  --run-name surrogate_v1_mlp_target_weighted \
  --epochs 30 \
  --loss weighted_mse \
  --ignore-sample-weights
```

## 总体结果

| run | split | mean log10 MAE | mean log10 RMSE | mean log10 R2 |
|---|---|---:|---:|---:|
| plain MLP | test | 1.2405 | 2.2634 | 0.9164 |
| target-weighted MLP | test | 1.2028 | 2.2340 | 0.9173 |
| target+sample weighted MLP | test | 1.3202 | 2.3656 | 0.9049 |
| Fourier-feature MLP | test | 1.4466 | 2.5992 | 0.8831 |

Target-only weighting is beneficial. Full sample weighting is not beneficial under the current settings.

## Target-Level 改善

Target-weighted MLP vs plain MLP on test split:

| target | plain MAE | target-weighted MAE | delta |
|---|---:|---:|---:|
| `Phi_collapse_work_low` | 7.2375 | 6.8600 | -0.3775 |
| `Phi_SL_low` | 4.1104 | 4.0146 | -0.0958 |
| `Phi_H2O2_recomb_low` | 2.5548 | 2.4820 | -0.0728 |
| `Phi_OH_low` | 1.2398 | 1.2082 | -0.0317 |
| `Phi_H2O2_low` | 0.9572 | 0.9327 | -0.0244 |
| `Phi_H2O2_bubble_low` | 0.9578 | 0.9341 | -0.0238 |

Frequency-OOD also improves substantially:

| target | plain MAE | target-weighted MAE | delta |
|---|---:|---:|---:|
| `Phi_collapse_work_low` | 6.0428 | 5.0644 | -0.9784 |
| `Phi_SL_low` | 2.7094 | 2.4528 | -0.2566 |

## 代价

Target-weighted MLP 的 radius-OOD mean R2 从 `0.9086` 降到 `0.8918`。主要退化来自：

* `Rmax_over_R0`
* `E_abs_proxy_J`
* `collapse_severity`
* `Phi_red_low` / `Phi_consume_low`

这说明 target weighting 改善了高优先级化学/光学 proxy，但会牺牲一部分半径 OOD 的机械量泛化。

## 当前建议

当前候选：

```text
models/single_bubble_surrogate/surrogate_v1_mlp_target_weighted.pt
```

保守 fallback：

```text
models/single_bubble_surrogate/surrogate_v1_mlp_baseline.pt
```

下一步建议做 mixture-of-experts 或 active-region head，而不是继续加大 sample weighting。

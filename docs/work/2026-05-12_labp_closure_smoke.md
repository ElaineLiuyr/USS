# LABP Closure Smoke Test

## 做了什么

- 基于 `population_prior_smoke_v0` 的 108 个 virtual worlds，建立了 LABP closure smoke 数据集。
- 输入包含频率、声压、三类理想反应器、nuisance priors、`Pa_eff` 摘要和 failure-risk 摘要，共 16 个特征。
- 输出包含四个宏观观测量 `Y_SL`, `Y_OH`, `Y_H2O2`, `Y_KI` 的 log10 target，以及 5 个积分 latent state population fractions。
- 实现了小型 shared-trunk MLP closure，分为 observable head 和 state-fraction head。
- 训练损失为 observable MSE + state-fraction KL，并加入小权重 reverse-KL 约束，降低稀有 `s4` 的背景过预测。

## 主要交付物

- 配置：`configs/labp_closure_smoke.yaml`
- 模型：`src/models/labp_closure.py`
- 损失：`src/losses/labp_smoke_loss.py`
- 数据准备：`scripts/prepare_labp_closure_smoke_data.py`
- 训练脚本：`scripts/train_labp_closure_smoke.py`
- 数据集：`data/virtual_worlds/labp_closure_smoke_v0/`
- checkpoint：`models/labp_closure/labp_closure_smoke_v0.pt`
- 结果：`results/labp/labp_closure_smoke_v0/`
- 图：`figures/draft/labp_closure_smoke_v0_predictions.png`

## 关键结果

| split | obs log10 MAE mean | obs R2 mean | state fraction MAE mean | state KL mean |
|---|---:|---:|---:|---:|
| train | 0.530 | 0.912 | 0.023 | 0.023 |
| val | 1.215 | 0.696 | 0.042 | 0.063 |
| test | 2.277 | 0.357 | 0.046 | 0.095 |

Held-out test observable metrics:

| observable | log10 MAE | R2 log10 |
|---|---:|---:|
| `Y_SL` | 4.510 | 0.160 |
| `Y_OH` | 1.602 | 0.432 |
| `Y_H2O2` | 1.543 | 0.386 |
| `Y_KI` | 1.455 | 0.449 |

Held-out test state-fraction mean predictions:

| state | true mean | pred mean | MAE |
|---|---:|---:|---:|
| `s0_low_activity` | 0.653 | 0.681 | 0.095 |
| `s1_interfacial_ros` | 0.120 | 0.085 | 0.058 |
| `s2_radical_producing` | 0.125 | 0.113 | 0.031 |
| `s3_sl_active` | 0.101 | 0.109 | 0.037 |
| `s4_over_hot_consuming` | 0.0009 | 0.0111 | 0.010 |

## 处理选择

Exact-zero observables were treated as left-censored values below the current proxy resolution. The log targets therefore use per-observable floors based on `0.1 * min_positive_value`, rather than forcing zeros to `1e-80`.

The resulting floors were:

- `Y_SL`: `1.70e-75`
- `Y_OH`: `7.92e-29`
- `Y_H2O2`: `3.62e-23`
- `Y_KI`: `4.67e-21`

## 判断

这个 smoke test 已经证明 virtual-world 数据可以训练一个 amortized closure 来同时输出宏观观测量和 latent state decomposition。状态分解比宏观观测量更稳定；宏观观测量在 108 个 worlds 上仍偏弱，尤其是 `Y_SL`，主要受数据规模小、零/极小值和 reactor/nuisance 组合稀疏影响。

## 下一步

- 扩展 virtual worlds，从 108 增加到至少 1k-5k，优先覆盖高动态范围和 near-zero observable 区。
- 做两个关键消融：no-states 和 single-scalar activity。
- 将 smoke model 升级到真正的 LABP `n_theta(x,R0,s)` 或至少输出 radius-binned state decomposition。

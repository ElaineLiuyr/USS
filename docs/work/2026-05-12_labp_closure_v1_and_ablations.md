# LABP Closure v1 and Initial Ablations

## 做了什么

- 扩展了 population-prior virtual worlds，从 smoke v0 的 108 个增加到 v1 的 2160 个。
- 使用同一批 v1 virtual worlds 准备 closure 数据集，split 为 train/val/test = 1512/324/324。
- 训练了 state-resolved LABP closure v1，输出 `Y_SL`, `Y_OH`, `Y_H2O2`, `Y_KI` 和 5 个 latent state fractions。
- 训练了两个内部消融：
  - no-states direct MLP：只预测 observables，不输出 latent decomposition。
  - single-scalar activity：强制通过一个 1D activity bottleneck 再预测 observables。
- 汇总了 test split 的 observable error、state-fraction error 和 observable correlation-matrix distance。

## 主要交付物

- virtual worlds 配置：`configs/population_prior_v1_2k.yaml`
- virtual worlds 数据：`data/virtual_worlds/population_prior_v1_2k/`
- closure v1 配置：`configs/labp_closure_v1.yaml`
- no-states 配置：`configs/labp_closure_v1_no_states.yaml`
- single-scalar 配置：`configs/labp_closure_v1_single_scalar.yaml`
- closure v1 checkpoint：`models/labp_closure/labp_closure_v1.pt`
- no-states checkpoint：`models/labp_closure/labp_closure_v1_no_states.pt`
- single-scalar checkpoint：`models/labp_closure/labp_closure_v1_single_scalar.pt`
- 对比结果：`results/ablations/labp_closure_v1_summary/summary.md`

## 关键结果

Test split summary:

| model | obs log10 MAE mean | obs R2 mean | state fraction MAE mean | corr Frobenius distance |
|---|---:|---:|---:|---:|
| state-resolved LABP v1 | 0.634 | 0.913 | 0.0107 | 0.0938 |
| no-states direct MLP | 0.648 | 0.927 | n/a | 0.1011 |
| single-scalar activity | 1.381 | 0.797 | n/a | 0.9382 |

State-resolved LABP v1 state-fraction test MAE:

| state | test MAE |
|---|---:|
| `s0_low_activity` | 0.0219 |
| `s1_interfacial_ros` | 0.0105 |
| `s2_radical_producing` | 0.0097 |
| `s3_sl_active` | 0.0110 |
| `s4_over_hot_consuming` | 0.00023 |

## 判断

扩展到 2160 个 virtual worlds 后，LABP closure 的 observable 泛化从 smoke 阶段明显改善：test mean log10 MAE 从 2.277 降到 0.634，state-fraction MAE 从 0.046 降到 0.0107。

no-states direct MLP 在 observable 预测误差上与 state-resolved LABP 接近，说明仅凭 `Y_m` 预测误差不能证明 latent states 的必要性；它的不足是没有可解释的 latent state decomposition。

single-scalar activity 消融明显失败，test mean log10 MAE 升至 1.381，correlation-matrix distance 从 0.094 增至 0.938。这是当前更直接的证据：四个 sonochemical observables 不能被一个统一的“声化学活性标量”充分表示。

## 下一步

- 增加真正的 `n_theta(x,R0,s)` 或 radius-binned state decomposition 输出，而不只预测 integrated state fractions。
- 做 no-shielding 和 fixed-distribution 两个消融，检验 population/shielding 机制是否必要。
- 开始准备 internal validation 图：LABP v1 vs no-states vs single-scalar。

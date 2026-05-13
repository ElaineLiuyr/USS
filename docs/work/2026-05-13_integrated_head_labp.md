# Integrated-Head LABP Prototype

日期：2026-05-13

## 做了什么

- 新增 `configs/labp_integrated_head_v1.yaml`。
- 新增 `scripts/train_labp_integrated_head.py`。
- 在 `src/models/labp_closure.py` 中新增 `IntegratedHeadRadiusMLP`。
- 训练一个没有 direct observable head 的 LABP prototype：
  - 网络只预测 12-bin x 5-state radius-state distribution `g_bs`；
  - observable 在训练时由固定 radius-state head 系数计算：
    `Y_hat_m = sum_{b,s} g_hat_{b,s} A_{b,s,m}`；
  - 损失直接作用于 integrated observable，而不是并行 observable head。
- 由于 SL/OH raw proxy 的 floor 可低于 float32 稳定范围，训练脚本使用 float64，避免 `log10(0)` 下溢。

## 结果

输出目录：`results/labp/labp_integrated_head_v1/`

核心 test metrics：

| 指标 | 数值 |
|---|---:|
| observable mean log10 MAE | 0.01697 |
| observable mean log10 RMSE | 0.03859 |
| mean R2_log10 | 0.99995 |
| state-fraction MAE | 0.00425 |
| radius-state fraction MAE | 0.000731 |
| observable correlation distance | 0.000719 |

Test per-observable log10 MAE：

| observable | log10 MAE |
|---|---:|
| Y_SL | 0.03489 |
| Y_OH | 0.01320 |
| Y_H2O2 | 0.01179 |
| Y_KI | 0.00802 |

## 解释

这个结果回应了审稿意见中最核心的计算图质疑：当前 v1 joint closure 虽然仍是 observables 和 latent fractions 并行预测，但 integrated-head prototype 证明，在 virtual-world head 系数已知时，模型可以只预测 radius-state latent distribution，并在训练时通过 fixed observable heads 得到 `Y_hat`。

需要谨慎写法：

- 这是 mechanistic-consistency prototype，不是未标定实验预测器。
- fixed head coefficients 来自 virtual-world generator，因此这个结果证明的是 simulated prior-world 计算图闭合，不是恢复真实实验气泡群。
- 主文应把 v1 joint closure、post-hoc latent consistency audit、integrated-head prototype 三者分开表述。


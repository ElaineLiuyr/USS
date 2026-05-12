# Direct MLP and Single-Bubble Baselines

## 做了什么

- 新增 `scripts/run_internal_baselines.py`。
- 将已有 no-states observable-only MLP 整理为正式 direct MLP baseline。
- 实现 representative single-bubble baseline：
  - 每个 virtual world 使用 Minnaert 共振半径作为代表半径；
  - 声压使用 `Pa_eff_max`；
  - 从 `dataset_v1_100k_low_fidelity.csv` 中寻找最近的成功单泡仿真响应；
  - 按 SL/OH/H2O2/KI head 结构计算单泡 proxy；
  - 每个 observable 只用 train split 拟合一个 log10 截距尺度因子。
- 生成统一 baseline 汇总。

## 结果

输出目录：

- `results/baselines/direct_mlp/`
- `results/baselines/single_bubble/`
- `results/baselines/summary.csv`
- `results/baselines/summary.md`

Test split 核心指标：

| model | log10 MAE mean | log10 RMSE mean | R2 mean | corr distance | latent output |
|---|---:|---:|---:|---:|---|
| state_resolved_labp_v1 | 0.634 | 1.325 | 0.913 | 0.094 | yes |
| radius_binned_labp_v1 | 0.533 | 1.163 | 0.932 | 0.149 | yes |
| direct_mlp | 0.648 | 1.195 | 0.927 | 0.101 | no |
| single_bubble_representative | 3.660 | 5.293 | -0.327 | 0.097 | no |

## 解释

- Direct MLP 在 observable 误差上接近 LABP，说明单独看预测误差不足以证明 latent state 的必要性；它的关键缺陷是没有 latent decomposition，不能说明不同 observable 来自哪些气泡状态。
- Representative single-bubble baseline 明显失败，说明一个代表半径的单泡响应无法解释 nuisance-variable 和 population redistribution 造成的宏观产率幅度变化。
- Single-bubble baseline 的 correlation distance 不高，但这是因为相关矩阵只反映 observables 之间的共变结构，不代表绝对或归一化幅度预测正确。因此论文中应把它作为 amplitude/trend baseline，而不是 correlation-structure failure 的主要证据。

## 下一步

- CatBoost/tree baseline、head weight sensitivity 和 energy budget diagnostic 已完成。
- 当前这些结果已经汇入 Figure 6 总图和内部验证总表。

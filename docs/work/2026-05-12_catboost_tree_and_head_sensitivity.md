# CatBoost/Tree Baseline and Head Weight Sensitivity

## 做了什么

- 安装并确认 `catboost==1.2.10` 可在 `SNN` 环境中使用。
- 新增 `scripts/run_catboost_tree_baseline.py`。
- 训练四个 direct tree baseline：
  - `catboost_raw`
  - `catboost_pi_like`
  - `hgb_raw`
  - `hgb_pi_like`
- 新增 `scripts/run_head_weight_sensitivity.py`。
- 对 SL/OH/H2O2/KI observable heads 的非零权重做 512 组 log-uniform `[0.5, 1.5]` 扰动。
- 输出 dominant-state stability、observable shift、correlation-matrix distance 和全局状态贡献分位数。

## 结果：CatBoost / tree baseline

输出目录：

- `results/baselines/catboost_pi/`
- `results/baselines/summary.csv`
- `results/baselines/summary.md`

Test split 结果：

| model | log10 MAE mean | log10 RMSE mean | R2 mean | corr distance | latent output |
|---|---:|---:|---:|---:|---|
| catboost_raw | 0.846 | 2.142 | 0.795 | 0.157 | no |
| catboost_pi_like | 0.739 | 2.025 | 0.816 | 0.111 | no |
| hgb_raw | 0.937 | 2.017 | 0.818 | 0.133 | no |
| hgb_pi_like | 0.707 | 1.785 | 0.860 | 0.130 | no |

Interpretation:

- Pi-like engineered descriptors improve direct tree performance relative to raw descriptors in this internal split.
- Direct tree baselines still do not output latent state or radius-state decomposition.
- `hgb_pi_like` is the strongest tree baseline by log10 MAE, but it remains weaker than radius-binned LABP (`0.533`) and state-resolved LABP (`0.634`) on observable log10 MAE.

## 结果：head weight sensitivity

输出目录：

- `results/observables/head_sensitivity/`
- `figures/draft/head_weight_sensitivity_v1.png`

Dominant-state stability:

| observable | match fraction |
|---|---:|
| SL | 1.000 |
| OH | 1.000 |
| H2O2 | 0.941 |
| KI | 0.953 |

Correlation matrix stability:

- median Frobenius distance: `0.018`
- p90 Frobenius distance: `0.050`
- max Frobenius distance: `0.077`

Observable shifts:

- median-of-median absolute log10 shift ranges from `0.071` to `0.123`.
- This means qualitative decomposition is stable, but absolute magnitudes remain head-weight dependent.

## 注意

- `pi_like` descriptors are dimensionless-inspired internal descriptors, not a full reproduction of Zhu 2025 Pi-groups.
- Head sensitivity reuses saved state-decomposition components and is not a refit of observable-head weights.
- H2O2/KI dominant state occasionally switches between `s1_interfacial_ros` and `s2_radical_producing`; this is acceptable and physically useful, because those two states are both intended oxidant-producing/interfacial contributors.

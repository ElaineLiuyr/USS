# Formal Threshold Constraint

## 做了什么

- 新增 `src/constraints/threshold.py`，实现 Minnaert-radius-aware cavitation threshold soft gate。
- 在 `scripts/run_population_prior_smoke.py` 中接入 threshold constraint。
- 新增 `configs/population_prior_v1_threshold.yaml`，生成 2160 个 paired threshold virtual worlds。
- 新增 `scripts/analyze_threshold_constraint.py`，与未加 threshold 的 `population_prior_v1_2k` 做 paired diagnostic。

## 结果

- 输出数据：
  - `data/virtual_worlds/population_prior_v1_threshold/`
  - `results/virtual_worlds/population_prior_v1_threshold/summary.csv`
  - `results/ablations/threshold_constraint/`
  - `figures/draft/threshold_constraint_diagnostic_v1.png`
- paired rows: 2160。
- threshold-active fraction: 0.990。
- median strong-state suppression fraction: 0.711。
- state-fraction MAE: 0.0494。
- radius-state fraction MAE: 0.00411。
- global state-fraction shifts:
  - `s2_radical_producing`: -0.0631。
  - `s3_sl_active`: -0.0503。
  - `s4_over_hot_consuming`: -0.000625。
  - suppressed mass is redistributed mainly to `s0_low_activity` and `s1_interfacial_ros` after renormalization。
- threshold-active rows median log10 shifts:
  - SL: -0.449。
  - OH: -0.102。
  - H2O2: -0.022。
  - KI: -0.004。

## 结论

该约束符合方案预期：它不像 energy budget 那样只统一缩放强度，而是选择性压制低于阈值下的强状态 `s2/s3/s4`，因此会改变 latent state decomposition 和 radius-state composition。当前版本仍是 virtual-world 的理想化 soft threshold，不应表述为某个真实反应器的校准空化阈值。

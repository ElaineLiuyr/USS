# Observable Heads Refactor

## 做了什么

- 重构 `src/observables/heads.py`，把原来的单体 `integrate_observables` 公式拆成命名 head：
  - `sl_head`
  - `oh_ta_batch_head`
  - `h2o2_head`
  - `ki_net_oxidation_head`
- 新增 `ObservableHeadConfig`，集中管理 SL/OH/H2O2/KI 的非负权重和 failure-risk damping。
- 保留 `integrate_observables(table)` 的旧接口和输出契约，避免影响已有 virtual worlds、Figure 5、Figure 6 和 head sensitivity 脚本。
- 新增 `integrate_observable_heads(table)`，在原有 macro observables 与 state decomposition 之外返回 component table，便于后续审计和 SI 说明。
- 更新 `src/observables/__init__.py`，导出正式 observable-head 接口。

## 结果

- `py_compile` 通过：
  - `src/observables/__init__.py`
  - `src/observables/heads.py`
  - `scripts/run_population_prior_smoke.py`
  - `scripts/run_head_weight_sensitivity.py`
  - `scripts/plot_observable_decomposition.py`
- `ObservableHeadConfig().validate()` 通过。
- 与重构前实现的 synthetic parity check 通过：
  - `max_obs_rel = 0.000e+00`
  - `max_state_abs = 0.000e+00`

## 当前边界

- 本次只完成 SL、OH/TA batch、H2O2、KI/I3 observable heads 的代码重构和配置化。
- `OH/TA flow RTD head` 仍未正式实现，下一步应新增 `src/observables/oh_flow_head.py` 并接入 Juretic residence-time 检查。

# LABP Formal Closure Modules

## 做了什么

- 新增 `src/models/labp_population.py`，实现 mixture-lognormal `n_theta(x,R0|xi,u)` 参数化。
- 新增 `src/models/labp_states.py`，实现 `pi_theta ∝ pi_phys exp(r_theta)` 的状态修正层和 state-prior KL。
- 扩展 `src/losses/labp_smoke_loss.py`，加入正式 `KL(pi_theta || pi_phys)` 与 `labp_formal_loss`。
- 新增 `src/inference/marginalize_u.py` 和 `scripts/run_nuisance_marginalization_smoke.py`，对 population-prior worlds 做 nuisance marginalization。
- 更新 `src/models/__init__.py` 和 `src/inference/__init__.py`，导出新增模块。

## 结果

- 语法检查通过：
  - `py_compile` 覆盖新增模型、loss、inference 和 smoke 脚本。
- formal LABP module smoke test 通过：
  - mixture-lognormal population head 可输出非负半径密度；
  - state correction 可从 `pi_phys` 和 residual logits 得到归一化 `pi_theta`；
  - KL state-prior loss 可正常反传/计算。
- nuisance marginalization smoke test 通过：
  - 输入 worlds：2160；
  - operating conditions：144；
  - 每个 condition 的 nuisance samples：15；
  - 输出 mean/std/q10/q50/q90 bands。

## 主要输出

- `results/inference/nuisance_marginalization_smoke/worlds_with_state_fractions.csv`
- `results/inference/nuisance_marginalization_smoke/marginalized_conditions.csv`
- `results/inference/nuisance_marginalization_smoke/band_width_summary.csv`
- `results/inference/nuisance_marginalization_smoke/summary.md`

## 关键数值

| value | median band width | p90 band width |
|---|---:|---:|
| `log10_Y_SL` | 5.341 | 13.285 |
| `log10_Y_OH` | 3.418 | 7.141 |
| `log10_Y_H2O2` | 3.145 | 11.492 |
| `log10_Y_KI` | 2.889 | 9.848 |
| `state_fraction_s0_low_activity` | 0.179 | 0.340 |
| `state_fraction_s1_interfacial_ros` | 0.056 | 0.238 |
| `state_fraction_s2_radical_producing` | 0.067 | 0.119 |
| `state_fraction_s3_sl_active` | 0.068 | 0.177 |
| `state_fraction_s4_over_hot_consuming` | 0.00044 | 0.00199 |

## 解释边界

这些 uncertainty bands 是 virtual-world / nuisance-prior spread，不是实验校准后的 coverage interval。当前工作补齐了 Section 9 的正式代码接口；已有 LABP v1/radius closure 训练结果尚未用这些新 formal heads 重新训练。

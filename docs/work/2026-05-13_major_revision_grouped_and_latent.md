# 2026-05-13 Major Revision P0: grouped validation and latent-head consistency

## 做了什么

1. 在 `list.md` 增加 Major Revision 修改计划，按审稿意见拆成 P0/P1。
2. 增加 grouped / out-of-prior split 支持：
   - `scripts/prepare_labp_closure_smoke_data.py` 支持 `holdout_column` split。
   - `scripts/run_labp_grouped_validation.py` 自动创建 leave-frequency、leave-reactor、leave-nuclei folds。
   - `scripts/plot_labp_grouped_validation.py` 生成 grouped validation 汇总图。
3. 运行完整 grouped validation：
   - 8 个 leave-frequency folds。
   - 3 个 leave-reactor folds。
   - 3 个 leave-nuclei-family folds。
4. 补充 latent-to-observable consistency 诊断：
   - `scripts/run_population_prior_smoke.py` 现在额外输出 `radius_state_observable_decomposition.csv`。
   - `scripts/analyze_latent_head_consistency.py` 用预测的 `radius_bin × state` fraction 和固定 radius-state observable-head coefficients 重算 observables。
5. 主文补充 compact state-definition table：
   - 在 `manuscript/elsarticle/labp_manuscript.tex` 的 state-prior 方法段加入 Table `state-definitions`。
   - 明确五个状态是 soft physical priors，不是互斥硬分类。
   - 将 `s4_over_hot_consuming` 写成 rare extreme-collapse stress state。
6. 主文补充 computational-graph 说明：
   - Methods 中明确 v1 是 joint amortized closure，observables 与 latent fractions 并行预测。
   - Results 中报告 latent-to-observable fixed-head substitution 数值，避免把 v1 过度表述为训练时严格 latent-integrated graph。

## 结果

### Grouped / out-of-prior validation

输出：

- `results/labp/grouped_validation/grouped_validation_summary.csv`
- `results/labp/grouped_validation/grouped_validation_observables.csv`
- `results/labp/grouped_validation/grouped_validation_states.csv`
- `results/labp/grouped_validation/summary.md`
- `manuscript/supplementary_tables/grouped_validation_v1.csv`
- `manuscript/supplementary_tables/grouped_validation_v1.md`
- `figures/draft/grouped_validation/grouped_validation_summary.png`

按 fold type 的 test 均值：

| fold type | observable log10 MAE | state MAE | radius-state MAE | correlation distance |
|---|---:|---:|---:|---:|
| leave-frequency | 1.234 | 0.0182 | 0.00491 | 0.172 |
| leave-reactor | 2.019 | 0.0362 | 0.00495 | 0.329 |
| leave-nuclei | 1.157 | 0.0337 | 0.00954 | 0.184 |

关键解释：

- grouped split 明显比 random split 更难。
- held-out reactor type 是最难的 out-of-prior test，说明反应器几何泛化不应被写成强预测能力。
- leave-frequency 在 300-500 kHz 中频区较稳，但 20/40 kHz 和 2 MHz extrapolation 明显更差。
- 这支持把论文改写为 mechanistic closure / interpretability paper，而不是 calibrated experimental predictor。

### Latent-to-observable consistency

输出：

- `data/virtual_worlds/population_prior_v1_2k/radius_state_observable_decomposition.csv`
- `results/labp/latent_head_consistency/metrics.csv`
- `results/labp/latent_head_consistency/metrics_by_observable.csv`
- `results/labp/latent_head_consistency/correlation_distance.csv`
- `results/labp/latent_head_consistency/predictions_recomputed.csv`
- `results/labp/latent_head_consistency/summary.md`
- `manuscript/supplementary_tables/latent_head_consistency_v1.csv`
- `manuscript/supplementary_tables/latent_head_consistency_v1.md`
- `figures/draft/latent_head_consistency_v1.png`

test split summary：

| method | mean log10 MAE | mean log10 RMSE | mean R2 | corr distance |
|---|---:|---:|---:|---:|
| direct predicted observables | 0.533 | 1.163 | 0.932 | 0.149 |
| latent recomputed with fixed oracle head coefficients | 0.102 | 0.481 | 0.988 | 0.124 |
| true components recomputed | 4.49e-7 | 5.44e-7 | 1.000 | 0.023 |

关键解释：

- 当前 LABP v1 训练实现仍是 joint amortized closure：observables 和 latent fractions 是并行预测，不是训练时严格由 predicted latent integral 生成。
- 但 predicted radius-state fractions 携带足够的 observable 信息；在固定 single-bubble/head coefficient field 下，latent recomputation 能较好重构 virtual observables。
- 论文中应诚实写为 consistency diagnostic / oracle fixed-head substitution，不能声称当前 v1 已是完全 differentiable latent-integrated computational graph。

## 下一步

按 Major Revision 顺序，下一项应修改主文：

1. 补充 single-bubble/proxy 方法可复现性。
2. 加入 Keller--Miksis 方程、gas/thermal assumptions、cycles/tolerances、failure handling。
3. 把 OH/H2O2/SL/interface/reducing proxy equations 放到主文或 SI 中并列出 per-target surrogate errors。

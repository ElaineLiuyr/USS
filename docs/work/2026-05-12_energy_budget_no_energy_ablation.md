# Energy Budget Diagnostic and No-Energy Ablation

## 做了什么

- 新增 `src/constraints/energy.py`，把 virtual-world 中的 population-integrated absorbed-energy proxy 与 available acoustic-energy proxy 对比。
- 扩展 `scripts/run_population_prior_smoke.py`，当 absorbed proxy 超过 available proxy 时统一缩放 `n_density_m3_m`。
- 新增两个 paired configs：
  - `configs/population_prior_v1_energy_budget.yaml`
  - `configs/population_prior_v1_no_energy.yaml`
- 分别生成 energy-budget 与 no-energy virtual worlds，并用 `scripts/analyze_energy_budget_ablation.py` 做配对诊断。

## 运行结果

- Paired worlds: 2160。
- Budget-active worlds: 414，占 19.17%。
- Uncapped budget ratio:
  - median = 0.0516
  - p90 = 3.827
  - p99 = 45.046
  - max = 219.343
- Energy-budget scale:
  - median = 1.0
  - min = 0.00456

## No-Energy 消融结果

在 budget-active worlds 中，去掉 energy cap 后的 median log10 shift 为：

| Observable | Median log10 shift | P90 log10 shift |
|---|---:|---:|
| SL | 0.623 | 1.479 |
| OH | 0.623 | 1.479 |
| H2O2 | 0.549 | 1.399 |
| KI | 0.054 | 1.161 |

Correlation-matrix distance 较小：

- Frobenius distance = 0.0206
- Mean absolute error = 0.00377

Latent fraction 变化近似为 0：

- State-fraction MAE = 4.94e-18
- Radius-state fraction MAE = 4.23e-19

## 解释

当前 v1 energy budget 是 magnitude constraint：它在超预算 worlds 中约束总 population density 和 observables 的绝对量级，防止高密度/高压组合产生无物理约束的放大。

它不会改变 state fractions，因为 v1 采用对整个 world 的统一缩放。这个结果符合预期：energy budget 在当前版本中用于证明总量约束不是装饰模块，但不承担解释 state composition 的角色。

## 产物

- `results/ablations/no_energy/summary.md`
- `results/ablations/no_energy/paired_macro_metrics.csv`
- `results/ablations/no_energy/observable_shift_by_subset.csv`
- `results/ablations/no_energy/energy_budget_quantiles.csv`
- `results/ablations/no_energy/correlation_metrics.csv`
- `results/ablations/no_energy/state_fraction_metrics.csv`
- `results/ablations/no_energy/radius_fraction_metrics.csv`
- `results/ablations/no_energy/pressure_trend_metrics.csv`
- `figures/draft/no_energy_budget_ablation_v1.png`

## 下一步

- no-energy ablation 已加入 Figure 6 内部验证总图和总表。
- 正文和 SI 中继续保持限制说明：该 energy budget 是 virtual prior-world diagnostic，不是特定反应器的校准声功率闭合。

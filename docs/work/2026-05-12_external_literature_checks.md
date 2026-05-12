# External Literature Model-Checking v1

## 做了什么

- 新增外部验证指标工具：`src/validation/literature_metrics.py`。
- 新增并细化 SCL correlation-only proxy：`src/observables/scl_check.py`。
- 新增脚本：`scripts/run_literature_model_checks.py`。
- 使用已有 virtual worlds 与文献提取表运行外部 model-checking。

## 输入

- Kanthale 2008 approximate digitization: `data/literature/kanthale_2008.csv`
- RSC 2025 reported correlations: `data/literature/extracted/rsc_2025_reported_correlations.csv`
- LABP prior worlds: `data/virtual_worlds/population_prior_v1_2k/`
- Juretic 2015 main table: `data/literature/juretic_2015.csv`

## 输出

- `results/literature/summary.md`
- `results/literature/kanthale/kanthale_model_check_points.csv`
- `results/literature/kanthale/kanthale_model_check_metrics.csv`
- `results/literature/rsc_2025/correlation_pair_comparison.csv`
- `results/literature/rsc_2025/correlation_metrics.csv`
- `results/literature/rsc_2025/scl_proxy_sensitivity.csv`
- `results/literature/rsc_2025/scl_proxy_variants.csv`
- `results/literature/juretic/juretic_model_check_points.csv`
- `results/literature/juretic/juretic_model_check_metrics.csv`
- `results/literature/juretic/juretic_energy_bin_comparison.csv`
- `results/literature/juretic/juretic_fig6_flow_points.csv`
- `results/literature/juretic/juretic_flow_rate_metrics.csv`
- `results/literature/juretic/juretic_flow_rate_pivot.csv`
- `figures/draft/Fig7_external_literature_checks_v1.png`
- `figures/draft/Fig7_external_literature_checks_v1.pdf`
- `figures/draft/juretic_fig6_flow_rate_rtd_proxy_v1.png`
- `figures/draft/juretic_fig6_flow_rate_rtd_proxy_v1.pdf`

## 主要结果

Kanthale 2008:

- SL global Spearman = 0.963, normalized RMSE = 0.351。
- H2O2 global Spearman = 0.898, normalized RMSE = 0.189。
- SL peak power 与模型 peak power 均为 19.5 W。
- H2O2 模型 peak power 为 15 W，实验 digitized peak 为 29 W。

RSC 2025:

- selected SCL proxy variant: `population_fraction_v2`。
- Pearson pair MAE = 0.240，matrix Frobenius distance = 1.238。
- Spearman pair MAE = 0.183，matrix Frobenius distance = 0.962。
- 旧版 `flux_v1` 的 Spearman distance = 1.447，且 SCL-H2O2 = 0.998、SCL-total ROS = 0.999，明显过强相关。
- `population_fraction_v2` 的 SCL-H2O2 = 0.679、SCL-total ROS = 0.682；它不能完全复现实验中的弱相关，但已避免把 SCL 简化为 bulk oxidant flux。
- `inverse_radius_v2` 能给出更弱的 SCL-H2O2/SCL-ROS 相关，但会低估 SCL-SL 相关性，因此当前保留 sensitivity 表而不把单一 SCL proxy 写成定量结论。

Juretic 2015:

- `data/literature/juretic_2015.csv` 已加入 Fig. 9 和 Fig. 6 近似数字化数据。
- Batch median 2-HTA = 720 nmol/L；continuous-flow median 2-HTA = 117.5 nmol/L。
- Batch/flow median ratio = 6.13。
- 同 energy-density bins 中 batch > flow 的比例 = 4/4。
- Fig. 6 flow rate vs 2-HTA Spearman = -0.916。
- Fig. 6 residence proxy `1 / flow_rate` vs 2-HTA Spearman = 0.916。
- 同一 amplitude 下 lower-flow/higher-residence 点高于 higher-flow 点的比例 = 24/24。
- 后续已实现 reduced-order OH/TA flow RTD head；Juretic Fig. 6 仍只能作为 mean-residence proxy 检查，因为文献没有给出逐点 RTD。

## 结论

- Kanthale 趋势检查可以作为当前模型外部支持，但声功率到声压的映射仍是理想化近似。
- RSC 相关矩阵检查支持对 SCL 采用独立的 interfacial-state proxy，而不是简单使用 s1 的 OH/H2O2 绝对通量。
- 该 SCL proxy 仍只用于外部相关性检查，不作为主训练目标或绝对强度预测。
- Juretic Fig. 9 已支持 batch > flow 的外部趋势检查；Fig. 6 已支持 flow-rate/residence proxy 检查。当前 formal flow head 是 reduced-order/proxy head，严格校准验证仍需补充 residence-time distribution 数据。

## 复现命令

```bash
conda run -n SNN python scripts/run_literature_model_checks.py
```

# Juretic 2015 Fig. 6 Flow-Rate / Residence Proxy Check

## 做了什么

- 近似数字化 Juretic 2015 Fig. 6 的 continuous-flow 2-HTA/OH 数据。
- 修正 `data/literature/juretic_2015.csv` 中 Fig. 6 行的 `flow_rate_L_min` 列位。
- 扩展 `scripts/run_literature_model_checks.py`，同时输出 Fig. 9 batch/flow 检查和 Fig. 6 flow-rate/residence proxy 检查。
- 生成单独的 Fig. 6 flow-rate/residence proxy 图。

## 输入

- `data/literature/digitization_crops/juretic_2015_fig6_flow.png`
- `data/literature/juretic_2015.csv`

## 输出

- `results/literature/juretic/juretic_fig6_flow_points.csv`
- `results/literature/juretic/juretic_flow_rate_metrics.csv`
- `results/literature/juretic/juretic_flow_rate_pivot.csv`
- `results/literature/juretic/notes.md`
- `figures/draft/juretic_fig6_flow_rate_rtd_proxy_v1.png`
- `figures/draft/juretic_fig6_flow_rate_rtd_proxy_v1.pdf`

## 主要结果

- Digitized Fig. 6 rows: 16 continuous-flow points。
- Flow rate vs 2-HTA Spearman = -0.916。
- Residence proxy `1 / flow_rate` vs 2-HTA Spearman = 0.916。
- Within-amplitude residence proxy Spearman = 1.0 for 3, 6, 9 and 12 um amplitudes。
- Lower-flow/higher-residence points exceed higher-flow points in 24/24 same-amplitude pair comparisons。
- Peak amplitudes by flow rate:
  - 0.3 L/min: 6 um, 372 nmol/L。
  - 1.0 L/min: 9 um, 166 nmol/L。
  - 2.1 L/min: 9 um, 98 nmol/L。
  - 3.3 L/min: 12 um, 68 nmol/L。

## 解释

Fig. 6 支持 Juretic 2015 中 continuous-flow OH formation 与 volumetric flow rate 负相关、与 residence-time proxy 正相关的趋势。因此，当前外部验证不再只依赖 Fig. 9 的 batch > flow 排序，也能支持论文中“OH/TA flow head 需要 residence-time 信息”的机制主张。

这仍不是完整 RTD head 验证，因为逐点 residence-time distribution 没有在文献图中给出。当前只能使用 `1 / flow_rate` 作为 residence proxy。

## 复现命令

```bash
conda run -n SNN python scripts/run_literature_model_checks.py
```

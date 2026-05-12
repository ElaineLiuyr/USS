# Juretic 2015 Digitization and Figure 7 Update

## 做了什么

- 近似数字化 Juretic 2015 Fig. 9 的 batch vs continuous-flow 2-HTA/OH 数据。
- 更新 `data/literature/juretic_2015.csv`。
- 扩展 `scripts/run_literature_model_checks.py`，加入 Juretic batch/flow trend check。
- 更新 Figure 7，加入 Juretic batch/flow OH panel 和 SCL proxy sensitivity panel。
- 后续已补充 Fig. 6 flow-rate/residence proxy 检查，见 `docs/work/2026-05-12_juretic_fig6_rtd_proxy.md`。

## 输入

- `data/literature/digitization_crops/juretic_2015_fig9_batch_flow_energy.png`
- `docs/references/text/1-s2.0-S1350417714002302-main.txt`

## 输出

- `data/literature/juretic_2015.csv`
- `results/literature/juretic/juretic_model_check_points.csv`
- `results/literature/juretic/juretic_model_check_metrics.csv`
- `results/literature/juretic/juretic_energy_bin_comparison.csv`
- `results/literature/juretic/notes.md`
- `figures/draft/Fig7_external_literature_checks_v1.png`
- `figures/draft/Fig7_external_literature_checks_v1.pdf`

## 主要结果

- Digitized Fig. 9 rows: 17 batch points and 12 continuous-flow points.
- Batch median 2-HTA = 720 nmol/L。
- Continuous-flow median 2-HTA = 117.5 nmol/L。
- Batch/flow median OH ratio = 6.13。
- Batch/flow max OH ratio = 3.95。
- Same-energy-bin ordering: batch > flow in 4/4 paired bins。
- Batch energy-vs-OH Spearman = 0.958。
- Continuous-flow energy-vs-OH Spearman = 0.876。

## 解释

这些结果支持 Juretic 2015 的外部趋势结论：在相近 energy density 下，batch system 的 2-HTA/OH signal 高于 continuous-flow system。

Fig. 9 本身仍不是完整 RTD flow-head 验证，因为它不包含逐点 residence time。当前已通过 Fig. 6 补充 flow-rate/residence proxy 检查；严格 RTD head 仍需要 chamber-volume/RTD 细节或自有实验。

## 复现命令

```bash
conda run -n SNN python scripts/run_literature_model_checks.py
```

# 2026-05-13 External Checks Mapping Revision

## 做了什么

- 新增 `scripts/summarize_external_check_mapping.py`，将 Kanthale power-pressure mapping、one-point calibration 和 RSC SCL proxy sensitivity 汇总为可审计表。
- 重新运行 `scripts/run_literature_model_checks.py` 和 mapping audit。
- 更新主文 `manuscript/elsarticle/labp_manuscript.tex` 的 external model-checking 方法与结果段。
- 更新 `manuscript/supplementary_information_draft_v0.md`，新增 Kanthale mapping、one-point calibration 和 RSC summary-statistic correlation check 说明。
- 更新 `manuscript/figure_captions_v0.md` 和 `docs/submission_claim_audit.md`。

## 结果

### Kanthale mapping

- reactor proxy: `standing_wave`。
- reported power range: `2.4-29 W`。
- virtual pressure range: `0.12-0.80 MPa`。
- pressure grid: `0.12, 0.20, 0.35, 0.50, 0.65, 0.80 MPa`。
- mapping rule:

```text
P_map = P_min + clip((W-W_min)/(W_max-W_min),0,1)*(P_max-P_min)
```

然后选择最近的 virtual pressure grid。

- frequency mapping:
  - 213 kHz -> 150 kHz
  - 355 kHz -> 300 kHz
  - 647 kHz -> 500 kHz
  - 1056 kHz -> 1000 kHz

### Kanthale one-point calibration

- one-point calibration 只作为 raw-scale diagnostic。
- 每个 observable-frequency series 单独取一个 scale。
- calibration point 是按 digitized power 升序排列后的第一个 finite positive experimental/model pair。
- primary metrics 仍是 normalized trend metrics。

### RSC 2025

- 明确改为 summary-statistic correlation check。
- 只使用 Fig. 15 reported Pearson/Spearman correlations，不声称 114 setting-level validation。
- default display SCL proxy 为 `population_fraction_v2`，即相对 `s1_interfacial_ros` population fraction。
- 所有 7 个 predefined SCL proxy variants 均已报告 sensitivity。
- selected proxy:
  - Spearman pair MAE `0.183`
  - Spearman Frobenius distance `0.962`
- all proxy variants:
  - Spearman pair MAE range `0.183-0.400`
  - SCL Spearman proxy-envelope inclusion `4/4`
  - Pearson pair MAE range `0.215-0.353`
  - SCL Pearson proxy-envelope inclusion `3/4`

## 输出

- `results/literature/external_mapping_audit/summary.md`
- `results/literature/external_mapping_audit/*.csv`
- `manuscript/supplementary_tables/external_check_mapping_audit_v1.md`
- `manuscript/supplementary_tables/external_check_mapping_audit_v1.csv`
- 更新后的 `results/literature/summary.md`

## 解释

这次修改解决了审稿人对 external checks 可审计性的质疑。Kanthale 不再只是“idealized pressure mapping”的模糊表述；RSC 2025 也不再像 data-level validation，而是明确的 reported-correlation summary check，并报告全部 SCL proxy sensitivity。

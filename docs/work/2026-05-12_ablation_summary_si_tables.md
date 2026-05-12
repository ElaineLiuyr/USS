# Ablation Summary and SI Tables

## 做了什么

- 新增 `scripts/build_ablation_summary.py`，从现有结果表自动汇总内部验证、机制消融和 head sensitivity。
- 生成 `results/ablations/summary.md` 和 `results/ablations/summary.csv`。
- 生成 SI 表目录 `manuscript/supplementary_tables/`，包含 internal validation summary、claim-evidence summary 和 head-weight sensitivity 表。
- 更新 `manuscript/supplementary_information_draft_v0.md`，加入 internal validation and sensitivity tables 入口。
- 更新 `list.md` 中“检查所有消融是否支撑主张”的状态。

## 结果

- `results/ablations/summary.md` 已包含 10 条 claim-evidence 行：
  - LABP latent decomposition；
  - direct ML 不是机制解释；
  - single scalar activity 不充分；
  - representative single bubble 不充分；
  - shielding 机制；
  - dynamic radius redistribution；
  - energy budget magnitude constraint；
  - threshold state-composition constraint；
  - head-weight sensitivity；
  - simulation-trained / literature-checked limitation。
- SI 表文件：
  - `manuscript/supplementary_tables/internal_validation_sensitivity_v1.md`
  - `manuscript/supplementary_tables/internal_validation_summary_table_v1.csv`
  - `manuscript/supplementary_tables/claim_evidence_summary_v1.csv`
  - `manuscript/supplementary_tables/head_weight_*_v1.csv`

## 结论

内部验证证据已经从分散的图表和消融结果整理成一个投稿前可审计的证据包。下一步可以做 claim audit，检查主文是否严格匹配这些证据边界。

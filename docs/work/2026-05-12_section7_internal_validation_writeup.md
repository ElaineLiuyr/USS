# Section 7 Internal Validation Writeup

## 做了什么

- 扩写 `manuscript/labp_manuscript_draft_v0.md` 的内部验证与消融结果段。
- 将 Figure 6 和 `internal_validation_summary_table` 的结果转成正文叙述。
- 同步更新 abstract v0、highlights、contribution wording 和 current writing gaps。
- 更新 `list.md` 中 Section 7 写作状态。

## 写入正文的关键判断

- State-resolved LABP 的 held-out observable log10 MAE 为 0.634，state-fraction MAE 为 0.0107。
- Radius-binned LABP 的 observable log10 MAE 为 0.533，radius-state MAE 为 0.00149。
- Direct MLP 的 observable MAE 接近 LABP，但没有 latent state/radius decomposition，因此不能解释 observable 来源。
- Tree/Pi-like baseline 的 observable MAE 为 0.707，无 latent decomposition。
- Representative single-bubble baseline 的 observable MAE 为 3.660，说明一个代表性单泡不能解释 population-level magnitude variation。
- Single-scalar activity ablation 的 observable MAE 为 1.381，correlation-matrix distance 为 0.938，支持多 observable 不能压缩为一个 activity scalar。
- No-shielding、fixed-distribution 和 no-energy 三个机制消融分别约束：
  - acoustic feedback / shielding；
  - dynamic radius redistribution；
  - energy-budget magnitude control。

## 结果

当前 manuscript 已经具备可以继续打磨的内部验证结果段。后续重点应是语言压缩、与 Figure 6 caption 对齐，以及根据目标期刊风格调整段落长度。

## 产物

- `manuscript/labp_manuscript_draft_v0.md`
- `list.md`
- `log_work.md`

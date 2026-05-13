# 2026-05-13 Reduced-Chemistry Wording Revision

## 做了什么

- 修改 `manuscript/elsarticle/labp_manuscript.tex`，把 reduced-chemistry sensitivity 明确定位为 chemical-mechanism sensitivity stress test。
- 在主文加入 residual correction 的训练范围、test 性能、target clipping 和 corrected phase-map large-shift 结果。
- 修改 `manuscript/supplementary_information_draft_v0.md`，增加 `S2.5 Reduced Air-Chemistry Residual Stress Test`。
- 更新 `manuscript/figure_captions_v0.md` 和 `docs/submission_claim_audit.md`，避免把 reduced-chemistry correction 写成 OH/H2O2 head validation。

## 结果

- residual correction 使用 1084 个代表点；排除 2 个 reduced-chemistry failure 后使用 1082 行。
- residual target 为 clipped log-space residual，clip range 为 `[-80, 25]`。
- test residual performance:
  - OH: delta MAE `13.18`，delta RMSE `18.21`，R2 `0.641`。
  - H2O2: delta MAE `17.30`，delta RMSE `23.08`，R2 `0.323`。
  - red: delta MAE `13.21`，R2 `0.639`。
  - consume: delta MAE `19.15`，R2 `-0.007`。
- representative-set median reduced-minus-low residual:
  - OH: `-21.86` log10 units。
  - H2O2: `-42.32` log10 units。
- corrected phase-map median predicted shift:
  - OH: `-78.26` log10 units。
  - H2O2: `-78.05` log10 units。
- OH/H2O2 peak locations changed in `4/5` frequency groups; median absolute pressure shift `0.167 MPa`。

## 解释

这些结果支持的主张是：化学机制选择会显著移动 OH/H2O2 的相图最优区间。它们不支持“reduced-chemistry sensitivity 已验证 OH/H2O2 observable heads”或“corrected maps 是校准绝对产率”的表述。

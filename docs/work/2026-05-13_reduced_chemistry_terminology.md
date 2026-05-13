# 2026-05-13 Reduced-Chemistry Terminology Pass

## 做了什么

- 将主文、SI、figure captions、`result.md`、`list.md`、`exp_plan.md`、claim audit 和相关生成脚本文本中的原高保真化学表述统一降级为：
  - `reduced-chemistry sensitivity module`
  - `reduced air-chemistry residual stress test`
  - `reduced-chemistry residual correction`
- 保留 `high_fidelity` 文件名、配置键和 Python API 名称，避免破坏已有数据路径和复现入口。
- 重新生成相关摘要和图表：
  - `results/high_fidelity/mechanism_sensitivity.md`
  - `results/high_fidelity/corrected_phase_maps_summary.md`
  - `results/ablations/no_hf_correction/phase_map_peak_shift.md`
  - `results/ablations/summary.md`
  - `manuscript/supplementary_tables/internal_validation_sensitivity_v1.md`
  - `results/labp/v1_v2_comparison/summary.md`
- 重新运行 `scripts/reproduce_all.py` artifact 复现入口。
- 重新编译 Elsevier LaTeX 主文。

## 结果

- 术语扫描中，面向读者的原过强英文表述已清空。
- 剩余 `high_fidelity` 只作为历史文件名、数据路径、配置键或 API 名称存在。
- `reproduce_all.py` 运行通过：16/16 steps ok。
- `labp_manuscript.pdf` 编译成功，仍有既有 table underfull/overfull warnings，未出现 missing figure、unresolved citation 或编译失败。

## 结论

当前稿件不再暗示已完成完整热传导、蒸发冷凝、气液传质和 detailed reaction-network calibration。OH/H2O2 相关 corrected maps 只支持“化学机制选择会移动最优区间”的机制敏感性主张，不支持绝对产率验证。

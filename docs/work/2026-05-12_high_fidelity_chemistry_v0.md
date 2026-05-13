# 2026-05-12 Reduced Air-Chemistry Sensitivity v0

## 做了什么

- 编写 reduced air-chemistry sensitivity 设计文档：`docs/high_fidelity_chemistry.md`。
- 新增 reduced air chemistry solver：`src/chemistry/high_fidelity.py`。
- 新增代表点采样配置：`configs/high_fidelity_points.yaml`。
- 新增代表点采样脚本：`scripts/prepare_high_fidelity_points.py`。
- 新增 reduced-chemistry 代表点运行脚本：`scripts/run_high_fidelity_points.py`。
- 新增 reduced-vs-low 机制敏感性分析脚本：`scripts/analyze_high_fidelity_v0.py`。
- 修正 `scripts/audit_no_hf_correction_ablation.py`，使 no-HF 审计检查 residual correction artifact，而不是任意 reduced-chemistry target 数据。

## 结果

### 反应网络

v0 reduced network 显式包含：

- `H2O`, `O2`, `N2`
- `H`, `O`, `OH`, `HO2`, `N`
- `H2O2`
- `NO`, `NO2`

反应网络覆盖水蒸气解离、O2/N2 解离、OH/HO2/H2O2 通道和 NOx 通道。当前版本用于 correction target，不作为绝对声化学产率模型。

### 代表点采样

输出：

- `data/single_bubble/high_fidelity_points_v0.csv`
- `results/high_fidelity/high_fidelity_points_v0_summary.csv`

共选出 `1084` 个代表点：

| stratum | count | 作用 |
|---|---:|---|
| over_hot_dominant_all | 14 | 全部 s4 dominant over-hot 点 |
| high_temperature_tail | 180 | 高温尾部，median Tmax 4519 K |
| radical_producing_dominant | 220 | s2 radical-producing 区 |
| sl_active_dominant | 220 | s3 SL-active 区 |
| threshold_mixed_strong_states | 220 | threshold / mixed-state 区 |
| high_pressure_tail | 100 | 高压尾部 |
| low_activity_control | 80 | 低活性对照 |
| interfacial_ros_control | 50 | 界面 ROS 对照 |

### High-fidelity v0 运行

输出：

- `data/single_bubble/high_fidelity_v0.csv`
- `data/single_bubble/high_fidelity_failures.csv`
- `results/high_fidelity/high_fidelity_v0_summary.csv`

运行结果：

- rows: `1084`
- reduced-chemistry failure: `2`
- failure fraction: `0.00185`
- inactive chemistry-window fraction: `0.2435`
- throughput: `32.8 rows/s` with 4 workers

两个 failure 都来自 KM re-integration overflow，已写入 `high_fidelity_failures.csv`。

### 机制敏感性

输出：

- `results/high_fidelity/mechanism_sensitivity.md`
- `results/high_fidelity/mechanism_sensitivity.csv`
- `figures/draft/high_fidelity_v0_sensitivity.png`

总体结果：

- median `Delta_log10_OH_high_minus_low`: `-21.86`
- median `Delta_log10_H2O2_high_minus_low`: `-42.32`
- Spearman low-vs-high OH: `0.565`
- Spearman low-vs-high H2O2: `0.566`

解释：

reduced air-chemistry sensitivity 与 low-fidelity smooth proxy 之间存在数量级差异，说明不能直接替换现有 low-fidelity outputs；下一步应该训练 residual correction model，并用 corrected phase maps 检查 OH/H2O2 optimum 是否偏移。

## 后续

下一步建议：

1. 训练 `residual_correction` 模型，预测 `Delta_log10_OH` 和 `Delta_log10_H2O2`。
2. 用 correction model 生成 corrected phase maps。
3. 重新运行 no-HF correction paired ablation，检查 OH/H2O2 optimum shift。

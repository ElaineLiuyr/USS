# 2026-05-12 Residual Correction and Corrected Phase Maps

## 做了什么

- 新增 residual correction 模块：`src/models/residual_correction.py`。
- 新增训练配置：`configs/residual_correction_v0.yaml`。
- 新增训练脚本：`scripts/train_residual_correction.py`。
- 训练 clipped log-space residual model，学习：

```text
log10(q_high + eps) = log10(q_low + eps) + Delta_theta(x)
```

- 新增 corrected phase-map 应用脚本：`scripts/apply_residual_correction_phase_maps.py`。
- 新增 no reduced-chemistry correction phase-map peak shift 分析：`scripts/analyze_no_hf_correction_phase_map_shift.py`。
- 更新内部验证总证据表，使 reduced-chemistry correction 项从“不可运行审计”变为 phase-map 层面的配对检查。

## 结果

### Residual correction v0

输出：

- `results/high_fidelity/residual_correction_v0/summary.md`
- `results/high_fidelity/residual_correction_v0/metrics.csv`
- `models/residual_correction/residual_correction_v0.joblib`

训练数据：

- reduced-chemistry v0 rows after filtering failures: `1082`
- target clip range: `[-80, 25]`

主目标 test 指标：

| target | test ΔMAE | test ΔRMSE | test ΔR² |
|---|---:|---:|---:|
| OH | 13.18 | 18.21 | 0.641 |
| H2O2 | 17.30 | 23.08 | 0.323 |

解释：

OH residual model 已有可用的机制敏感性预测能力；H2O2 residual model 较弱，只适合当前 v0 corrected map 的敏感性展示，不适合强定量结论。

### Corrected phase maps

输出：

- `data/single_bubble/phase_maps_multifrequency_corrected.csv`
- `results/high_fidelity/corrected_phase_maps_summary.csv`
- `results/high_fidelity/corrected_phase_maps_summary.md`
- `figures/draft/Fig2_phase_maps_corrected.png`
- `figures/draft/Fig2_phase_maps_corrected.pdf`

总体结果：

- median predicted Δlog10 OH: `-78.26`
- median predicted Δlog10 H2O2: `-78.05`
- state changed fraction after replacing OH/H2O2 proxies: `0.03`

### No reduced-chemistry correction phase-map peak shift

输出：

- `results/ablations/no_hf_correction/phase_map_peak_shift.md`
- `results/ablations/no_hf_correction/phase_map_peak_shift.csv`
- `results/ablations/no_hf_correction/phase_map_peak_shift_summary.csv`

关键结果：

- OH: corrected peak location changed in `0.8` of frequency groups.
- H2O2: corrected peak location changed in `0.8` of frequency groups.
- median absolute pressure shift: `0.167 MPa` for both OH and H2O2.

解释：

reduced air-chemistry v0 residual correction can shift the single-bubble optimum region. This supports keeping reduced-chemistry correction as a mechanism-sensitivity module, but the corrected maps should not be presented as calibrated absolute yield predictions.

## 注意事项

- 当前 target clipping 是必要的，因为 reduced-chemistry v0 与 smooth low-fidelity proxy 的差异跨越极大数量级。
- Corrected phase maps 是 sensitivity visualization。
- 如果要写进主文，应使用谨慎表述：“correction can shift predicted optimum regions”，而不是“reduced-chemistry model predicts true optimum”。

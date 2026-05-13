# 2026-05-12 Internal Validation P1 Completion

## 做了什么

- 新增 `scripts/analyze_free_states_ablation.py`，用 observable-only 的 5-component NMF 做 freely learned states 诊断。
- 新增 `scripts/analyze_no_rtd_ablation.py`，用 Juretic Fig. 6 连续流 OH 数据做 no-RTD 消融。
- 新增 `scripts/audit_no_hf_correction_ablation.py`，检查当前 v1 是否具备 reduced-chemistry correction 配对消融条件。
- 更新 `scripts/build_ablation_summary.py`，把 free states、no-RTD、no-HF 审计加入内部验证总证据表和 SI 表。
- 更新 `list.md` 中“内部验证与消融”的剩余 P1 项。

## 结果

### Freely learned states

输出目录：`results/ablations/free_states/`

关键结果：

- 自由 NMF 对 4 个 macroscopic observables 的 scaled-log reconstruction RMSE 为 `0.0006`。
- 但自由 components 与 physics-defined states 的 median component-physics cosine 只有 `0.621`。
- matched state-weight MAE 为 `0.237`。
- 与 physics-dominant state 的 ARI 为 `0.036`。
- 随机种子之间的 pairwise free-label ARI 为 `0.378`。

解释：

自由 latent components 可以重构 observable，但不等于恢复了物理可解释气泡状态。这个结果支持使用 physics-defined state prior，而不是让 latent state 完全自由命名。

### No RTD flow OH

输出目录：`results/ablations/no_rtd/`

关键结果：

- Juretic Fig. 6 同振幅、不同流量配对数：`24`。
- 实验中 lower flow / longer residence 给出更高 OH 的比例：`1.000`。
- RTD/residence proxy strict ordering accuracy：`1.000`。
- no-RTD amplitude-only strict ordering accuracy：`0.000`。
- no-RTD tie-aware score：`0.500`。
- Spearman amplitude-only vs OH：`0.218`。
- Spearman residence proxy vs OH：`0.916`。

解释：

忽略 residence/flow 后，同一振幅下的连续流 OH 排序无法被区分。这支持在 OH/TA flow 检查中保留 RTD/residence proxy，但仍需声明它不是校准后的完整 RTD head。

### No reduced-chemistry correction

输出目录：`results/ablations/no_hf_correction/`

关键结果：

- reduced-chemistry correction artifact count：`0`。
- 当前状态：`not_applicable_in_v1`。
- `can_measure_oh_h2o2_optimum_shift = False`。

解释：

当前 v1 没有 reduced-chemistry residual correction，因此不能运行“去掉 reduced-chemistry correction 后 OH/H₂O₂ optimum 是否偏移”的配对消融。该项应写成 v1 限制和后续工作，而不是伪造为已完成的机制结果。

## 生成文件

- `results/ablations/free_states/summary.md`
- `results/ablations/free_states/summary_metrics.csv`
- `results/ablations/free_states/seed_metrics.csv`
- `results/ablations/free_states/component_state_alignment.csv`
- `figures/draft/free_states_ablation_v1.png`
- `results/ablations/no_rtd/summary.md`
- `results/ablations/no_rtd/no_rtd_metrics.csv`
- `results/ablations/no_rtd/same_amplitude_pair_ordering.csv`
- `figures/draft/no_rtd_flow_oh_ablation_v1.png`
- `results/ablations/no_hf_correction/summary.md`
- `results/ablations/no_hf_correction/status.csv`
- `results/ablations/summary.md`
- `manuscript/supplementary_tables/internal_validation_sensitivity_v1.md`

## 后续注意

- `freely learned states` 当前是可识别性诊断，不是完整 state-conditioned free-latent model。论文中应避免写成“训练了一个完全自由状态的同构替代模型”。
- `no_hf_correction` 不能作为支持 reduced-chemistry correction 必要性的证据，只能作为限制说明。
- 如果之后实现 reduced-chemistry residual correction，需要重新打开 no-HF paired ablation。

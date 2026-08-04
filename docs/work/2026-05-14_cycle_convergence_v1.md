# 2026-05-14 cycle_convergence_v1

## 做了什么

- 新增 `configs/cycle_convergence_v1.yaml` 和 `scripts/analyze_cycle_convergence.py`。
- 从多频 phase maps 和正式 100k low-fidelity 数据集中选取 34 个代表点，覆盖 `s0-s4`，并加密 `s2` radical-producing 与 `s4` overheated/oxidant-consuming 区域。
- 对每个代表点分别运行 4、8、12 个 acoustic cycles，保持最后 3 个 cycles 作为分析窗口。
- 输出 cycle-convergence 长表、pairwise 误差表、汇总表、SI 表和图。
- 将诊断纳入 `configs/reproduce_all.yaml`、SI、figure captions、主文限制表述和 ToDoList。
- 重新打包 review artifact，并在 clean clone 中解压后运行 `reproduce_all --check-only`。

## 结果

- 34 个代表点、102 次 KM rerun 均无 solver failure。
- 以 12 cycles 为参考，4 vs 12 和 8 vs 12 的总体 dominant-state match fraction 均为 0.8529。
- 按 source state 看，`s0_low_activity`、`s1_interfacial_ros`、`s3_sl_active`、`s4_over_hot_consuming` 的 match fraction 均为 1.000。
- `s2_radical_producing` 的 match fraction 为 0.375，说明 radical-producing 边界案例对周期数敏感。
- 中位特征差异很小；较大的 p90 log-proxy 差异主要来自 near-threshold / near-floor proxy 值。

## 结论

当前四周期协议可以支撑 broad low-fidelity phase-map construction，但不能把 `s2` radical-producing 边界当作 sharply classified regime。主文和 SI 已按这个结论做了保守表述。

## 主要文件

- `configs/cycle_convergence_v1.yaml`
- `scripts/analyze_cycle_convergence.py`
- `data/single_bubble/cycle_convergence_v1_cases.csv`
- `results/single_bubble/cycle_convergence_v1/summary.md`
- `figures/draft/cycle_convergence_v1.png`
- `manuscript/supplementary_tables/cycle_convergence_v1.md`

## 检查

- `conda run -n SNN python scripts/reproduce_all.py --config configs/reproduce_all.yaml --only cycle_convergence` 通过。
- `conda run -n SNN python scripts/reproduce_all.py --config configs/reproduce_all.yaml --check-only` 通过，18 个复现步骤均为 ok。
- `pdflatex -> bibtex -> pdflatex -> pdflatex` 编译通过。
- 本地 clean-clone + 解压 `release_artifacts/uss_review_artifacts_v1.tar.gz` + `reproduce_all --check-only` 通过，git dirty 为 false。

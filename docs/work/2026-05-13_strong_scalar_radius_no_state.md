# 2026-05-13 Strong scalar and radius no-state baselines

## 做了什么

1. 增加 stronger scalar baseline：
   - `src/models/labp_closure.py` 新增 `SingleScalarFlexibleDecoderClosureMLP`；
   - `scripts/train_labp_closure_smoke.py` 支持 `single_scalar_flexible`；
   - 新增配置 `configs/labp_closure_v1_single_scalar_flexible.yaml`；
   - 训练输出到 `results/ablations/strong_scalar/flexible_decoder/`。
2. 增加 oracle PCA scalar bottleneck：
   - 新增 `scripts/run_scalar_pca_bottleneck.py`；
   - 输出到 `results/ablations/strong_scalar/pca_oracle/`。
3. 增加 capacity-matched radius-resolved no-state population baseline：
   - `src/models/labp_closure.py` 新增 `RadiusNoStateClosureMLP`；
   - `scripts/train_labp_closure_smoke.py` 支持 `radius_no_state`；
   - 新增配置 `configs/labp_closure_v1_radius_no_state.yaml`；
   - 训练输出到 `results/ablations/radius_no_state/labp_closure_v1_radius/`。
4. 新增汇总脚本：
   - `scripts/summarize_major_revision_baselines.py`；
   - 输出 `results/ablations/major_revision_baselines/summary.md`；
   - 输出 SI 表 `manuscript/supplementary_tables/major_revision_baselines_v1.md`。
5. 主文和 SI 已加入结果表述，LaTeX 编译成功。

## 结果

| model | test log10 MAE | corr distance | latent metric |
|---|---:|---:|---:|
| LABP radius-state | 0.533 | 0.149 | radius-state MAE 0.00149 |
| Direct MLP no-states | 0.648 | 0.101 | none |
| Scalar linear decoder | 1.381 | 0.938 | none |
| Scalar flexible decoder | 1.381 | 0.351 | none |
| Oracle PCA scalar | 1.244 | 0.938 | none |
| Radius no-state | 0.614 | 0.122 | radius MAE 0.00541 |

解释：

- flexible scalar decoder 没有改善 observable error，说明原 single scalar 失败不是因为 decoder 太弱。
- oracle PCA scalar 是从真实 observable vector 中提取 1D scalar 的上限诊断，但仍然有较高 error 和 correlation distance。
- radius no-state 比 direct MLP 略好，并能学习 radius-bin population fraction，但没有 state decomposition，observable error 仍弱于 radius-state LABP。
- 这支持更窄、更稳的主张：radius 信息有用，direct ML 可以插值 observables，但单一 activity scalar 不足，state-resolved latent decomposition 仍是更可解释的 closure。

## 下一步

按 Major Revision 顺序，下一项是 high-fidelity chemistry 表述修正：

1. 加入 residual correction 性能；
2. 明确适用范围；
3. 讨论 large log-shift / near-zero yield 区域；
4. 避免把 high-fidelity correction 写成 OH/H2O2 head validation。

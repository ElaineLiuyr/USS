# 2026-05-13 Single-Bubble / Proxy Reproducibility

## 做了什么

1. 主文 `manuscript/elsarticle/labp_manuscript.tex` 中补充：
   - Keller--Miksis 方程；
   - `F` 定义和驱动声压；
   - polytropic air/vapor gas pressure；
   - low-fidelity gas temperature model；
   - formal 100k dataset 的 solver cycles、tolerances、max step；
   - failure handling；
   - surrogate per-target error 的解释。
2. SI `manuscript/supplementary_information_draft_v0.md` 中新增 S2：
   - KM 方程实现细节；
   - gas/thermal/vapor assumptions；
   - numerical protocol；
   - failure criteria；
   - low-fidelity proxy equations；
   - single-bubble surrogate per-target errors。
3. 新增 `scripts/build_single_bubble_repro_tables.py`，生成 SI-ready tables。

## 结果

新增输出：

- `manuscript/supplementary_tables/single_bubble_surrogate_errors_v1.md`
- `manuscript/supplementary_tables/single_bubble_surrogate_errors_v1.csv`
- `manuscript/supplementary_tables/single_bubble_surrogate_split_summary_v1.csv`

关键数值：

- formal 100k low-fidelity dataset：100000 rows，99830 valid rows，170 failures。
- formal solver：SciPy `DOP853`，4 cycles，last 3 cycles analyzed，60 points/cycle，`rtol=1e-6`，`atol=1e-9`，`max_step=period/30`。
- balanced MoE surrogate test mean log10 MAE = 1.184，mean log-space R2 = 0.919。
- test per-target examples：
  - `Rmax_over_R0`: log10 MAE 0.0338, R2 0.9757；
  - `Tmax_K`: log10 MAE 0.0696, R2 0.8238；
  - `Phi_OH_low`: log10 MAE 1.189, R2 0.914；
  - `Phi_H2O2_low`: log10 MAE 0.916, R2 0.919；
  - `Phi_SL_low`: log10 MAE 3.969, R2 0.888；
  - `Phi_collapse_work_low`: log10 MAE 6.875, R2 0.844。

解释：

- 几何、温度和能量类目标误差较小。
- 稀疏 light/collapse-work proxies 的 log-space MAE 很大，但 R2 仍保留相图结构；它们只能作为 regime-structure indicators，不应写成定量产率。
- failure rows 保留给 metadata 和 failure-risk classifier，不进入 surrogate regression loss。

## 验证

LaTeX 已重新编译成功：

- `manuscript/elsarticle/labp_manuscript.pdf`

## 下一步

按 Major Revision 顺序，下一项应补强：

1. stronger scalar activity baseline；
2. capacity-matched radius-resolved no-state population baseline。

# 2026-05-14 acoustic_field_spec

## 做了什么

- 新增 `docs/acoustic_field_spec.md`，集中记录 idealized acoustic field、mean-field shielding、spatial preference 和 energy-budget proxy。
- 在主文 Methods 的 LABP closure 前补充 acoustic field / shielding 公式和参数边界。
- 在 SI 的 S1 reproducibility map 和 S3 Acoustic Fields and Shielding 中补充代码路径、空间网格、压力单位、参数范围和 claim boundaries。
- 更新 `list.md` 与 `log_work.md`。

## 结果

- 明确 `pressure_Pa` 是 nominal drive-pressure amplitude，局部未衰减压力为 `P_a^0 = eta_u P_drive h_r(x)`。
- 明确 `eta_ac in [0.20,0.90]`，`attenuation_strength lambda_u in [0,1.5]`，`spatial_focus kappa_u in [0,2.5]`。
- 明确 uniform、standing-wave、horn near-field 三类 `h_r` 和 quadrature weights。
- 明确 `C_u(x)` 是沿 `path_coordinate` 的归一化 cumulative density proxy。
- 明确 energy-budget proxy 与 shielding 都是 virtual-world sensitivity/nuisance constraints，不是 calibrated reactor laws。

## 主要文件

- `docs/acoustic_field_spec.md`
- `manuscript/elsarticle/labp_manuscript.tex`
- `manuscript/supplementary_information_draft_v0.md`

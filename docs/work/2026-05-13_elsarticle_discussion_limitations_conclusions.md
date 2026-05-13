# 2026-05-13 Elsarticle Discussion, Limitations and Conclusions

## 做了什么

- 扩写 `manuscript/elsarticle/labp_manuscript.tex` 的 Discussion。
- 扩写 Limitations。
- 扩写 Conclusions。
- 更新 `list.md` 中 Section 9 和 Limitations 的任务状态。

## 结果

- Discussion 现在覆盖：
  - LABP 的价值不是单纯降低预测误差，而是提供 constrained intermediate representation；
  - 为什么最大 SL 不一定对应最大 H2O2/KI；
  - 为什么 SCL 作为 correlation-only diagnostic 更稳；
  - shielding、dynamic radius distribution、energy budget 和 threshold gate 的不同机制角色；
  - reduced-chemistry residual correction 只作为 chemical-mechanism sensitivity；
  - 文献检查是 model checking，不是无标定绝对验证。
- Limitations 现在明确：
  - 声场是 idealized；
  - latent population 不是唯一真实气泡群反演；
  - 化学层不是 calibrated absolute-yield model；
  - 文献验证受 pressure/nuclei/optical/gas 信息缺失限制；
  - SCL 不做绝对定量；
  - radius OOD 仍需谨慎。
- Conclusions 重新收束到 LABP 主张和下一步 calibrated experiments。

## 验证

- LaTeX 编译链 `pdflatex -> bibtex -> pdflatex -> pdflatex` 通过。
- PDF 更新为 21 页。
- 编译日志没有 unresolved citation、unresolved reference 或 missing figure。

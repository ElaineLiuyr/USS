# 2026-05-13 Elsarticle Methods and Results Migration

## 做了什么

- 将 Markdown 主稿中成熟的 Methods 2.1-2.7 迁入 `manuscript/elsarticle/labp_manuscript.tex`。
- 将 Results 3.1-3.5 的主要内容迁入 `labp_manuscript.tex`。
- 补入 Fig3 state partition 和 Fig5 observable decomposition 图像入口。
- 更新 `list.md` 中 Methods、LABP closure、observable heads、training 和 external model checking 相关任务状态。
- 更新 `manuscript/elsarticle/README_LABP.md`。

## 结果

- `labp_manuscript.tex` 从 235 行扩展到 344 行。
- `labp_manuscript.pdf` 从 12 页扩展到 18 页。
- LaTeX 编译链 `pdflatex -> bibtex -> pdflatex -> pdflatex` 通过。
- 编译日志中没有 unresolved citations、unresolved references 或 missing figure。

## 当前范围

- Methods 已覆盖 study design、acoustic fields/shielding、single-bubble surrogate、high-fidelity residual correction sensitivity、state prior、population-prior worlds、LABP closure、observable heads、training losses、baselines、ablation 和 external model-checking metrics。
- Results 已覆盖 phase maps、latent radius-state predictions、observable decomposition、internal validation/ablation 和 external literature model checking。
- Discussion 和 Limitations 仍需下一步扩写成投稿版。

# 2026-05-13 Elsarticle LaTeX Draft

## 做了什么

- 使用 `manuscript/elsarticle/` 中的 Elsevier 模板建立 `labp_manuscript.tex`。
- 运行 `latex elsarticle.ins` 生成 `elsarticle.cls`。
- 将投稿版 title、Highlights、Abstract、Keywords 和 Introduction 迁入 LaTeX。
- 建立 Methods、Results、Discussion、Limitations、Conclusions、CRediT、Declaration、Data availability 和 Acknowledgements 的 LaTeX 骨架。
- 接入主图占位：Fig2、Fig4、Fig6、Fig7。
- 使用 `../../docs/references/references.bib` 和 `elsarticle-num.bst` 编译参考文献。
- 更新 `.gitignore`，忽略 LaTeX 临时文件和模板 `doc/` 示例目录。

## 结果

- 已生成 `manuscript/elsarticle/labp_manuscript.pdf`。
- PDF 当前 12 页。
- `pdflatex -> bibtex -> pdflatex -> pdflatex` 编译通过。
- 引用和图像路径均可解析。
- 当前只有 underfull box 排版提示，没有 unresolved citation/reference。

## 下一步

- 将 `manuscript/labp_manuscript_draft_v0.md` 中 Methods、Results 和 Discussion 的成熟段落继续迁入 LaTeX。
- 替换作者、单位、通讯邮箱等占位内容。
- 根据期刊要求决定是否保留 line numbers、是否单独提交 figures。

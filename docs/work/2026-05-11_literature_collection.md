# 2026-05-11 文献收集

## 执行范围

本次按 `exp_plan.md` 和 `list.md` 收集 LABP v2.0 相关文献。

重点覆盖：

* RSC 2025 多指标相关性；
* Kanthale 2008 SL/H₂O₂；
* Juretic 2015 batch/flow OH；
* Zhu 2025 CatBoost / dimensionless baseline；
* Kalmár 2022 chemistry mechanism sensitivity；
* Yasui 2021/2008 bubble state and active radius；
* Merouani / Dehane active bubble number density；
* cluster cavitation chemical activity。

## 已下载 PDF

共下载 5 篇开放 PDF：

| 文献 | 文件 |
|---|---|
| Zhu et al. 2025 RSC Mechanochemistry | `docs/references/pdfs/2025_Zhu_RSC_Mechanochem_SL_SCL_KI_correlation.pdf` |
| Kalmár et al. 2022 Ultrasonics Sonochemistry | `docs/references/pdfs/2022_Kalmar_importance_chemical_mechanisms_sonochemical_modelling.pdf` |
| Yasui 2021 Molecules | `docs/references/pdfs/2021_Yasui_multibubble_sonoluminescence_theoretical_perspective.pdf` |
| Dehane et al. 2022 Ultrasonics Sonochemistry | `docs/references/pdfs/2022_Dehane_number_density_acoustic_cavitation_bubbles.pdf` |
| Fattahi et al. 2024 Scientific Reports | `docs/references/pdfs/2024_ScientificReports_quantifying_chemical_activity_cavitation_bubbles_cluster.pdf` |

## 已创建文献管理文件

* `docs/references/literature_manifest.csv`
* `docs/references/references.bib`
* `docs/references/README.md`

## 未下载原因

以下核心文献已定位但未下载 PDF：

* Kanthale 2008；
* Juretic 2015；
* Merouani 2015；
* Merouani 2013；
* Zhu 2025 CatBoost / Pi-groups；
* Zhu 2025 dimensionless multivariate regression；
* Yasui 2008 active radius。

原因：

* ScienceDirect 命令行下载返回 403；
* PMC 页面触发 reCAPTCHA；
* Europe PMC PDF render 对部分文章连接中断或超时；
* 部分 repository 页面仅有元数据，没有开放 PDF 链接。

## 后续建议

1. 用浏览器或机构访问下载 `literature_manifest.csv` 中 `not_downloaded` 的文献；
2. 下载后把文件放入 `docs/references/pdfs/`；
3. 更新 `literature_manifest.csv` 的 `pdf_status` 和 `local_pdf`；
4. 下一步开始提取三组外部验证数据表。

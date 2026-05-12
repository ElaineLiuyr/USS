# 2026-05-11 文献纳入与初步数据提取

## 执行范围

用户已把 7 篇核心文献 PDF 放入 `docs/references/pdfs/`。本次执行：

* 核验新增 PDF 可读性；
* 更新 `literature_manifest.csv`；
* 抽取 PDF 文本；
* 导出三组外部验证文献的全页 PNG；
* 建立三组外部验证数据表头；
* 提取可直接从正文得到的数值；
* 建立文献不确定性记录；
* 建立 Zhu 2025 baseline 说明。

## 新增纳入的 PDF

| 文献 | 文件 |
|---|---|
| Kanthale 2008 | `docs/references/pdfs/1-s2.0-S1350417707000569-main.pdf` |
| Juretic 2015 | `docs/references/pdfs/1-s2.0-S1350417714002302-main.pdf` |
| Merouani 2015 | `docs/references/pdfs/1-s2.0-S1350417714002521-main.pdf` |
| Merouani 2013 | `docs/references/pdfs/1-s2.0-S1350417712002416-main.pdf` |
| Zhu 2025 CatBoost | `docs/references/pdfs/1-s2.0-S1350417725003724-main.pdf` |
| Zhu 2025 dimensionless regression | `docs/references/pdfs/1-s2.0-S1350417725002068-main.pdf` |
| Yasui 2008 | `docs/references/pdfs/1.2919119.pdf` |

## 新增数据文件

* `data/literature/kanthale_2008.csv`
* `data/literature/rsc_2025.csv`
* `data/literature/juretic_2015.csv`
* `data/literature/digitization_targets.csv`
* `data/literature/extracted/juretic_2015_table1_gas_sparging_rates.csv`
* `data/literature/extracted/rsc_2025_reported_correlations.csv`

## 已直接提取的数值

Juretic 2015：

* Table 1: 2-HTA formation rates at 9.6-48 μm amplitude under no sparging, air sparging and He sparging。

RSC 2025：

* Text near Fig. 15: reported correlations among total ROS, I3−, SL and SCL；
* SCL 与 KI/H2O2 的部分 reported coefficients 已记录，但部分 correlation type 需要用 Fig. 15 legend 复核。

## 仍需数字化的内容

Kanthale 2008：

* SL/H2O2 vs acoustic power/frequency。

RSC 2025：

* SL intensity；
* SCL intensity；
* ROS / H2O2 / I3− trends；
* 完整 114-setting 数据。

Juretic 2015：

* batch small/large OH/TA vs amplitude/time；
* continuous flow OH/TA vs amplitude/flow rate；
* batch vs continuous OH/energy density；
* OH/energy ratio。

## 注意

`pdftotext` 和 `pdftoppm` 对部分 ScienceDirect PDF 输出了 xref/Kid object 警告，但文本和页面 PNG 已成功生成。后续数字化时应以导出的 PNG 和原 PDF 双重核对。


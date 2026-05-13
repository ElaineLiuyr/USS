# 2026-05-13 RSC Data Closure and Figure 4 v2

## 做了什么

- 下载并纳入 RSC 2025 官方 ESI PDF：`docs/references/pdfs/2025_Zhu_RSC_Mechanochem_ESI_d5mr00006h1.pdf`。
- 使用 `pdftotext` 抽取 ESI 文本，并新增 `scripts/build_rsc_2025_dataset.py`。
- 从 ESI Tables S3-S6 抽取 120 个 setting-level SL/SCL 数据点，生成 `data/literature/rsc_2025.csv`。
- 生成 RSC 数据闭合说明：`docs/literature_rsc_2025_data_closure.md`。
- 精修 Figure 4 脚本，新增主文版 `figures/draft/Fig4_radius_binned_latent_population_v2.png` 和 PDF。
- Figure 4 v2 输出 panel 数据、condition metrics 和 caption notes 到 `results/figures/fig4_radius_binned_latent_population_v2/`。
- 更新 `configs/reproduce_all.yaml`、`list.md` 和文献 manifest。
- 运行 `conda run -n SNN python scripts/reproduce_all.py` 检查 artifact-mode 复现。

## 结果

- `data/literature/rsc_2025.csv` 共 120 行设置数据，覆盖 3 个体积、4 个功率和 10 个频率。
- RSC 2025 的 SL/SCL setting-level 数据可复现；KI/I3-、H2O2 和 total ROS 在 ESI 中没有逐设置原始表，因此只保留 Fig. 15 reported correlations 作为外部相关性检查。
- Figure 4 v2 显示 held-out virtual worlds 下的 simulation latent population、LABP prediction 和 absolute radius-state error。
- Figure 4 v2 展示条件的 mean radius-state MAE 为 `0.00065`，支持 LABP closure 能恢复可解释的 radius-state latent decomposition。
- 复现入口通过，`results/reproduce_all/summary.md` 显示 `ok=33`，无 failed 或 missing artifacts。

## 注意

- 不应写成“RSC 2025 的 KI/H2O2/ROS setting-level 原始数据已经提取”；应写成“RSC 2025 用 setting-level SL/SCL ESI 数据和 reported multi-observable correlation matrix 做 model checking”。
- Figure 4 中的 `n(R0,s)` 是物理约束 latent closure，不是实验真实气泡群的唯一反演。

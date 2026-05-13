# 外部文献验证协议

## 原则

文献实验只用于 external model checking，不用于训练。

禁止事项：

* 不用文献数据训练 single-bubble surrogate；
* 不用文献数据训练 LABP；
* 不用文献数据调节 latent population；
* 不用多点拟合替代 one-point calibration。

允许事项：

* 每篇文献、每个核心 observable 使用一个尺度点做 one-point calibration；
* 比较 normalized trend；
* 比较 peak frequency band；
* 比较 correlation matrix；
* 比较 uncertainty coverage；
* 记录文献缺失参数带来的不确定性。

## 验证集 A：Kanthale 2008

角色：

* 验证 SL 与 H₂O₂ 的频率和功率趋势；
* 检查 SL 与 H₂O₂ 是否由完全相同的状态子群贡献；
* 检查 high-power shielding 或 plateau；
* 与 active bubble number 解释形成对话。

计划数据表：

```text
data/literature/kanthale_2008.csv
```

必要字段：

* `source_id`
* `frequency_Hz`
* `power_or_pressure_raw`
* `power_or_pressure_unit`
* `SL_raw`
* `H2O2_raw`
* `observable_unit`
* `figure_or_table`
* `notes`

## 验证集 B：RSC 2025

角色：

* 验证多 observable 不等价；
* 检查 SL、SCL、KI/I₃⁻、ROS、H₂O₂ 的相关性结构；
* SCL 只作为 correlation check，不作为主定量预测目标；
* 检查模型是否错误地把所有指标压成一个单一活性标量。

计划数据表：

```text
data/literature/rsc_2025.csv
data/literature/extracted/rsc_2025_reported_correlations.csv
```

当前使用规则：

* `data/literature/rsc_2025.csv` 只承载 ESI Tables S3-S6 可复现抽取的 setting-level SL/SCL ASA 与 Peff 数据；
* `data/literature/extracted/rsc_2025_reported_correlations.csv` 承载 Fig. 15 reported Pearson/Spearman correlations；
* KI/I₃⁻、ROS、H₂O₂ 没有在 ESI 中提供逐设置原始表，不能写成完整 setting-level raw dosimetry extraction。

`rsc_2025.csv` 必要字段：

* `source_id`
* `setting_id`
* `frequency_Hz`
* `power_W`
* `volume_mL`
* `SL_raw`
* `SCL_raw`
* `KI_I3_raw`
* `ROS_raw`
* `H2O2_raw`
* `source_figure`
* `notes`

## 验证集 C：Juretic 2015

角色：

* 验证 20 kHz horn near-field representation；
* 验证 OH/TA head；
* 检查 batch vs continuous flow 排序；
* 检查 residence time distribution 是否必要。

计划数据表：

```text
data/literature/juretic_2015.csv
```

必要字段：

* `source_id`
* `reactor_mode`
* `energy_density_raw`
* `energy_density_unit`
* `residence_time_s`
* `OH_TA_raw`
* `observable_unit`
* `figure_or_table`
* `notes`

## Calibration 和指标

One-point calibration：

\[
a_m =
\frac{Y_{m,\mathrm{exp}}^{(1)}}
{\hat Y_{m,\mathrm{model}}^{(1)}}
\]

Normalized trend：

\[
Y^\mathrm{norm} =
\frac{Y-\min(Y)}
{\max(Y)-\min(Y)}
\]

Correlation matrix distance：

\[
D_\mathrm{corr} =
\left\|
\mathrm{Corr}_\mathrm{model}
-
\mathrm{Corr}_\mathrm{exp}
\right\|_F
\]

## 待核验项

数据提取前必须核验：

* 完整题名、作者、年份、DOI；
* 实验频率、功率、体积、反应器几何；
* 图表编号和坐标轴单位；
* 是否存在补充数据；
* 是否需要图像数字化；
* 是否报告真实声压、calorimetric power、nuclei distribution 或脱气条件。

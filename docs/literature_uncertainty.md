# 文献数据不确定性记录

## 总原则

外部文献数据只用于 model checking，不用于训练。当前阶段主要建立数据来源、可提取字段和不确定性边界。

## Kanthale 2008

用途：

* SL/H2O2 的频率和功率趋势；
* one-point calibration 后的 normalized trend；
* 检查 SL 与 H2O2 不完全同源。

已知可用信息：

* 频率：213、355、647、1056 kHz；
* observables：MBSL intensity、H2O2 yield；
* 主要数据在图中，需要数字化。

主要不确定性：

* acoustic power 与局部声压幅值之间没有一一映射；
* 活性气泡核分布未知；
* SL 光学标定与反应器几何细节有限；
* H2O2 产率需要核对图轴单位和采样时间。

当前状态：

* PDF 已下载；
* 全页图像已导出；
* `data/literature/kanthale_2008.csv` 已建立表头；
* 具体数值待图像数字化。

## RSC 2025

用途：

* 多 observable 不等价；
* SL/SCL/KI/I3-/ROS/H2O2 correlation matrix；
* SCL 作为外部相关性检查。

已知可用信息：

* ESI Tables S3-S6 给出 120 个 SL/SCL setting-level 表格值；
* 频率：22-2000 kHz；
* loading power：10-40 W；
* 体积：200-400 mL；
* 已从正文 Fig. 15 提取 reported Pearson/Spearman 相关性系数。

主要不确定性：

* KI/I3-/ROS/H2O2 的逐设置原始表没有在 ESI 中公开，当前只能使用 reported correlation matrix；
* SCL 与图像处理、阈值、曝光和 luminol 条件相关；
* loading power 不等于局部声压；
* KI/I3- 是 net oxidation outcome，不是绝对 ROS。

当前状态：

* PDF 已下载；
* 官方 ESI PDF 已下载；
* 全页图像已导出；
* `data/literature/rsc_2025.csv` 已抽取 120 行 SL/SCL setting-level ESI 数据；
* `data/literature/extracted/rsc_2025_reported_correlations.csv` 已记录正文报告的相关性系数；
* `docs/literature_rsc_2025_data_closure.md` 已记录数据闭合范围和不可过度声称的部分。

## Juretic 2015

用途：

* 20 kHz horn near-field validation；
* batch vs continuous flow OH/TA；
* residence time distribution 是否必要。

已知可用信息：

* 20 kHz horn；
* batch small/large reactors；
* continuous flow system；
* TA dosimetry；
* Table 1 有气体 sparging 下的 2-HTA formation rate。

主要不确定性：

* batch/flow 主要趋势在图中，需要数字化；
* residence time 需要从 flow rate 与 chamber volume 推导或从文中提取；
* energy density 与局部声压不等价；
* amplitude 单位和 p-p 定义需要保持一致。

当前状态：

* PDF 已下载；
* 全页图像已导出；
* `data/literature/juretic_2015.csv` 已建立表头；
* `data/literature/extracted/juretic_2015_table1_gas_sparging_rates.csv` 已提取 Table 1；
* batch/flow validation 曲线待图像数字化。

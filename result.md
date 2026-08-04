# State-free radius-only LABP 修订结果

本文当前的核心创新保留为一个模型框架：所有虚拟声化学信号都必须经过非负气泡群积分，不能通过 direct observable bypass 输出。

当前可支持的结论是：在明确的 population-additive simulation prior 内，12-bin radius-only population-integral graph 是比参数匹配 direct decoder 更有效的前向仿真归纳偏置。该结果不独立证明真实反应器满足人口可加性，不恢复物理气泡状态，也不预测经标定的化学产率。

## 0. 完整论文已经恢复

当前主文不是此前的精简技术说明，而是完整 full-length research article：约 5600 个正文词、6 张全新主图和 3 张可编辑表格，编译后 32 页。补充材料为 22 页，独立给出完整方程、单泡 surrogate 误差、数据来源、五 seed 结果和可执行审计；主文与补充材料的合并审阅稿为 54 页。

六张主图全部由当前修正路径重新生成：

1. 分离的 target/emulator 计算图；
2. native dimension 与 `Phi -> Psi -> Z` 审计；
3. 144 个条件的 state-free target landscape；
4. 五 seed held-condition prediction agreement；
5. parameter-matched internal architectural control；
6. 未参与训练的 generator-side radius accounting。

旧的 chemical-state partition、radius-state recovery、state contribution 和 benchmark 图没有原样恢复，因为它们依赖已经废弃的 state/factor supervision。

## 1. “生成器—模型同构”修正

旧链条已废弃：

```text
chemistry-related proxies
-> generator states
-> state-gated targets
-> the same state/rate/gate factors used as labels
-> model reconstruction
```

当前链条为：

```text
fine single-bubble trajectories
-> native Phi fields
-> dimensionless Psi and Z fields
-> continuous state-free population targets Y

global descriptors and supplied simulator nuisances
-> p, radius-only g_b, observable-specific q_bm
-> Y_hat = 10^p sum_b g_b 10^q_bm
```

关键隔离约束：

- 四个 targets 在任何机械 state probability 生成之前存储。
- Target function 遇到任意 `pi_*` 列会直接报错。
- 任意扰动单独保存的 diagnostic `pi` 后，四个 targets 的最大绝对变化为 `0.0`。
- Primary preparation 只读取 `macro_observables.csv`，不读取 state、radius-state 或 cell-response 文件。
- Primary model 只有 12 个固定 log-spaced computational cells，没有 state 或 anonymous-mode 轴；宏观监督不足以证明这些 cell 恢复了真实半径分布。
- Generator population、state、radius composition、cell response、gate 和 contribution 均不是训练标签。
- 可选机械诊断只使用几何、动力学和热力学量，并且位于 target storage 之后。

仍保留且明确披露的共同假设是 population additivity；这是模型框架本身，不能用同一 simulation prior 内的拟合结果当作独立物理验证。

## 2. Proxy 量纲修正

原始轨迹积分保留各自的 native dimensions：

| channel | native dimension | matching denominator |
|---|---:|---:|
| OH、bubble H2O2、interface | `L^2 T` | `A_* T_w` |
| recombination H2O2 | `L^4 T` | `A_*^2 T_w` |
| SL、hot-loss | `L^3 T` | `V_* T_w` |
| collapse work | `L` | `U_* T_w` |

固定参考量为：

- `R_* = 1 um`
- `A_* = 4 pi R_*^2`
- `V_* = 4 pi R_*^3 / 3`
- `U_* = 1 m/s`
- `T_w = 3/f`

首先计算无量纲 `Psi_j`，再使用单独的 100000-trajectory reference design 中正值的冻结 q95（该设计不是独立物理模拟器，也不作为外部验证集）：

```text
Z_j = ln(1 + Psi_j / q95_j)
```

只有无量纲 `Z` 才允许跨 channel 组合：

```text
H = [Z_H,b + Z_H,r - 0.25 Z_loss]_+
K = [Z_OH + Z_H,b + Z_H,r - 0.35 Z_loss]_+
```

Bubble 和 recombination 项各使用一次；旧的 duplicate reducing/consumption aliases 合并为唯一 loss channel。人口权重再除以 `n_* = 1e12 m^-3`，因此最终四个 `Y` 也是无量纲量。

这些式子是透明的 virtual proxy scoring rules，不是反应速率方程、化学计量关系或物料衡算。

## 3. 最终数据与配对结果

数据规模：

- 2160 virtual worlds。
- 144 complete conditions。
- 每个 condition 15 个 nuisance realizations。
- 每个 seed 为 96/24/24 train/validation/test conditions。
- 五个 paired split seeds：20260715--20260719。
- 每个 seed 内 condition overlap 为零。

模型容量：

| path | parameters |
|---|---:|
| radius-only population integral | 111933 |
| parameter-matched clean direct | 111898 |

参数差为 35，即 integral 参数量的 0.031%。Direct control 不含闲置 population、state、response 或 gate heads。

五 seed test 汇总：

| path | mean log10 MAE | mean log-scale R2 |
|---|---:|---:|
| radius-only population integral | 0.893 ± 0.135 | 0.811 ± 0.048 |
| parameter-matched direct | 1.010 ± 0.116 | 0.782 ± 0.040 |

配对 `direct - integral` MAE 差为 `+0.117`，20000 次 paired seed-resampling bootstrap 区间为 `[+0.071, +0.173]`；integral 在 5/5 splits 上 MAE 更低。

Integral observable-specific 结果：

| target | log10 MAE | log-scale R2 |
|---|---:|---:|
| SL | 1.388 ± 0.259 | 0.816 ± 0.058 |
| OH | 0.680 ± 0.146 | 0.876 ± 0.036 |
| H2O2 | 0.769 ± 0.086 | 0.770 ± 0.079 |
| KI | 0.735 ± 0.155 | 0.783 ± 0.079 |

SL 的绝对误差和 seed 波动最大，因此不能把总体配对优势表述为所有 channel 都已达到低误差。

## 4. 可复现审计与主要文件

- 主文：`manuscript_short/manuscript_short.tex`
- 补充材料：`manuscript_short/supplementary_information.tex`
- State-free target：`src/observables/state_free_targets.py`
- Dimensionless proxy：`src/chemistry/dimensionless_proxies.py`
- Radius-only integral model：`src/models/labp_closure.py`
- Clean preparation：`scripts/prepare_mechanistic_labp_data.py`
- Target separation audit：`scripts/audit_statefree_target_separation.py`
- Proxy reference audit：`scripts/audit_dimensionless_proxy_references.py`
- Claim--evidence reconciliation：`scripts/audit_claim_evidence_reconciliation.py`
- Simulation-only positioning audit：`scripts/audit_pure_model_positioning.py`
- 五 seed 汇总：`scripts/summarize_statefree_primary.py`
- 完整六图套件：`scripts/plot_statefree_manuscript_suite.py`
- 六图来源与派生统计：`results/figures/statefree_manuscript_suite/`

关键结果文件：

- `results/proxy_normalization/dimensionless_proxy_reference_audit.json`
- `results/proxy_normalization/statefree_target_separation_audit.json`
- `results/proxy_normalization/statefree_radius_observable_decomposition_repair.json`
- `results/labp/statefree_primary_comparison/summary.md`
- `results/labp/statefree_primary_comparison/integrity.json`
- `results/labp/statefree_primary_comparison/aggregate_metrics.csv`
- `results/labp/statefree_primary_comparison/paired_contrasts.csv`

审计结论：

- 7/7 proxy normalization channels passed。
- Target/model graph separation audit passed。
- 当前 claim--evidence ledger 为 16/16 passed，且没有读取被排除的旧 state/factor 或 benchmark 证据目录。
- Pure-model positioning audit 为 11/11 passed，肯定式越界主张为 0。
- Prepared targets 与 macro targets 在存储精度下误差为零。
- Radius decomposition 与 macro reconstruction 的最大相对误差为 `8.26e-13`。
- 旧 radius decomposition 的 duplicate-index 2x 计数 bug 已修复并留存 repair provenance。

## 5. 投稿表述边界

可以写：

> Within the explicitly population-additive simulation prior, the state-free radius-only integral provided a reproducible predictive inductive bias over a parameter-matched direct decoder.

不能写：

- 模型发现了真实气泡化学 states。
- 当前结果独立证明了 population additivity。
- Virtual proxy 等于实验 H2O2、OH 或 KI 的绝对产率。
- 模型可以从实验 dosimetry signals 反演气泡群。
- 当前结果证明可跨任意 chemistry/acoustic generator 迁移。

下一步纯计算增强应优先采用独立实现的反应网络、高保真声场、solver-resolution study、withheld nuisance coordinates 和替代 population parameterization，而不是恢复旧的 state-supervised benchmark 叙事。

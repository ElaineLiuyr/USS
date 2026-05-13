# LABP 声化学实验与建模结果阶段性总结

本文档用于和领域专家讨论当前实验方案、已有计算结果、证据链强度和下一步修改方向。当前项目目标不是建立一个“频率/功率到产率”的直接机器学习预测器，而是验证一个机制性主张：

> 声化学观测量不是频率和功率的直接函数，也不是同一个“声化学活性标量”的不同读数；它们是不同半径分布、塌陷强度、反应位置和化学路径的潜在气泡子群的状态依赖积分。

当前模型命名为 LABP：physics-constrained, state-resolved Latent Active Bubble Population closure。

---

## 1. 当前主张

当前稿件的核心主张可以收缩为三点：

1. SL、OH/TA、H2O2、KI/I3- 和 SCL 不能被同一个“声化学活性标量”完全统一解释。
2. 引入带物理约束的潜在活性气泡群 `n(x,R0,s)` 后，可以把不同 observable 分解为不同气泡状态的积分贡献。
3. 文献实验不参与训练，只用于 external model checking：趋势、相关性结构、峰值区间和量级合理性，而不是无标定绝对预测。

目前最适合写进论文摘要/引言的一句话是：

> This study proposes a physics-constrained latent active bubble population closure to explain why multiple sonochemical dosimetry signals are correlated in some regimes but non-equivalent in others.

---

## 2. 当前完成的计算链条

已完成的主流程如下：

```text
single-bubble Keller-Miksis simulation
-> low-fidelity sonochemical proxies
-> physics-defined state prior pi_phys(s|q)
-> population-prior virtual worlds
-> LABP closure model
-> observable heads
-> internal validation / ablation
-> external literature model checking
```

关键 artifact 已可复现：

- 100k low-fidelity single-bubble dataset。
- multi-frequency phase maps。
- 1084 个 reduced air-chemistry sensitivity v0 代表点。
- residual correction model。
- population-prior virtual worlds。
- LABP v1 radius-binned closure。
- LABP v2 corrected/formal closure。
- RSC 2025 setting-level SL/SCL ESI 数据表和 reported correlation matrix。
- Figure 1-7 主图草图，其中 Figure 4 已升级为主文版 v2。

复现命令：

```bash
conda run -n SNN python scripts/reproduce_all.py
```

最近一次 artifact-mode 复现结果：

- 12/12 个快速复现步骤通过。
- 33 个 prerequisites / steps / expected artifacts 全部 ok。
- 没有 missing 或 failed artifact。

---

## 3. 单泡仿真与状态定义结果

### 3.1 Low-fidelity 单泡数据

已生成 `dataset_v1_100k_low_fidelity.csv`：

- 总样本数：100000。
- solver failure：170。
- failure fraction：0.17%。
- 覆盖频率：20 kHz 到 2 MHz。
- 覆盖压力：0.05 到 0.8 MPa。
- 覆盖初始半径：0.1 到 30 um。

初始 100k 数据中物理状态分布为：

| 状态 | dominant count |
|---|---:|
| s0 low-activity | 64432 |
| s1 interfacial ROS | 15471 |
| s2 radical-producing | 1106 |
| s3 SL-active | 18977 |
| s4 over-hot consuming | 14 |

随后通过 targeted preview 和 state-prior v2 修正，解决了 s2 偏少、s4 难出现的问题，并将 s4 约束为真正高温/over-hot 区域，避免低温误判。

### 3.2 物理定义状态

当前使用 5 个 physics-defined states：

| 状态 | 物理含义 | 主要关联 observable |
|---|---|---|
| s0 low-activity/stable | 低振幅、低温、低吸收能 | 背景气泡 |
| s1 interfacial ROS | 表面积/界面反应强，bulk escape 中等 | SCL proxy、部分 OH |
| s2 radical-producing | OH/H2O2 高产窗口 | OH、H2O2、KI |
| s3 SL-active | 强塌陷、高 SL proxy | SL、部分 ROS |
| s4 over-hot consuming | 温度过高，消耗/NOx/还原通道增强 | SL 可能高，但净氧化剂下降 |

这个设计的关键是：状态不是神经网络自由命名，而是由单泡相图和物理特征软定义，再允许 LABP 做小幅 state correction。

---

## 4. Reduced-chemistry sensitivity 与 residual correction

### 4.1 Reduced air-chemistry sensitivity v0

当前 reduced-chemistry sensitivity 是 reduced air chemistry v0，不作为绝对声化学产率模型，而作为 correction target 和机制敏感性测试。

反应网络显式包含：

- H2O, O2, N2
- H, O, OH, HO2, N
- H2O2
- NO, NO2

代表点：

- reduced-chemistry sensitivity points：1084。
- failure：2。
- failure fraction：0.185%。
- inactive chemistry-window fraction：24.35%。
- throughput：约 32.8 rows/s，4 workers。

reduced-vs-low 机制敏感性：

| 指标 | 结果 |
|---|---:|
| median Delta log10 OH reduced-low | -21.86 |
| median Delta log10 H2O2 reduced-low | -42.32 |
| Spearman low-vs-reduced OH | 0.565 |
| Spearman low-vs-reduced H2O2 | 0.566 |

解释：low-fidelity smooth proxy 和 reduced-chemistry sensitivity target 之间差异跨很多数量级，因此不能直接把 reduced-chemistry v0 当作校准真值替换 low-fidelity 产率。

### 4.2 Residual correction

训练 residual correction：

```text
log10(q_high + eps) = log10(q_low + eps) + Delta_theta(x)
```

主目标 test 指标：

| target | test Delta MAE | test Delta RMSE | test Delta R2 |
|---|---:|---:|---:|
| OH | 13.18 | 18.21 | 0.641 |
| H2O2 | 17.30 | 23.08 | 0.323 |

解释：

- OH residual correction 已有一定机制敏感性预测能力。
- H2O2 residual correction 较弱，只适合做 sensitivity / stress test。

Corrected phase maps 结果：

- median predicted Delta log10 OH：-78.26。
- median predicted Delta log10 H2O2：-78.05。
- replacing OH/H2O2 proxies 后 dominant state changed fraction：0.03。
- OH peak location 在 80% frequency groups 中发生变化。
- H2O2 peak location 在 80% frequency groups 中发生变化。
- median absolute pressure shift：0.167 MPa。

当前建议：reduced air-chemistry residual correction 可以支持“化学机制会移动最优区间”的论点，但不能写成“已预测真实 OH/H2O2 绝对产率”。

---

## 5. LABP closure 结果

### 5.1 LABP v1：主结果模型

LABP v1 使用 low-fidelity virtual worlds 和 radius-binned latent target。

test 指标：

| 模型 | observable log10 MAE | state fraction MAE | radius-state MAE |
|---|---:|---:|---:|
| LABP v1 | 0.634 | - | - |
| LABP v1 + radius bins | 0.533 | 0.00745 | 0.00149 |

解释：

- v1 可以较好复现 simulated prior worlds 的 observable。
- radius-binned v1 同时保留了潜在半径-状态分布分解。
- 这应该作为主文主要 internal validation 结果。

### 5.2 LABP v2：corrected/formal stress test

v2 接入 residual-corrected virtual worlds 和 formal state correction。

test 指标：

| 模型 | observable log10 MAE | state fraction MAE | radius-state MAE |
|---|---:|---:|---:|
| v1 radius low-fidelity | 0.533 | 0.00745 | 0.00149 |
| v2 formal corrected | 2.699 | 0.00646 | 0.00184 |

v2 现象：

- latent state MAE 仍然很低。
- observable error 明显增大，主要来自 corrected OH/KI 动态范围极大。
- OH robust dynamic range 从约 11.36 log10 units 增加到 76.30。
- KI robust dynamic range 从约 11.12 log10 units 增加到 94.19。

解释：

v2 不适合作为当前主预测模型，但适合作为 reduced air-chemistry residual stress test。它说明：即使 latent composition 能保持稳定，化学产率尺度的不确定性仍会显著影响 OH/KI 的绝对预测。

---

## 6. Observable heads 与状态贡献

当前主 observable heads：

- SL head：主要由 s3 SL-active 和少量 s4 over-hot 贡献。
- OH/TA batch head：主要由 s2 radical-producing，兼有 s1/s3 贡献。
- OH/TA flow RTD head：加入 residence-time distribution / residence proxy。
- H2O2 head：s2 为主，s1 和 s3 可参与。
- KI/I3- head：净氧化 head，含 OH/H2O2/O 和 reducing term。
- SCL：只作为 correlation-only proxy，不作为强定量预测目标。

### 6.1 Head weight sensitivity

512 组 head 权重扰动下 dominant state 稳定性：

| observable | dominant-state match fraction | dominant states seen |
|---|---:|---|
| SL | 1.000 | s3 |
| OH | 1.000 | s2 |
| H2O2 | 0.941 | s1 / s2 |
| KI | 0.953 | s1 / s2 |

correlation-matrix sensitivity：

- median Frobenius distance：0.018。
- p90 Frobenius distance：0.050。
- max Frobenius distance：0.077。

解释：observable-state 的 qualitative decomposition 不依赖某一组精确 head weights，但绝对数值仍依赖 head 权重，不能过度宣称绝对预测。

### 6.2 OH/TA flow RTD head

Juretic Fig. 6 检查：

- RTD/residence proxy vs OH Spearman：0.916。
- flow rate vs OH Spearman：-0.916。
- 同振幅低流量高 OH 配对：24/24。
- RTD strict ordering accuracy：1.000。
- no-RTD strict ordering accuracy：0.000，tie-aware 为 0.500。

解释：continuous-flow OH 不能只看能量密度或幅值，residence time 信息是必要的。

---

## 7. 内部验证与消融

当前 Figure 6 v3 的关键结果如下。

### 7.1 Predictive baselines

| 模型 | test observable log10 MAE | correlation distance | 是否有 latent decomposition |
|---|---:|---:|---|
| LABP | 0.634 | 0.094 | 有 |
| LABP + radius bins | 0.533 | 0.149 | 有 |
| Direct MLP | 0.648 | 0.101 | 无 |
| Tree / pi-like | 0.707 | 0.130 | 无 |
| Single scalar activity | 1.381 | 0.938 | 无 |
| Representative single bubble | 3.660 | 0.097 | 无 |

解释：

- direct MLP 并不是预测失败；它的 observable MAE 接近 LABP。
- 但 direct MLP 没有可解释 latent decomposition，不能回答“哪些气泡子群贡献了哪些 observable”。
- single scalar activity 明显失败，支持“多指标不能压成一个活性标量”的核心主张。
- representative single bubble 明显失败，支持“需要 population integration”。

### 7.2 Mechanism ablations

| 消融 | 关键结果 | 解释 |
|---|---|---|
| no shielding | mean paired observable log10 MAE 1.178；高 attenuation/high pressure 下 SL/OH/H2O2/KI median shifts = 0.295/0.262/0.258/0.244 | shielding 对高驱动/高密度响应有机制性限制作用 |
| fixed distribution | mean paired log10 MAE 0.711；radius-frequency slope 从 -0.519 变为 0.010 | 动态半径分布不是装饰模块 |
| no energy cap | 19.17% worlds 触发 energy cap；active worlds 中 SL/OH/H2O2/KI median shifts = 0.623/0.623/0.549/0.054 | energy budget 主要约束 magnitude |
| threshold gate | threshold-active fraction 0.990；state-fraction MAE 0.049；active median shifts = -0.449/-0.102/-0.022/-0.004 | threshold gate 会选择性改变强塌陷状态组成 |
| freely learned states | scaled-log observable RMSE 0.0006，但 ARI vs physics states 0.036 | 自由 latent labels 可重构 observable，但不可解释 |
| no reduced-chemistry correction | OH/H2O2 peak location 80% 频率组发生变化 | 化学机制影响最优区间 |
| no RTD | no-RTD 无法复现 Juretic flow ordering | flow head 需要 residence 信息 |

当前内部验证结论：

1. LABP 的价值不是比 direct MLP 数值误差小很多，而是保留了可解释 latent state/radius decomposition。
2. no-states 和 single-scalar 的对比是最关键证据。
3. shielding、dynamic radius distribution、energy budget、threshold gate 的功能不同，应在论文中分别解释。

---

## 8. 外部文献 model checking

文献数据没有进入训练，只作为外部检查。

### 8.1 Kanthale 2008：SL / H2O2 趋势

| observable | rows | Spearman | normalized RMSE | exp peak power | model peak power |
|---|---:|---:|---:|---:|---:|
| SL | 22 | 0.963 | 0.351 | 19.5 W | 19.5 W |
| H2O2 | 22 | 0.898 | 0.189 | 29 W | 15 W |

解释：

- SL 趋势和峰值功率对应较好。
- H2O2 趋势较好，但峰值功率偏移，符合“SL 与 H2O2 不完全同源”的讨论空间。

### 8.2 RSC 2025：多指标相关性结构

当前 RSC 2025 数据闭合方式更严格：ESI Tables S3-S6 提供了 setting-level SL/SCL ASA 和 Peff 数据；KI/I3-、H2O2 和 total ROS 没有在 ESI 中提供逐设置原始表，因此只使用文章 Fig. 15 reported correlations 做多指标相关性检查。

当前已生成：

- `data/literature/rsc_2025.csv`：120 行 SL/SCL setting-level ESI 数据，覆盖 3 个体积、4 个功率和 10 个频率。
- `data/literature/extracted/rsc_2025_reported_correlations.csv`：20 行 Pearson/Spearman reported correlations。
- `docs/literature_rsc_2025_data_closure.md`：数据闭合和限制说明。

selected SCL proxy：`population_fraction_v2`。

| correlation type | pair MAE | pair RMSE | matrix Frobenius distance | matrix mean abs error |
|---|---:|---:|---:|---:|
| Pearson r | 0.240 | 0.277 | 1.238 | 0.192 |
| Spearman rho | 0.183 | 0.215 | 0.962 | 0.147 |

SCL proxy sensitivity 显示：

- `flux_v1` 会把 SCL 与其他 ROS 指标预测得过强相关。
- `population_fraction_v2` 更能保留 SCL correlation mismatch。

解释：

当前 RSC 检查支持“多 observable 不等价”的方向，但相关性误差仍不小。第一篇中建议把 RSC 作为 correlation structure model-checking，而不是强定量验证。

### 8.3 Juretic 2015：20 kHz batch vs continuous flow OH

主要结果：

- batch median OH / flow median OH ratio：6.13。
- batch max OH / flow max OH ratio：3.95。
- same energy bin 中 batch > flow fraction：1.0。
- continuous flow 中 residence proxy vs OH Spearman：0.916。
- flow rate vs OH Spearman：-0.916。

解释：

这支持 OH/TA flow head 中必须考虑 residence time，而不是只用 energy density。

---

## 9. 当前主图状态

| 图 | 内容 | 当前状态 |
|---|---|---|
| Figure 1 | framework：声场 -> 单泡 -> states -> LABP -> heads -> literature check | 已生成 |
| Figure 2 | multi-frequency single-bubble phase maps + corrected maps | 已生成 |
| Figure 3 | physics-defined state partition | 已生成 |
| Figure 4 | latent radius-state population prediction | 已生成主文版 v2，包含 simulation、LABP prediction 和 absolute error，并导出 PNG/PDF/panel 数据 |
| Figure 5 | observable decomposition | 已生成 |
| Figure 6 | internal validation + ablation | 已生成 v3，内部验证链条已闭合 |
| Figure 7 | external literature checks | 已生成 |

补充图包括：

- reduced-chemistry sensitivity。
- head weight sensitivity。
- no-RTD ablation。
- shielding sanity。
- attenuation sensitivity。
- spatial smoothness。
- LABP v1 vs v2 comparison。

---

## 10. 当前结果是否符合原方案预期

总体判断：基本符合“收缩版 LABP v2.0 方案”的预期，但要谨慎陈述。

符合预期的部分：

1. 已完成从单泡仿真到 LABP closure 的可复现计算链条。
2. physics-defined states 的必要性有消融支持。
3. single scalar activity 不能解释多 observable 结构，核心主张得到支持。
4. dynamic radius distribution、shielding、threshold、energy budget 都有对应机制诊断。
5. 文献检查没有用于训练，符合投稿叙事。
6. SCL 已被降级为 correlation-only proxy，没有过度承诺绝对预测。
7. reduced-chemistry sensitivity 被定位为 sensitivity/correction，而不是全空间校准真值。

需要谨慎的部分：

1. direct MLP observable MAE 与 LABP 接近，因此不能把 LABP 写成“预测精度显著优于直接 ML”。应写成“LABP 在保持可解释 latent decomposition 的同时达到相近预测精度”。
2. reduced-chemistry v0 对 OH/H2O2 的 correction 很强，v2 observable MAE 变大，说明当前 reduced air-chemistry residual correction 只能作为机制敏感性。
3. RSC 2025 correlation matrix distance 仍不小，只适合支持多指标不等价，不适合宣称强定量复现。
4. 当前 virtual worlds 是 physically plausible prior ensemble，不是真实气泡群反演。不能写“recovered true bubble population”。
5. energy budget 当前是 magnitude cap，不改变 state fractions；threshold gate 才是改变强状态组成的约束。

---

## 11. 建议和专家重点讨论的问题

建议和专家讨论以下问题：

1. 五个 physics-defined states 是否合理？
   - 尤其是 s1 interfacial ROS 和 s2 radical-producing 的物理边界是否需要调整。
   - s4 over-hot consuming 是否应放在主文，还是放入补充材料。

2. observable heads 的物理形式是否足够保守？
   - SL head 是否可以只写为 high-temperature collapse proxy。
   - H2O2 head 中 recombination / consumption 项是否需要更明确的先验范围。
   - KI net oxidation head 是否需要弱化具体权重，只强调符号约束和敏感性。

3. reduced-chemistry correction 应如何表述？
   - 建议只写“mechanism-sensitive correction shifts optimum regions”。
   - 不建议写“reduced air-chemistry predicts true OH/H2O2 yields”。

4. RSC 2025 model-checking 是否足够？
   - 目前使用 ESI 的 setting-level SL/SCL 表和 Fig. 15 reported correlation matrix。
   - KI/I3-、H2O2、total ROS 的逐设置原始数据没有在 ESI 中公开，因此不能声称已提取完整多指标 setting-level 数据。

5. Figure 4 是否需要升级为空间分辨图？
   - 当前主文版是 radius-binned `n(R0,s)` true/pred/error。
   - 如果专家认为“spatio-temporal distribution”对 Ultrasonics Sonochemistry 更重要，可以加一张 supplement 展示 `N(x)` 或 `state fraction(x)`。

6. 是否需要小规模自有实验？
   - 当前无自有实验也可形成理论/计算论文。
   - 但如果能补同一反应器下 SL、KI、H2O2、TA/OH 的 2-3 个频率/功率点，会显著降低“纯仿真脱离真实体系”的审稿风险。

---

## 12. 建议的论文定位

建议投稿定位：

> A reduced-order, simulation-trained mechanistic closure model that introduces a physically constrained, state-resolved latent active bubble population to explain why sonochemical observables are correlated but non-equivalent.

不建议定位：

> A machine-learning model for predicting sonochemical yields from ultrasound frequency and power.

论文贡献应写成：

1. 建立声场、单泡 chemo-dynamics、population-prior virtual worlds 和 observable heads 的可复现仿真框架。
2. 提出 physics-defined, state-resolved LABP closure，把不可直接观测的活性气泡群作为中间层。
3. 通过消融证明 latent states、dynamic radius distribution、shielding、threshold、RTD 等模块不是装饰，而是对应具体机制。
4. 用 Kanthale、RSC 2025、Juretic 做外部 model checking，验证趋势、相关性结构和机制解释是否与文献相容。

---

## 13. 当前最重要的限制

必须在论文中明确：

1. 目前没有直接实验成像或本地实验标定，不能声称恢复真实气泡群。
2. 文献声压、nuclei distribution、耦合效率、光学标定和脱气状态不完整，因此不主张无标定绝对预测。
3. reduced-chemistry sensitivity v0 是 reduced correction target，不是完整校准反应网络。
4. SCL 只作为 correlation-only check，不做绝对强度预测。
5. LABP 的训练世界是 physically plausible prior worlds，不是真实反应器的唯一 ground truth。
6. 当前模型主要适用于 water/air/single-frequency 条件。

---

## 14. 一句话总结

当前结果已经足以支撑一篇以机制闭合模型为核心的计算论文雏形：LABP 的优势不在于单纯超过 direct ML 的预测误差，而在于它用受物理约束的潜在气泡状态分布解释了为什么 SL、OH、H2O2、KI 和 SCL 这些声化学指标既会相关，又不能被同一个活性标量完全替代。

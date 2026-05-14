# LABP v2.0 ToDoList

项目目标：完成一个面向 Ultrasonics Sonochemistry 的 physics-constrained, state-resolved latent active bubble population closure 研究方案，证明多种声化学 dosimetry 指标不是同一个“声化学活性标量”的不同读数，而是不同潜在气泡子群的积分响应。

进度标记：

* `[ ]` 未开始
* `[~]` 进行中
* `[x]` 已完成
* `P0` 必须完成，决定论文主线
* `P1` 重要，支撑投稿质量
* `P2` 可选增强或补充材料

完成标准：每个任务只有在“交付物”和“验收标准”都满足后才能勾选为 `[x]`。

⸻

## 0. 项目初始化与复现框架

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 建立项目目录结构 | `src/`, `configs/`, `data/`, `scripts/`, `notebooks/`, `results/`, `figures/`, `docs/` | 所有后续代码、数据、图表有固定位置 |
| [x] | P0 | 固定 Python/Julia/MATLAB 环境 | `environment.yml` 或 `requirements.txt` | 新环境可一键安装主要依赖 |
| [x] | P0 | 建立实验配置系统 | `configs/*.yaml` | 频率、声压、气泡半径、反应器参数不硬编码 |
| [x] | P0 | 建立随机种子和运行日志规范 | `runs/` 或 `results/run_registry.csv` | 每次训练和仿真可追溯配置、时间、版本 |
| [x] | P1 | 建立文献和引用库 | `docs/references/references.bib` 和 `docs/references/literature_manifest.csv` | Kanthale、RSC 2025、Juretic、Zhu 2025、Yasui、Kalmár 等核心文献已记录 |

⸻

## 1. 文献数据与验证协议锁定

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 锁定三组外部验证集 | `docs/literature_validation_protocol.md` | 明确 Kanthale、RSC 2025、Juretic 各自验证什么 |
| [x] | P0 | 制定文献数据不参与训练规则 | 协议文档中的 “No literature fitting” 小节 | 明确 one-point calibration、normalized trend、correlation matrix 规则 |
| [x] | P0 | 提取 Kanthale 2008 数据 | `data/literature/kanthale_2008.csv` | 包含频率、功率、SL、H₂O₂、单位和数据来源 |
| [x] | P0 | 闭合 RSC 2025 多指标验证数据 | `data/literature/rsc_2025.csv`；`data/literature/extracted/rsc_2025_reported_correlations.csv`；`docs/literature_rsc_2025_data_closure.md` | ESI Tables S3-S6 的 setting-level SL/SCL 已完整抽取；KI/I₃⁻、ROS、H₂O₂ 使用 Fig. 15 reported correlations，不声称 ESI 提供逐设置原始 dosimetry 数据 |
| [x] | P0 | 提取 Juretic 2015 OH/TA 数据 | `data/literature/juretic_2015.csv` | Fig. 9 batch/flow energy-density 与 Fig. 6 flow-rate vs 2-HTA 已近似数字化；exact RTD 未报道 |
| [x] | P1 | 记录每个文献数据的不确定性 | `docs/literature_uncertainty.md` | 明确缺失声压、nuclei distribution、标定方式等限制 |
| [x] | P1 | 建立 Zhu 2025 baseline 信息 | `docs/baseline_zhu_2025.md` | 明确 CatBoost/Π-groups baseline 的输入、输出和对照方式 |

⸻

## 2. 单泡 Keller-Miksis 仿真

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 实现 Keller-Miksis ODE | `src/single_bubble/km_solver.*` | 可输入 `R0, Pa, f, fluid, gas` 并输出 `R(t), Rdot(t)` |
| [x] | P0 | 实现基础热力学和气体状态模块 | `src/single_bubble/thermo.*` | 可计算 `T_g(t)`, `p_B(t)`, `E_abs` 等特征 |
| [x] | P0 | 实现 solver failure 标记 | 输出字段 `failure_flag`, `failure_reason` | 极端塌陷、数值发散、非物理解被明确记录 |
| [x] | P0 | 建立单泡参数采样器 | `scripts/generate_single_bubble_grid.*` | 覆盖 20 kHz-2 MHz、0.05-0.8 MPa、0.1-30 μm |
| [x] | P0 | 完成小规模 sanity check | `results/single_bubble/sanity_check.*` | 典型参数下 R(t)、Tmax、Rmax/R0 曲线物理合理 |
| [x] | P1 | 增加阈值区加密采样 | `configs/single_bubble_dataset_v1.yaml` | `threshold_boundary` stratum 已纳入 5k preview 和 dataset_v1 配置 |
| [x] | P1 | 增加 OOD 测试划分 | `data/single_bubble/dataset_v1_sampling_preview_5k.csv` | 已包含 train/val/test 以及 `ood_frequency`, `ood_radius` 划分 |

⸻

## 3. Low-Fidelity 声化学代理

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 实现 OH thermal/Arrhenius proxy | `src/chemistry/low_fidelity.*` | 输出 `Phi_OH_low` |
| [x] | P0 | 实现 H₂O₂ proxy | `src/chemistry/low_fidelity.*` | 输出 `Phi_H2O2_low` 或由 OH escape 组合得到 |
| [x] | P0 | 实现 SL proxy | `src/chemistry/low_fidelity.*` | 输出 `Phi_SL_low` |
| [x] | P0 | 实现 interfacial ROS proxy | `src/chemistry/low_fidelity.*` | 输出 `Phi_interface` |
| [x] | P0 | 实现 reducing / consumption proxy | `src/chemistry/low_fidelity.*` | 输出 `Phi_red` 或 `Phi_consume` |
| [x] | P0 | 生成 10^5 级 low-fidelity 单泡数据 | `data/single_bubble/dataset_v1_100k_low_fidelity.csv`；`results/single_bubble/dataset_v1_100k_coverage/`；`results/single_bubble/dataset_v1_100k_quality_summary.csv` | 100000 行已生成；failure fraction 0.17%；`s0-s4` 均有覆盖，`s4` 无低温误判 |
| [x] | P1 | 绘制初版单泡相图 | `figures/draft/Fig2_phase_maps.*` | 显示 `Tmax`, `OH`, `H2O2`, `SL` 的 R0-Pa 分布 |

⸻

## 4. Reduced-Chemistry Sensitivity 化学机制敏感性

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 确定 reduced air-chemistry sensitivity 反应网络 | `docs/high_fidelity_chemistry.md` | v0 reduced network 已覆盖 H₂O/O₂/N₂/H/O/OH/HO₂/H₂O₂/N/NO/NO₂；明确为 correction target，不作为绝对产率模型 |
| [x] | P0 | 设计 10^3-10^4 代表点采样 | `configs/high_fidelity_points.yaml`；`data/single_bubble/high_fidelity_points_v0.csv` | 已选 1084 个代表点，覆盖 s4 dominant、高温尾部、radical-producing、SL-active、threshold、高压和 controls |
| [x] | P0 | 实现 reduced air-chemistry sensitivity 求解器 | `src/chemistry/high_fidelity.py`；`scripts/run_high_fidelity_points.py` | 已对 1084 点输出 reduced-chemistry `q_high`；总体 32.8 rows/s，failure fraction 0.18% |
| [x] | P0 | 记录 solver failure 和 stiff regimes | `data/single_bubble/high_fidelity_failures.csv` | 已记录 2 个 KM re-integration overflow failure；inactive chemistry-window fraction 24.35%，未静默删除 |
| [x] | P1 | 训练 residual correction 模型 | `src/models/residual_correction.py`；`results/high_fidelity/residual_correction_v0/` | 已训练 clipped log-space residual model；test ΔMAE OH=13.18、H₂O₂=17.30，OH test R²=0.641、H₂O₂ test R²=0.323 |
| [x] | P1 | 评估化学机制敏感性 | `results/high_fidelity/mechanism_sensitivity.md`；`figures/draft/high_fidelity_v0_sensitivity.*` | 已量化 reduced-vs-low OH/H₂O₂ residual；overall median Δlog10 OH=-21.86、H₂O₂=-42.32，说明必须做 residual correction 而非直接替换 |
| [x] | P1 | 更新单泡相图为校正版 | `data/single_bubble/phase_maps_multifrequency_corrected.csv`；`figures/draft/Fig2_phase_maps_corrected.*` | 已生成 low vs corrected OH/H₂O₂ phase maps；corrected peak 位置在 OH/H₂O₂ 的 5 个频率组中均有 80% 发生变化 |

⸻

## 5. 单泡 Surrogate `S_phi`

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 定义 surrogate 输入输出 | `docs/surrogate_spec.md`；`configs/single_bubble_surrogate_v1.yaml` | 已定义 10 个输入特征、15 个 `q_phi` 输出、log-transform 和 failure handling |
| [x] | P0 | 实现 MLP/Fourier-feature MLP baseline | `src/models/single_bubble_surrogate.py`；`scripts/train_single_bubble_surrogate.py` | 两个 baseline 均可训练、保存和评估 |
| [x] | P0 | 使用 log-space loss 训练 surrogate | `results/surrogate/surrogate_v1_mlp_baseline/`；`results/surrogate/surrogate_v1_fourier_mlp_baseline/` | 已输出 log-MAE、log-RMSE、R²；MLP test mean `R2_log10=0.916` |
| [x] | P0 | 测试阈值区和 OOD 性能 | `results/surrogate/ood_eval.md`；`results/surrogate/failure_classifier_eval.md` | OOD 误差已报告；failure-risk classifier 已训练，作为软风险排序而非硬 gate |
| [x] | P1 | 尝试 mixture-of-experts surrogate | `src/models/single_bubble_surrogate.py`；`models/single_bubble_surrogate/surrogate_v1_moe_mlp_baseline.pt`；`results/surrogate/surrogate_v1_moe_comparison.csv` | MoE 已训练并优于 MLP balanced baseline；gate 未塌缩 |
| [~] | P1 | 冻结可复现实验版本 | `models/single_bubble_surrogate/surrogate_v1_moe_mlp_baseline.pt`；chemical/light sensitivity: `models/single_bubble_surrogate/surrogate_v1_moe_mlp_target_weighted.pt`；risk model: `models/single_bubble_surrogate/surrogate_v1_failure_risk_hgb.joblib` | MoE 与 failure-risk model 已具备；冻结前建议做 LABP 接入 smoke test |

⸻

## 6. 物理定义气泡状态 `s0-s4`

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 定义 `s0` low-activity / stable 判据 | `docs/state_definitions.md` | 基于低 `Rmax/R0`, `Tmax`, `E_abs` |
| [x] | P0 | 定义 `s1` interfacial ROS 判据 | `docs/state_definitions.md` | 基于 `Phi_interface` 高、bulk escape 中等 |
| [x] | P0 | 定义 `s2` radical-producing 判据 | `docs/state_definitions.md` | 基于 OH/H₂O₂ 高产窗口 |
| [x] | P0 | 定义 `s3` SL-active 判据 | `docs/state_definitions.md` | 基于 `Phi_SL` 和强塌陷特征 |
| [x] | P0 | 定义 `s4` over-hot consuming 判据 | `docs/state_definitions.md` | 基于高 `Tmax`、`Phi_red` 或 consumption proxy |
| [x] | P0 | 实现 `pi_phys(s | q_phi)` | `src/models/state_prior.*` | 输出 5 个状态的 soft probability |
| [x] | P0 | 绘制 physics-defined state partition | `figures/draft/Fig3_state_partition.*` | 展示状态来自单泡相图而非任意聚类 |
| [~] | P1 | 做状态阈值敏感性分析 | `results/states/state_sensitivity_overhot_focused/` | 已完成 `s4` over-hot gate 初版敏感性；仍需扩展到完整状态阈值组合 |

⸻

## 7. 理想声场与 Shielding

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 实现 uniform pressure reactor | `src/acoustics/fields.py` | smoke test 中已输出空间点上的 `Pa0(x)` |
| [x] | P0 | 实现 standing-wave reactor | `src/acoustics/fields.py` | smoke test 中已输出 idealized standing-wave `Pa0(x)` |
| [x] | P0 | 实现 horn near-field reactor | `src/acoustics/fields.py` | 已实现 idealized near-field representation，不是校准 horn 仿真 |
| [x] | P0 | 实现 mean-field attenuation | `src/acoustics/fields.py`；`results/acoustics/attenuation_sensitivity.md` | 已实现 path-integrated mean-field attenuation，并完成 bounded sensitivity proxy 分析；`attenuation_strength` 明确为 nuisance/sensitivity parameter，不作为已校准声衰减系数 |
| [x] | P0 | 实现 energy budget constraint | `src/constraints/energy.py` | 已在 virtual worlds 中加入 absorbed/available energy proxy；超预算时统一缩放 `n_density_m3_m`，当前为诊断性约束而非校准功率平衡 |
| [x] | P0 | 实现 cavitation threshold constraint | `src/constraints/threshold.py`；`results/ablations/threshold_constraint/` | 已实现 Minnaert-aware soft gate；低于 `P_th(R0,f)` 时选择性惩罚 s2-s4，state-fraction MAE 0.049、radius-state MAE 0.0041 |
| [x] | P1 | 实现空间平滑约束 | `src/constraints/smoothness.py`；`results/acoustics/spatial_smoothness.md` | 已实现 `N_theta(x)` log-density graph smoothness penalty；standing-wave 权重 1.0、horn near-field 权重 0.25，constant-field sanity penalty 为 0 |
| [x] | P1 | 检查 shielding 对高功率 plateau 的影响 | `results/acoustics/shielding_sanity.md` | 已完成 standalone shielding sanity；高 attenuation/high pressure 子集中 no-shielding 使 SL/OH/H₂O₂/KI median log10 shift = 0.295/0.262/0.258/0.244，支持 limiting effect，不主张已校准真实 plateau |

⸻

## 8. Population-Prior Worlds

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 定义 nuisance variable `u` | `docs/population_priors.md` | 已包含 nuclei、`eta_ac`、attenuation、spatial focus、fragmentation 等 |
| [x] | P0 | 实现 nuclei distribution priors | `src/population/priors.py` | 已支持三类 mixture-lognormal nuclei modes |
| [x] | P0 | 实现 acoustic coupling priors | `src/population/priors.py` | `eta_ac` 可采样并进入 virtual-world uncertainty |
| [x] | P0 | 实现 spatial kernel priors | `src/population/priors.py` | 已支持 pressure-weighted spatial preference，适配三类声场 |
| [x] | P0 | 实现 survival / fragmentation priors | `src/population/priors.py` | 已实现压力激活和大半径高压 fragmentation penalty |
| [x] | P0 | 生成 virtual prior-world 数据 | `data/virtual_worlds/population_prior_v1_2k/` | v1 已生成 2160 个 worlds；覆盖 3 类反应器、8 个频率、6 个声压和 nuisance priors |
| [x] | P1 | 验证 prior worlds 多样性 | `results/virtual_worlds/population_prior_v1_2k/summary.csv` | v1 已显示三类反应器下 observables、failure risk 和 `Pa_eff` 的动态范围 |

⸻

## 9. LABP 闭合模型

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 实现 mixture-lognormal `n_theta(x,R0|xi,u)` | `src/models/labp_population.py` | K=3 默认 head 已实现；softplus 非负密度、softmax mixture weights、lognormal radius density 和可选空间权重 smoke test 通过 |
| [x] | P0 | 实现状态修正 `pi_theta ∝ pi_phys exp(r_theta)` | `src/models/labp_states.py` | 已实现 physics-prior correction、概率归一化、state-fraction 积分和 KL 正则接口 |
| [x] | P0 | 实现 KL state-prior loss | `src/losses/labp_smoke_loss.py` | 已接入正式 `KL(pi_theta || pi_phys)` 概率/ logits 两种接口，并保留 smoke loss |
| [x] | P0 | 实现 LABP 主损失 | `src/losses/labp_smoke_loss.py` | `labp_formal_loss` 已包含 observable MSE、state supervision、state-prior KL，并支持 energy/threshold/smoothness penalty 接入 |
| [x] | P0 | 实现 nuisance marginalization | `src/inference/marginalize_u.py`；`results/inference/nuisance_marginalization_smoke/` | 2160 个 virtual worlds 已按 144 个 condition 边缘化；输出 mean/std/q10/q50/q90 uncertainty band |
| [x] | P0 | 训练 LABP closure smoke test | `data/virtual_worlds/labp_closure_smoke_v0/`；`models/labp_closure/labp_closure_smoke_v0.pt`；`results/labp/labp_closure_smoke_v0/` | 108-world 双头 MLP 已训练；test state-fraction MAE mean 0.046，observable log10 MAE mean 2.277 |
| [x] | P0 | 训练 LABP v1 | `results/labp/labp_closure_v1/` | test observable log10 MAE mean 0.634；state-fraction MAE mean 0.0107；correlation distance 0.0938 |
| [x] | P0 | 训练 radius-binned LABP closure | `results/labp/labp_closure_v1_radius/`；`models/labp_closure/labp_closure_v1_radius.pt` | 预测 12-bin × 5-state `n(R0,s)` 离散分布；test radius-state MAE mean 0.00149 |
| [x] | P1 | 接入 corrected surrogate / formal LABP v2 训练配置 | `configs/population_prior_v2_corrected.yaml`；`configs/labp_closure_v2_formal.yaml`；`results/labp/labp_closure_v2_formal/` | 2160 个 corrected worlds 已生成；formal `pi_phys -> pi_theta` 训练完成，test observable log10 MAE mean 2.699、state-fraction MAE mean 0.00646、radius-state MAE mean 0.00184 |
| [x] | P1 | 生成 v1 vs v2 对比表和诊断图 | `results/labp/v1_v2_comparison/`；`figures/draft/labp_v1_v2_comparison.*` | 已比较 observable error、state MAE、radius-state MAE、OH/KI 动态范围和 residual correction shift；结论为 v2 适合作为 reduced air-chemistry residual stress test |
| [x] | P1 | 绘制 latent population predictions | `figures/draft/Fig4_radius_binned_latent_population_v1.png` | 已展示 held-out worlds 下 true vs predicted radius-binned `n(R0,s)`；空间分辨 `n(x,R0,s)` 仍待后续扩展 |

⸻

## 10. Observable Heads

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 实现 SL head | `src/observables/heads.py` | 已重构为 `sl_head` + `ObservableHeadConfig`，默认由 s3/s4 与 `Phi_SL` 贡献；与旧实现行为等价 |
| [x] | P0 | 实现 OH/TA batch head | `src/observables/heads.py` | 已重构为 `oh_ta_batch_head`，默认由 s1/s2/s3 与 `Phi_OH` 贡献；TA absolute calibration 保留给文献 one-point scale |
| [x] | P0 | 实现 OH/TA flow RTD head | `src/observables/oh_flow_head.py` | 已实现 RTD 积分形式 `Y_OH,flow = source_rate * int A(t)E(t)dt`；Juretic Fig. 6 检查 Spearman(RTD head, OH)=0.960，same-amplitude strict accuracy=1.000 |
| [x] | P0 | 实现 H₂O₂ head | `src/observables/heads.py` | 已重构为 `h2o2_head`，生成、recombination、over-hot consume 项均可配置；head 权重敏感性已完成 |
| [x] | P0 | 实现 KI/I₃⁻ net oxidation head | `src/observables/heads.py` | 已重构为 `ki_net_oxidation_head`，OH/H₂O₂/还原项非负权重集中配置；head 权重敏感性已完成 |
| [x] | P1 | 实现 SCL correlation proxy | `src/observables/scl_check.py` | 已实现多种 correlation-only proxy；当前默认展示 `population_fraction_v2`，`flux_v1` 保留为过强相关对照，不进入主训练目标 |
| [x] | P1 | 绘制 observable decomposition | `figures/draft/Fig5_observable_decomposition_v1.*` | 已按 observable head 组件展示 SL/OH/H₂O₂/KI/SCL* 的状态贡献 |
| [x] | P1 | 做 head 权重敏感性分析 | `results/observables/head_sensitivity/head_sensitivity.md` | 512 组权重扰动下 SL/OH dominant state 100% 稳定，H₂O₂ 94.1%、KI 95.3%；median corr distance 0.018 |

⸻

## 11. 内部验证与消融

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 训练 direct MLP baseline | `results/baselines/direct_mlp/` | 已将 no-states observable-only MLP 整理为正式 direct baseline；test log10 MAE mean 0.648，但无 latent decomposition |
| [x] | P0 | 训练 CatBoost / Π-groups baseline | `results/baselines/catboost_pi/` | 已完成 CatBoost/HGB raw 与 pi-like direct tree baseline；最佳 `hgb_pi_like` test log10 MAE mean 0.707，无 latent decomposition |
| [x] | P0 | 实现 fixed bubble distribution baseline | `data/virtual_worlds/population_prior_v1_fixed_distribution/`；`results/ablations/mechanism_v1/` | 固定分布使半径-频率响应斜率从 full 的 -0.519 变为 0.010，radius-state MAE 0.0177 |
| [x] | P0 | 实现 single-bubble representative baseline | `results/baselines/single_bubble/` | 使用 Minnaert `R0*` + `Pa_eff_max` 最近单泡响应；test log10 MAE mean 3.660，明显弱于 LABP |
| [x] | P0 | 做 no latent states 消融 | `results/ablations/no_states/labp_closure_v1/` | direct MLP test observable log10 MAE mean 0.648；无 latent decomposition 输出 |
| [x] | P0 | 做 single scalar activity 消融 | `results/ablations/single_scalar_activity/labp_closure_v1/` | single-scalar test observable log10 MAE mean 1.381，correlation distance 0.938，明显弱于 LABP v1 |
| [x] | P0 | 做 no shielding 消融 | `data/virtual_worlds/population_prior_v1_no_shielding/`；`results/ablations/mechanism_v1/` | 高 attenuation/high pressure 子集关闭 shielding 后 OH/H2O2/KI median log10 shift 约 0.24-0.31，SL shift 约 0.30-0.36 |
| [x] | P0 | 做 no energy constraint 消融 | `results/ablations/no_energy/` | 19.17% worlds 触发 budget cap；no-energy 在 active rows 中使 SL/OH/H₂O₂ median log10 shift 分别约 0.623/0.623/0.549；v1 统一缩放不改变 state fractions |
| [x] | P0 | 做 formal threshold constraint diagnostic | `results/ablations/threshold_constraint/`；`figures/draft/threshold_constraint_diagnostic_v1.png` | 阈值门控使 s2/s3/s4 全局 fraction 分别下降 0.063/0.050/0.0006；threshold-active rows 中 SL/OH/H₂O₂/KI median log10 shift 为 -0.449/-0.102/-0.022/-0.004 |
| [x] | P1 | 做 freely learned states 消融 | `results/ablations/free_states/` | 自由 5-component NMF 可重构 observable（scaled-log RMSE 0.0006），但对 physics states 对齐弱：median cosine 0.621、state-weight MAE 0.237、ARI 0.036 |
| [x] | P1 | 完成 no reduced-chemistry correction phase-map 消融 | `results/ablations/no_hf_correction/` | residual correction artifact 已存在；low-vs-corrected phase-map peak 在 OH/H₂O₂ 的 5 个频率组中均有 80% 发生位置变化，median pressure shift 0.167 MPa |
| [x] | P1 | 做 no RTD flow OH 消融 | `results/ablations/no_rtd/` | Juretic Fig. 6 同振幅配对 24 个；RTD strict accuracy 1.000，no-RTD strict accuracy 0.000（tie-aware 0.500） |
| [x] | P0 | 汇总内部验证图 | `figures/draft/Fig6_internal_validation_ablation_v3.*`；`figures/draft/Fig6_internal_validation_submission.*`；`results/figures/fig6_internal_validation_submission/` | v3 汇总了 direct/tree/single-bubble baselines、机制消融和 threshold gate；submission 版进一步纳入 grouped holdouts 并按模型角色重排 |

当前内部验证判断见 `docs/work/2026-05-12_internal_validation_status.md`。direct MLP 与 single-bubble representative baseline 已补齐，详见 `docs/work/2026-05-12_direct_mlp_and_single_bubble_baselines.md`。CatBoost/tree baseline 与 head sensitivity 已完成，详见 `docs/work/2026-05-12_catboost_tree_and_head_sensitivity.md`。energy budget diagnostic / no-energy ablation 已完成，详见 `docs/work/2026-05-12_energy_budget_no_energy_ablation.md`。formal threshold constraint 已完成，详见 `docs/work/2026-05-12_formal_threshold_constraint.md`。Figure 6 v3 内部验证总图与总表已纳入 threshold gate，详见 `docs/work/2026-05-12_fig6_internal_validation.md`。P1 的 free states / no-RTD / no-HF 适用性诊断已补齐，详见 `docs/work/2026-05-12_internal_validation_p1_completion.md`。

⸻

## 12. 外部文献 Model Checking

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 实现 one-point calibration 工具 | `src/validation/literature_metrics.py` | 已实现 one-point scale，并输出到 Kanthale point-level 检查表 |
| [x] | P0 | 实现 normalized trend 指标 | `src/validation/literature_metrics.py` | 已输出 Spearman、trend sign、normalized RMSE |
| [x] | P0 | 实现 correlation matrix distance | `src/validation/literature_metrics.py` | 已输出 `D_corr` 和 pairwise errors |
| [x] | P0 | Kanthale SL/H₂O₂ 外部检查 | `results/literature/kanthale/` | 已输出 normalized trends、peak power 和 metric 表；SL Spearman 0.963，H₂O₂ Spearman 0.898 |
| [x] | P0 | RSC 2025 多指标相关性检查 | `results/literature/rsc_2025/` | 已输出 reported vs model correlation matrix 和 SCL proxy sensitivity；selected `population_fraction_v2` 的 Spearman distance 为 0.962 |
| [x] | P0 | Juretic batch/flow OH 检查 | `results/literature/juretic/` | Fig. 9 ordering/trend check 已完成；Fig. 6 residence proxy vs OH Spearman = 0.916；低流量高 OH 配对 24/24 |
| [x] | P1 | 汇总 uncertainty coverage | `results/literature/uncertainty_coverage.md` | 已生成 literature uncertainty/order diagnostics；明确为 nuisance-prior band inclusion、SCL proxy-envelope inclusion 和 ordering consistency，不作为 calibrated coverage |
| [x] | P0 | 绘制外部验证图 | `figures/draft/Fig7_external_literature_checks_v1.*` | 已包含 Kanthale、Juretic 与 RSC 2025；另生成 Juretic Fig. 6 flow-rate/residence proxy 图 |

⸻

## 13. 主文图表

| 状态 | 优先级 | 图 | 内容 | 完成标准 |
|---|---|---|---|---|
| [x] | P0 | Figure 1 | Framework | 已生成 `figures/draft/Fig1_framework_v1.png` 和 PDF，显示声场、单泡、物理状态、LABP、observable heads、文献只验证 |
| [x] | P0 | Figure 2 | Single-bubble phase maps | 已生成 submission-readable `figures/draft/Fig2_phase_maps_submission_v2.png`；主图保留 `Tmax`, OH proxy, SL proxy，H₂O₂ 相图留在完整/补充输出 |
| [x] | P0 | Figure 3 | Physics-defined state partition | 已生成 submission-readable `figures/draft/Fig3_state_partition_submission_v2.png`，显示 s0-s4 来自单泡物理相图和频率状态占比 |
| [x] | P0 | Figure 4 | Latent population predictions | 已生成主文版 `figures/draft/Fig4_radius_binned_latent_population_v2.png` 和 PDF；包含 simulation、LABP prediction、absolute error、panel 数据与 caption notes |
| [x] | P0 | Figure 5 | Observable decomposition | 已生成 `figures/draft/Fig5_observable_decomposition_v1.png` 和 PDF，显示 SL/OH/H₂O₂/KI/SCL* 的状态贡献 |
| [x] | P0 | Figure 6 | Internal validation + grouped holdouts + ablation | 已生成 submission-readable `figures/draft/Fig6_internal_validation_submission_v2.png`；主图聚焦 baselines、scalar controls、grouped holdouts，mechanism ablation 拆到 `FigS_mechanism_ablation_submission_v2` |
| [x] | P0 | Figure 7 | External literature checks | 已生成 submission-readable `figures/draft/Fig7_external_literature_checks_submission_v2.png`；主图聚焦 Kanthale mapping sensitivity、Juretic residence ordering 和 Zhu correlation matrices，SCL proxy sensitivity 拆到补充图 |
| [x] | P1 | Supplementary figures | 参数敏感性、solver failure、uncertainty | 已整理 S1-S12 补充图 caption，覆盖 reduced-chemistry correction、head sensitivity、free states、no-RTD、shielding/attenuation/smoothness、energy/threshold 和 solver failure |

⸻

## 14. 论文写作

| 状态 | 优先级 | 章节 | 任务 | 完成标准 |
|---|---|---|---|---|
| [x] | P0 | Abstract | 写清 LABP 不是 direct ML | `manuscript/labp_manuscript_draft_v0.md` 已改为投稿版 Abstract；238 words，Highlights 为 5 条短句 |
| [x] | P0 | Introduction | 写多指标不等价和文献动机 | 已重写为投稿版；明确多指标不等价、active-bubble 既有基础、direct ML 边界和 LABP 贡献 |
| [x] | P0 | Section 2 | 写 single-bubble chemo-dynamics | 已迁入 `manuscript/elsarticle/labp_manuscript.tex`；包含 low-fidelity proxies、surrogate 和 reduced-chemistry residual stress-test 表述 |
| [x] | P0 | Section 3 | 写 physics-defined latent states | 已迁入 LaTeX Methods；主文保留 `pi_phys` 关键公式，state-score 细节放在 SI |
| [x] | P0 | Section 4 | 写 LABP closure | 已迁入 LaTeX Methods；包含 population-prior worlds、threshold、smoothness、`n_theta/pi_theta` 和 radius-binned closure |
| [x] | P0 | Section 5 | 写 observable heads | 已迁入 LaTeX Methods；包含通用 head、SL/OH 示例、H₂O₂/KI/SCL 边界 |
| [x] | P0 | Section 6 | 写 training on prior worlds | 已迁入 LaTeX Methods；包含训练 loss、baselines、mechanism ablations 和 evaluation metrics |
| [x] | P0 | Section 7 | 写 internal validation and ablation | 已在 `manuscript/labp_manuscript_draft_v0.md` 扩写完整结果段，覆盖 LABP/direct/tree/single-bubble/single-scalar/no-shielding/fixed-distribution/no-energy/threshold |
| [x] | P0 | Section 8 | 写 external model checking | 已迁入 LaTeX Results；包含 Kanthale、RSC 2025、Juretic 的核心指标和 no-fitting 规则 |
| [x] | P0 | Section 9 | 写 mechanistic interpretation | 已在 `manuscript/elsarticle/labp_manuscript.tex` 扩写投稿版 Discussion；覆盖多指标不等价、SCL、机制消融、reduced-chemistry sensitivity 和外部检查边界 |
| [x] | P0 | Limitations | 写不能恢复真实气泡群、不能无标定绝对预测 | 已在 LaTeX 草稿扩写投稿版 Limitations；明确声场、latent identifiability、化学、文献检查、SCL 和 OOD 边界 |
| [x] | P1 | Figure captions and Supplementary Information | 写主图 caption、额外公式、参数、敏感性 | 已更新为投稿式 captions v1 和 SI draft v1；新增 uncertainty/order diagnostics、S1-S12 补充图 caption 和 reproduce map |

⸻

## 15. 投稿前质量检查

| 状态 | 优先级 | 任务 | 交付物 | 验收标准 |
|---|---|---|---|---|
| [x] | P0 | 检查是否有 direct ML 式过度表述 | `docs/claim_checklist.md` | 已建立 claim checklist，列出禁用措辞和推荐表述 |
| [x] | P0 | 检查文献是否未进入训练 | `docs/submission_claim_audit.md` | 已确认只有 literature model-checking 脚本读取 `data/literature/*`，训练配置不使用文献数据 |
| [x] | P0 | 检查 SCL 是否只作为 correlation check | `docs/submission_claim_audit.md` | 已确认 LABP 训练 target 只有 SL/OH/H₂O₂/KI；SCL 只在 `correlation_checks` 和外部 proxy 中出现 |
| [x] | P0 | 检查 uncertainty band 来源 | `docs/submission_claim_audit.md` | 已确认当前只能写 virtual-world/nuisance-prior spread；不能声称 calibrated uncertainty coverage |
| [x] | P0 | 检查所有消融是否支撑主张 | `results/ablations/summary.md` | 已生成 claim-evidence 总表；覆盖 direct/tree/single-bubble/single-scalar/no-shielding/fixed-distribution/no-energy/threshold/head sensitivity |
| [x] | P0 | 复现实验全流程 | `configs/reproduce_all.yaml`；`scripts/reproduce_all.py`；`results/reproduce_all/` | artifact-mode 复现入口已通过；12 个快速复现步骤全部 ok，冻结重计算输入作为 prerequisites 检查 |
| [~] | P1 | 开源代码和数据准备 | `docs/data_code_availability.md` | 已改为所有代码和数据均放入 GitHub repository；代码/数据 license 待作者最终确认 |
| [~] | P1 | Ultrasonics Sonochemistry 投稿格式检查 | `manuscript/elsarticle/labp_manuscript.tex`; `manuscript/elsarticle/labp_manuscript.pdf`; submission checklist | 已替换作者/单位、加入 Fig.1、检查声明段并加入 GitHub 地址；通讯邮箱、基金信息、license 和最终 submission checklist 仍待最终确认 |

⸻

## 16. Major Revision 修改计划

| 状态 | 优先级 | 审稿问题 | 修改任务 | 交付物 | 验收标准 |
|---|---|---|---|---|---|
| [x] | P0 | virtual-world training 可能自证循环 | 增加 grouped / out-of-prior validation：leave-frequency-out、leave-reactor-out、leave-nuclei-family-out | `results/labp/grouped_validation/`；`manuscript/supplementary_tables/grouped_validation_v1.*` | 14 个 holdout folds 已完成；报告 observable logMAE、state MAE、radius-state MAE、correlation distance，并明确非随机 split |
| [x] | P0 | formal integral model 与 v1 direct heads 不完全一致 | 增加 latent-to-observable consistency diagnostic：用 predicted radius-state distribution 经 fixed observable heads 重算 `Y_from_pred_latent` | `results/labp/latent_head_consistency/`；`manuscript/supplementary_tables/latent_head_consistency_v1.*` | 已说明当前 v1 是 joint amortized closure；oracle fixed-head substitution 的 test latent-recomputed mean log10 MAE = 0.102 |
| [x] | P0 | state definitions 对主张过于核心但主文不足 | 主文增加 compact state-definition table，并说明 `s4` 是 rare stress state | `manuscript/elsarticle/labp_manuscript.tex` | 已加入 Table `state-definitions`；包含物理变量、score logic、主要 observable、soft/mixed 属性和 `s4` rare stress-state 说明 |
| [x] | P0 | single-bubble/proxy 方法可复现性不足 | 主文或 SI 增加 KM 方程、thermal/gas model、cycles/tolerances、failure handling、proxy equations、per-target surrogate errors | `manuscript/elsarticle/labp_manuscript.tex`；`manuscript/supplementary_information_draft_v0.md`；`manuscript/supplementary_tables/single_bubble_surrogate_errors_v1.*` | 已补 KM 方程、polytropic gas/thermal assumptions、正式 solver 协议、failure handling、proxy equations 和 per-target surrogate errors |
| [x] | P0 | scalar activity baseline 可能过弱 | 增加强 scalar baseline：learned scalar + flexible observable decoders；PCA/supervised scalar reconstruction 可选 | `results/ablations/strong_scalar/`；`manuscript/supplementary_tables/major_revision_baselines_v1.*` | flexible scalar test log10 MAE 1.381；oracle PCA scalar test log10 MAE 1.244，仍弱于 LABP，支撑“非单一 activity scalar”主张 |
| [x] | P0 | no-state control 不够 capacity-matched | 增加 radius-resolved no-state population baseline，保留 radius/shielding/energy/threshold 但去掉 state `s` | `results/ablations/radius_no_state/`；`manuscript/supplementary_tables/major_revision_baselines_v1.*` | radius no-state test log10 MAE 0.614、radius MAE 0.00541；半径有用但 state-resolved LABP 仍更强且可解释 |
| [x] | P1 | reduced-chemistry 表述可能被误解为验证 | 在主文加入 residual correction 性能、适用范围和 large log-shift 限制 | `manuscript/elsarticle/labp_manuscript.tex`；`manuscript/supplementary_information_draft_v0.md` | 已报告 residual correction test ΔMAE/R²、representative-set residual、corrected phase-map large shifts；明确不作为 OH/H₂O₂ head validation |
| [x] | P1 | external checks mapping 不透明 | 明确 Kanthale power-pressure mapping、one-point calibration、global/within-frequency metrics；RSC 改称 summary-statistic correlation check 并报告所有 SCL proxy sensitivity | `manuscript/elsarticle/labp_manuscript.tex`；`results/literature/external_mapping_audit/`；`manuscript/supplementary_tables/external_check_mapping_audit_v1.*` | 已明确 Kanthale 映射公式、压力/频率匹配、one-point calibration 规则；RSC 改为 Fig.15 summary-statistic correlation check，并报告 7 个 SCL proxies |
| [x] | P0 | v1 仍是 joint amortized closure，而非训练时强制 latent integration | 补一个 integrated-head LABP prototype：模型只预测 radius-state distribution，再由 fixed observable heads 计算 `Y_hat` 并参与训练；若性能较弱也作为 mechanistic-consistency model 报告 | `configs/labp_integrated_head_v1.yaml`；`scripts/train_labp_integrated_head.py`；`results/labp/labp_integrated_head_v1/`；SI 表 | 已完成 integrated-head prototype；训练图为 `g_bs -> fixed A_bs,m -> Y_m`，test mean log10 MAE 0.017、state MAE 0.00425、radius-state MAE 0.000731、corr distance 0.000719 |
| [x] | P0 | block-split validation 虽已完成，但主文呈现不足 | 将 leave-frequency-out、leave-reactor-out、leave-nuclei-family-out 从补充诊断提升到主文/图表摘要，并明确不是 random split | `manuscript/elsarticle/labp_manuscript.tex`；`figures/draft/Fig6_internal_validation_submission.*`；`results/figures/fig6_internal_validation_submission/` | 已加入主文段落和 Fig.6 submission 版；14 个 grouped folds 以 leave-frequency/reactor/nuclei 展示，均明确为比 random split 更难的 out-of-prior 诊断 |
| [x] | P0 | Kanthale `W -> P_a` 线性映射仍有人为性 | 增加 pressure mapping sensitivity：linear vs sqrt mapping、`P_min/P_max` 扰动、nearest-frequency vs interpolation 对趋势指标的影响 | `results/literature/kanthale_mapping_sensitivity/`；`manuscript/supplementary_tables/kanthale_mapping_sensitivity_v1.*`；主文/SI 简述 | 已完成 28 个 mapping scenarios；SL global Spearman 0.788--0.963、within 0.816--0.952，H2O2 global 0.589--0.916、within 0.646--0.938；结论降级为 normalized trend compatibility，不主张 calibrated pressure mapping 或 peak-power prediction |
| [x] | P0 | `s4` over-hot consuming 统计支持偏弱 | 做 `s4` sensitivity：去掉 `s4` 并入 `s3`、改变 over-hot threshold、比较 SL/H₂O₂/KI decomposition 与核心消融结论 | `results/states/s4_merge_sensitivity/`；`figures/draft/s4_sensitivity_v1.*`；`manuscript/supplementary_tables/s4_sensitivity_v1.*` | 已完成；virtual worlds 中 s4 population fraction 0.117%、SL contribution 0.160%、OH/H₂O₂/KI direct contribution 0；formal 100k threshold variants 的 s4 dominant count 为 0--26 且无低于 5000 K；最大 decomposition L1 shift 0.150，主要来自 SL 的 s3/s4 分配 |
| [x] | P0 | 原高保真化学术语仍可能过强 | 全文将主要表述改为 `reduced-chemistry sensitivity module` 或 `reduced air-chemistry residual stress test`，只在历史文件/数据名中保留 high_fidelity | `manuscript/elsarticle/labp_manuscript.tex`；SI；`result.md`；claim audit | 已完成术语降级；不暗示完整热传导、蒸发冷凝、气液传质和 detailed chemistry calibration；OH/H₂O₂ 仍只作机制敏感性 |
| [~] | P0 | 代码/数据可用性仍不够具体 | 准备 GitHub review-ready repository：`reproduce_all.py`、配置、摘要结果、文献抽取表、生成数据、模型权重、图表数据和 README | `docs/review_artifact_manifest.md`；`docs/data_code_availability.md` | 所有代码和数据均以相对路径放在 GitHub 仓库；仍需确认 license、README 和 clean-checkout 复现 |
| [x] | P1 | scalar baseline 结果很强但摘要/结论强调不足 | 修改 Abstract/Conclusions：强调 strengthened scalar bottlenecks 仍失败，限制来自 information bottleneck 而非 decoder 过弱 | `manuscript/elsarticle/labp_manuscript.tex` | 摘要/结论已加入 nonlinear decoder 和 oracle PCA scalar 仍失败，并限定为 virtual-world generator 内部证据 |
| [x] | P1 | radius no-state baseline 需要更醒目 | 重排 Figure 6 或补充图：分成 direct predictors、population without states、state-resolved LABP 三组展示 | `figures/draft/Fig6_internal_validation_submission.*`；caption | Fig.6A 已按 Direct / Single bubble / Population no-state / State LABP 分组展示，并在 caption 中说明 radius-only no-state 与 state-resolved LABP 的对照 |
| [~] | P1 | figures 太密 | 改善 Fig.2/Fig.3/Fig.6/Fig.7 字体、轴标签、colorbar 和 caption；优先把 Fig.6 拆成 prediction/baseline 与 mechanism ablation，把 Fig.7 拆成 external checks 与 RSC proxy sensitivity | `figures/draft/*_submission.*` | Fig.6 已完成 submission 版重排；Fig.2/Fig.3/Fig.7 仍需后续逐图优化 |
| [x] | P1 | cycle 数可能影响单泡 regime classification | 做 4 vs 8 vs 12 acoustic cycles 小规模 convergence check，比较 `Tmax/Rmax/proxy/state` 分类稳定性 | `results/single_bubble/cycle_convergence_v1/`；`figures/draft/cycle_convergence_v1.png`；`manuscript/supplementary_tables/cycle_convergence_v1.md` | 34 个代表点无 solver failure；s0/s1/s3/s4 dominant label 稳定，s2 radical-producing 边界敏感，主文/SI 已限定四周期协议只支撑 broad phase-map construction |
| [x] | P1 | polytropic low-fidelity 限制需要前置 | 在 Methods 中提前说明 polytropic air/vapor model 服务于 low-fidelity state prior，不是定量产率模型 | `manuscript/elsarticle/labp_manuscript.tex`；SI | 已在气体模型公式后前置限制：不含热传导、蒸发冷凝、蒸汽输运、气体扩散和非平衡热松弛，不作定量气温/产率模型 |
| [x] | P1 | terminology dense | 增加 nomenclature / symbol table | `manuscript/supplementary_information_draft_v0.md`；`manuscript/elsarticle/labp_manuscript.tex` | SI S1A 已加入符号表，覆盖 `xi,u,q_phi,S_phi,n_u,n_theta,pi,Q,C`、shielding、integrated-head、energy/threshold 等符号；主文 Study design 已指向 SI |
| [x] | P1 | 术语和命名可能混淆 | 全文术语 pass：外部文献部分统一用 `model checking`，避免 `validation`；`Pi-like/tree` 改为 `dimensionless-group tree baseline` | `manuscript/elsarticle/labp_manuscript.tex`；SI；captions；README | 主文/SI/captions/README 已完成扫描：外部部分保持 qualitative consistency/model checking，内部部分改为 simulated-prior checks；历史路径名中的 validation 保留 |
| [x] | P1 | references 偏少 | 补充 Keller-Miksis、active bubble population、SL/SCL、KI、OH/TA、shielding、dosimetry 基础文献 | `docs/references/references.bib`；LaTeX citations | BibTeX 已从 12 条扩展到 37 条且全部被主文引用；覆盖 KM/可压缩气泡、bubbly attenuation、SL/热热点、TA/KI/H₂O₂ dosimetry、频率/声场趋势和多泡/cluster 文献 |
| [x] | P0 | 最新审稿意见指出真实实验验证层级不足 | 全文重做 claim-scope pass：把随机 split、integrated-head、radius-state MAE 明确限定为 `simulated prior-world` 或 `synthetic/internal` 结果；外部文献全部改为 `qualitative consistency/model checking` | `manuscript/elsarticle/labp_manuscript.tex`；`manuscript/figure_captions_v0.md`；`docs/claim_checklist.md` | 摘要、结果、结论和图注已区分 simulated prior-world performance 与 qualitative external consistency checks |
| [x] | P0 | OH/H₂O₂/KI 化学层低保真，不足以支撑真实产率结论 | 将 OH、H₂O₂、KI/I₃⁻ heads 在摘要、结果、图注和结论中统一写成 `proxy observable` / `virtual observable` / `net-oxidation proxy`，避免 quantitative yield wording | `manuscript/elsarticle/labp_manuscript.tex`；SI；Fig.5/Fig.7 captions | 主文和 captions 已统一为 proxy/virtual observable；reduced-chemistry 继续只作为 sensitivity stress test |
| [x] | P0 | integrated-head 0.017 logMAE 容易被误读为强预测性能 | 将 integrated-head prototype 从摘要主性能表述中降级为 internal consistency / oracle-head test；补充 generator/head leakage 边界说明 | `manuscript/elsarticle/labp_manuscript.tex`；`manuscript/supplementary_tables/labp_integrated_head_v1.*` | 摘要不再报告 0.017 作为性能；正文说明 fixed heads 与 labels 同源，只证明 simulated prior-world 内部机制一致性 |
| [x] | P0 | grouped holdout 显示 reactor extrapolation 脆弱 | 在摘要和结论中同时报告 random split 与 block-split 结果，尤其是 leave-reactor mean logMAE=2.019 | `manuscript/elsarticle/labp_manuscript.tex` | 摘要已报告 leave-frequency/reactor/nuclei 结果；结论明确 reactor extrapolation 是当前限制 |
| [x] | P0 | 外部文献检查仍可能被误称 validation | 将 Kanthale/RSC/Juretic 统一命名为 `qualitative consistency checks`；one-point calibration 明确是 calibration diagnostic；补全 digitization/mapping uncertainty 表引用 | `manuscript/elsarticle/labp_manuscript.tex`；`manuscript/supplementary_information_draft_v0.md`；`manuscript/supplementary_tables/external_check_mapping_audit_v1.*` | 主文/图注已统一为 qualitative consistency checks；Kanthale mapping sensitivity、Zhu summary-statistic status、Juretic ordering boundary 均在主文可见 |
| [x] | P0 | 是否能补 setting-level 外部测试需要先审计 | 搜索/审计是否存在可用的独立 setting-level SL/OH/H₂O₂/KI 数据；若可用，做逐点 normalized/one-point check；若不可用，在主文明确“没有完整 setting-level external validation” | `docs/external_setting_level_data_audit.md`；`manuscript/supplementary_tables/setting_level_external_audit_v1.csv` | 当前核心文献包无完整 setting-level multi-dosimetry 数据；Kanthale/Juretic 为 partial point-level，Zhu 2025 为 SL/SCL setting-level + KI/ROS/H₂O₂ reported correlations；主文已明确不声称 complete setting-level external validation |
| [~] | P0 | GitHub 可复现材料需在审稿阶段可访问 | 准备 GitHub review-ready release：README、environment、random seeds、configs、100k dataset、virtual worlds、checkpoints、digitized tables、figure scripts、clean-clone reproduce instructions | GitHub repo；`docs/review_artifact_manifest.md`；`README.md`；`docs/release_artifacts/upload_strategy.md` | 已配置 `origin=https://github.com/ElaineLiuyr/USS.git`，补 root README、review artifact manifest、大文件清单和打包脚本；本地 release archive 与 SHA256 已生成；本地 clean-clone + artifact 解压 + `reproduce_all --check-only` 通过；push 因当前 shell 无 GitHub HTTPS 凭据未完成，仍需选择 license、认证后 push、上传 release asset 并重复 downloaded-asset clean-clone |
| [ ] | P1 | latent population 可识别性仍不足 | 加入 identifiability/non-uniqueness analysis：不同 latent population 是否能产生相似 observables；state-score perturbation 与 ensemble uncertainty 对 decomposition 的影响 | `results/labp/identifiability_sensitivity/`；SI 表/图；Discussion | 明确 radius-state MAE 是对虚拟标签的拟合，不是真实气泡群重建；给出非唯一性/不确定性证据 |
| [ ] | P1 | single scalar ablation 只能说明 1D bottleneck，不足以排除多指标 activity model | 增加 2D/3D latent bottleneck、multi-index activity、mixture scalar baseline，并做参数量/seed/split 匹配 | `results/ablations/multidim_activity_bottleneck/`；Fig.6/SI | 中心结论降级为“single scalar insufficient within proposed virtual-world generator”；多维 bottleneck 作为更强对照 |
| [x] | P1 | acoustic field 和 shielding 细节仍不够 | 补充 uniform/standing/horn 的 `h_r(x)` 形式、spatial grid、pressure units、attenuation/shielding 参数范围、`C_u`/energy proxy 定义；可选加入 hydrophone/calorimetry 或声场仿真 benchmark 计划 | `docs/acoustic_field_spec.md`；Methods/SI | 已补 exact field formulas、quadrature weights、pressure/coupling units、`lambda_u`/`C_u`、spatial preference 和 energy proxy；明确为 sensitivity/nuisance，不是 calibrated reactor law |
| [ ] | P1 | 图件和排版问题会影响审稿体验 | 重排 Fig.2/Fig.4/Fig.6/Fig.7；把 Fig.2 矩阵拆分，Fig.7 correlation/proxy sensitivity 放 SI；强制 state table 靠近 Methods state prior 定义 | `figures/draft/*_submission.*`；`labp_manuscript.tex` | 印刷尺寸下字体、色条、轴标签可读；Table 1 不漂到 references 后；SCL 不与核心定量 heads 并列 |
| [~] | P1 | 术语与命名需要更稳 | 题目备选改为 `simulation-trained latent active bubble population closure for interpreting non-equivalent sonochemical observables`；`RSC 2025` 改为 `Zhu et al. 2025`；`over-hot consuming` 改为 `overheated/oxidant-consuming collapse state` | `manuscript/elsarticle/labp_manuscript.tex`；captions；SI | 主文标题、Zhu 命名和 s4 术语已降级；SI/旧文档仍需最后统一扫描 |
| [ ] | P1 | surrogate/failure 传播仍需补充 | 在 SI 中补 solver failure 的 R0-Pa-f 分布、是否偏向高压/大半径，以及逐目标 surrogate error 如何影响 observable heads | `results/single_bubble/failure_distribution/`；SI 表/图 | 说明排除 170 个 failures 是否造成相图偏置；逐目标误差与 LABP head 风险可追踪 |

⸻

## 17. 当前最优执行顺序

1. `[x]` 锁定文献验证协议和三个数据表。
2. `[x]` 实现 Keller-Miksis 单泡 solver。
3. `[x]` 实现 low-fidelity OH/H₂O₂/SL/interface/reducing proxies。
4. `[x]` 生成 10^5 级 low-fidelity 单泡数据。
5. `[x]` 用相图定义 s0-s4 和 `pi_phys`。
6. `[x]` 训练 single-bubble surrogate。
7. `[x]` 构造 population-prior worlds smoke test。
8. `[x]` 实现 LABP closure smoke test。
9. `[x]` 扩展 virtual worlds 后训练 LABP reduced-order closure v1。
10. `[x]` 先做 no-states 和 single scalar activity 两个关键消融。
11. `[x]` 加入 radius-binned `n(R0,s)` closure 并生成 Fig4 草图。
12. `[x]` 做 no-shielding / fixed-distribution 消融。
13. `[x]` 整理 Figure 6 内部验证与消融总图。
14. `[x]` 做 Kanthale、RSC 2025、Juretic 外部 model checking；三者已有 v1，Juretic Fig. 6 flow-rate/residence proxy 已补。
15. `[x]` 生成 Figure 5 observable decomposition。
16. `[x]` 补齐 Juretic batch/flow OH 数据并更新 Figure 7；Fig. 9 与 Fig. 6 flow-rate proxy 已完成；OH/TA flow RTD head 已作为 mean-residence proxy 实现，exact calibrated RTD 仍需新实验或原始 RTD 数据。
17. `[x]` 补齐 direct MLP baseline packaging 和 single-bubble representative baseline。
18. `[x]` 完成 CatBoost/tree baseline 和 head weight sensitivity。
19. `[x]` 完成 energy budget diagnostic / no-energy ablation。
20. `[x]` 完成 formal threshold constraint 与 paired diagnostic。
21. `[x]` 把 threshold diagnostic 汇入内部验证总表和 Figure 6 v3。
22. `[x]` 整理 internal validation / ablation / sensitivity 总证据表。
23. `[x]` 完成投稿前 claim audit。
24. `[x]` 完成 SI + figure captions + uncertainty coverage。
25. `[x]` 完成作者信息/声明/Fig.1/代码数据开放说明初版。
26. `[x]` 按 Major Revision 路线完成 grouped / out-of-prior validation。
27. `[x]` 完成 latent-to-observable consistency diagnostic，明确 v1 computational graph 与 formal integral model 的差距。
28. `[x]` 主文增加 compact state-definition table，并说明 `s4` rare stress-state。
29. `[x]` 补充 single-bubble/proxy 方法可复现性，包括 KM 方程、solver 协议、failure handling 和 proxy equations。
30. `[x]` 增强 scalar activity baseline 和 capacity-matched radius-resolved no-state population baseline。
31. `[x]` 修正 reduced-chemistry 表述，加入 residual correction 性能、适用范围和 large log-shift 限制。
32. `[x]` 修正 external checks mapping，明确 Kanthale pressure-power mapping、one-point calibration、RSC summary-statistic correlation check 和 SCL proxy sensitivity。
33. `[x]` 实现 integrated-head LABP prototype，使训练图中 `Y_hat` 由预测 radius-state distribution 经 fixed heads 积分得到。
34. `[x]` 把 grouped / out-of-prior validation 提升到主文和 Figure 6 submission 版，而不是只作为补充诊断。
35. `[x]` 完成 Kanthale pressure mapping sensitivity：linear/sqrt、`P_min/P_max` 扰动、nearest/interpolated frequency mapping；SL 趋势较稳，H2O2 对 sqrt/high-pressure 映射更敏感，结论已降级为 normalized trend model checking。
36. `[x]` 完成 `s4` merge/threshold sensitivity，证明 over-hot rare stress-state 不支配主结论；结果已写入主文/SI。
37. `[x]` 全文术语降级：原高保真化学表述改为 reduced-chemistry sensitivity/stress test；外部文献统一写 model checking。
38. `[x]` 全文 claim-scope pass：摘要、结果、结论、图注明确区分 simulated prior-world performance 与 qualitative external consistency checks。
39. `[x]` 将 OH/H₂O₂/KI 改为 proxy/virtual observables，并把 integrated-head 0.017 降级为 internal consistency / oracle-head test。
40. `[x]` 在摘要/结论上移 grouped holdout 尤其 leave-reactor 结果，避免只呈现 random split 乐观性能。
41. `[x]` 审计是否存在可用 setting-level 外部数据；当前核心文献包没有完整 setting-level multi-dosimetry 数据，主文/SI 已明确 mechanistic closure framework 定位。
42. `[~]` 准备 GitHub review-ready release：README、artifact manifest、GitHub remote、大文件清单、打包脚本、本地 release archive 和本地 clean-clone artifact check 已完成；push 因无 GitHub HTTPS 凭据未完成，剩余 license、认证后 push、release asset 上传和 downloaded-asset clean-clone run。
43. `[x]` 改善 Fig.2/Fig.3/Fig.4/Fig.6/Fig.7 字体、轴标签、colorbar 和 caption；已生成 submission-readable Fig.2/Fig.3/Fig.6/Fig.7，机制消融和 SCL proxy sensitivity 已拆成补充图，主文 LaTeX 已切换到 v2 图。
44. `[x]` 做 4 vs 8 vs 12 cycles 的单泡 cycle-convergence check。
45. `[ ]` 增加 identifiability analysis、多维 latent bottleneck baseline、acoustic field spec、nomenclature 和基础参考文献。

⸻

## 18. 每周进度记录模板

### Week 1

本周目标：

* [ ] 

已完成：

* [ ] 

阻塞问题：

* 

下周计划：

* [ ] 

### Week 2

本周目标：

* [ ] 

已完成：

* [ ] 

阻塞问题：

* 

下周计划：

* [ ] 

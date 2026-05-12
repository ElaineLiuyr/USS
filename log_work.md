# 工作记录

记录原则：这里只记录“做了什么”和“结果”。具体细节放在 `docs/work/` 或相关二级文档中。

| 时间 | 做了什么 | 结果 | 细节 |
|---|---|---|---|
| 2026-05-11 | 初始化项目结构、基础环境、配置系统、运行日志规范和文献验证协议 | 已完成第一批 P0 基础任务；尚未提取文献数据、尚未实现仿真代码 | [initial_execution](docs/work/2026-05-11_initial_execution.md) |
| 2026-05-11 | 使用 `SNN` 环境实现并运行 Keller-Miksis 单泡 sanity check | 三组样本均无失败标记；生成结果 CSV、报告和半径轨迹图 | [km_solver_sanity](docs/work/2026-05-11_km_solver_sanity.md) |
| 2026-05-11 | 实现单泡参数采样器并生成 preview grid | 已生成 256 条 Latin-hypercube 样本，覆盖计划的频率、声压和半径范围 | [single_bubble_sampler](docs/work/2026-05-11_single_bubble_sampler.md) |
| 2026-05-11 | 搜集 LABP v2.0 相关文献并下载开放 PDF | 已下载 5 篇开放 PDF；另定位 7 篇核心文献的 DOI 和官方链接 | [literature_collection](docs/work/2026-05-11_literature_collection.md) |
| 2026-05-11 | 纳入用户补充的 7 篇核心 PDF 并启动文献数据提取 | 12 篇文献均已本地记录；已导出文本/页面图像，提取 RSC 相关系数和 Juretic Table 1，三组主验证曲线待数字化 | [literature_ingestion_and_extraction](docs/work/2026-05-11_literature_ingestion_and_extraction.md) |
| 2026-05-11 | 校正文献数字化目标并完成 Kanthale 初版数据提取 | 已生成 contact sheets 和裁剪图；修正 RSC/Juretic 图页；Kanthale SL/H₂O₂ 已近似数字化；RSC Fig.15 相关矩阵已完整转录 | [digitization_prep_and_kanthale](docs/work/2026-05-11_digitization_prep_and_kanthale.md) |
| 2026-05-11 | 实现 low-fidelity 声化学代理并运行单泡批处理 preview | KM 输出已包含 OH、H₂O₂、SL、界面 ROS、reducing/consume 代理量；64 条 preview 样本无 solver failure | [low_fidelity_proxies](docs/work/2026-05-11_low_fidelity_proxies.md) |
| 2026-05-11 | 定义并实现 physics-defined bubble activity state prior | 已完成 s0-s4 文档与 `pi_phys(s|q_phi)` 代码；preview 状态分配和 synthetic cases 检查通过 | [state_prior](docs/work/2026-05-11_state_prior.md) |
| 2026-05-11 | 生成 500 kHz 单泡 low-fidelity phase-map pilot | 12×12 `R0-Pa` 网格共 144 点，0 个 failure；生成 `Tmax/OH/H₂O₂/SL` 与 dominant state 组合图 | [phase_map_pilot](docs/work/2026-05-11_phase_map_pilot.md) |
| 2026-05-11 | 扩展生成多频单泡 low-fidelity phase maps | 覆盖 20、100、500、1000、2000 kHz；共 500 点，0 个 failure；生成多频特征相图和状态分区图 | [multifrequency_phase_maps](docs/work/2026-05-11_multifrequency_phase_maps.md) |
| 2026-05-11 | 探查 GPU 数据集生成路径 | 已确认 CUDA/PyTorch 可用；新增 PyTorch batched KM solver 和 GPU batch 脚本；宽参数 preview 中 GPU 固定步长对剧烈塌陷不稳，已加入 CPU fallback | [gpu_dataset_generation_probe](docs/work/2026-05-11_gpu_dataset_generation_probe.md) |
| 2026-05-11 | 比较 CPU 并发与 GPU 数据生成速度 | 当前宽参数集上 12 worker CPU 并发约 6.26 rows/s；纯 GPU 约 43.78 rows/s 但多数样本 termination；GPU-safe 子集上 GPU 约为 12 worker CPU 的 1.7–2.0 倍 | [backend_speed_benchmark](docs/work/2026-05-11_backend_speed_benchmark.md) |
| 2026-05-11 | 创建 dataset_v1 配置、分层采样和 CPU 并发生成脚本，并运行 5k preview | 5k preview 已完成；5000 行、11 个 solver exception failure、耗时 93.4 s；已生成采样表、low-fidelity 表和汇总表 | [dataset_v1_preview](docs/work/2026-05-11_dataset_v1_preview.md) |
| 2026-05-11 | 检查 dataset_v1 5k preview 的状态覆盖质量 | `s2` 软覆盖存在但 dominant 偏少；`s4` 未出现主要因没有样本达到 5500 K over-hot 区；建议增加 targeted sampling 后再跑正式数据 | [dataset_v1_preview_coverage](docs/work/2026-05-11_dataset_v1_preview_coverage.md) |
| 2026-05-11 | 运行 dataset_v1 10k targeted preview | `s2` 覆盖改善，dominant 数从 54 增至 284；`s4` 仍未出现，但最高 `Tmax` 从 5114 K 提高到 5368 K | [dataset_v1_targeted_preview](docs/work/2026-05-11_dataset_v1_targeted_preview.md) |
| 2026-05-11 | 运行 over-hot focused 5k preview 并做 `s4` gate 敏感性检查 | 找到 1 个 `Tmax >= 5500 K` 样本，但 `s4` 仍未 dominant；只调温度 gate 不能解决，问题转为 `s4` score 权重和 red/consume proxy 设计 | [overhot_focused_and_state_sensitivity](docs/work/2026-05-11_overhot_focused_and_state_sensitivity.md) |
| 2026-05-11 | 参数化并校准 `state_prior_v2` | 选定 `T_mid=5000 K`, `T_width=500 K`, `s4_boost=2.0`；三个 preview 重打分均无低温 `s4` 误判 | [state_prior_v2](docs/work/2026-05-11_state_prior_v2.md) |
| 2026-05-11 | 设计正式 `dataset_v1_100k` 配置并生成采样表 | 100000 条采样已生成；包含主空间、机制加密区和 OOD holdout；尚未运行 100k ODE | [dataset_v1_100k_config](docs/work/2026-05-11_dataset_v1_100k_config.md) |
| 2026-05-12 | 归档 `dataset_v1_100k` low-fidelity 正式生成结果并检查覆盖质量 | 100000 行已生成；170 个 solver failure；`s4` 只出现在高温极端样本，无低温误判；可进入 surrogate 数据准备 | [dataset_v1_100k_generation](docs/work/2026-05-12_dataset_v1_100k_generation.md) |
| 2026-05-12 | 建立 `S_phi` surrogate v1 数据集并训练 MLP/Fourier-feature MLP baseline | 已生成 train/val/test/OOD `.npz`；MLP 在 test split 上 mean `R2_log10=0.916`，优于 Fourier-feature MLP | [surrogate_v1_baselines](docs/work/2026-05-12_surrogate_v1_baselines.md) |
| 2026-05-12 | 测试 `S_phi` weighted-loss 改进 | target-only weighted MLP 改善 SL/collapse-work 和 test/frequency-OOD 指标；target+sample weighting 退化，不建议使用 | [surrogate_v1_weighted_loss](docs/work/2026-05-12_surrogate_v1_weighted_loss.md) |
| 2026-05-12 | 实现并训练 `S_phi` MoE surrogate | MoE MLP 成为当前 balanced candidate，test mean `R2_log10=0.919`；target-weighted MoE 对 SL/collapse-work MAE 最低 | [surrogate_v1_moe](docs/work/2026-05-12_surrogate_v1_moe.md) |
| 2026-05-12 | 训练 `S_phi` failure-risk classifier | 已生成 all-row failure split；HGB risk model 可作软风险排序，不适合硬 gate；下一步可进入 population-prior worlds | [surrogate_v1_failure_classifier](docs/work/2026-05-12_surrogate_v1_failure_classifier.md) |
| 2026-05-12 | 实现并运行 population-prior worlds smoke test | 生成 108 个 virtual worlds；三类理想声场、nuisance priors、`S_phi`、状态分解和四个 observable heads 已端到端跑通 | [population_prior_smoke](docs/work/2026-05-12_population_prior_smoke.md) |
| 2026-05-12 | 训练 LABP closure smoke model | 已生成 108-world closure 数据集并训练双头 MLP；test state-fraction MAE mean 0.046，observable log10 MAE mean 2.277 | [labp_closure_smoke](docs/work/2026-05-12_labp_closure_smoke.md) |
| 2026-05-12 | 扩展 virtual worlds 并训练 LABP closure v1 与两个消融 | 生成 2160 个 virtual worlds；LABP v1 test observable log10 MAE mean 0.634、state-fraction MAE mean 0.0107；single-scalar 消融明显变差 | [labp_closure_v1_and_ablations](docs/work/2026-05-12_labp_closure_v1_and_ablations.md) |
| 2026-05-12 | 增加 radius-binned latent decomposition 并训练 LABP closure | 生成 12-bin × 5-state 的 `n(R0,s)` 离散目标；radius closure test observable log10 MAE mean 0.533、radius-state MAE mean 0.00149 | [radius_binned_labp_closure](docs/work/2026-05-12_radius_binned_labp_closure.md) |
| 2026-05-12 | 完成 no-shielding 和 fixed-distribution 机制消融 | no-shielding 在高 attenuation/high pressure 子集系统性提高 observables；fixed-distribution 使半径-频率响应斜率从 -0.519 变为 0.010 | [mechanism_ablations](docs/work/2026-05-12_mechanism_ablations.md) |
| 2026-05-12 | 生成 Figure 6 内部验证与消融总图草稿 | 已合并 LABP/no-states/single-scalar、no-shielding、fixed-distribution 和 radius-state 指标，导出 PNG/PDF 与 panel 数据 | [fig6_internal_validation](docs/work/2026-05-12_fig6_internal_validation.md) |
| 2026-05-12 | 运行外部文献 model-checking v1 | Kanthale SL/H₂O₂ 趋势检查完成；RSC 2025 相关矩阵检查暴露当前 SCL proxy 相关性偏强；Juretic 待 digitization | [external_literature_checks](docs/work/2026-05-12_external_literature_checks.md) |
| 2026-05-12 | 细化 SCL correlation-only proxy 并重跑 RSC 检查 | 已增加多种 SCL proxy sensitivity；后续在 Fig5 修正 state decomposition 后默认展示项改为 `population_fraction_v2` | [external_literature_checks](docs/work/2026-05-12_external_literature_checks.md) |
| 2026-05-12 | 修正 observable state decomposition 并生成 Figure 5 | SL/OH/H₂O₂/KI 的状态贡献改为按 head 组件记录；Fig5 草图和 panel 数据已导出；RSC SCL 默认改为 `population_fraction_v2` | [fig5_observable_decomposition](docs/work/2026-05-12_fig5_observable_decomposition.md) |
| 2026-05-12 | 数字化 Juretic Fig. 9 并更新 Figure 7 | 已加入 batch/flow OH 数据；batch 在 4/4 个同能量区间高于 flow；Fig7 现在包含 Kanthale、Juretic、RSC 三部分 | [juretic_digitization_and_fig7](docs/work/2026-05-12_juretic_digitization_and_fig7.md) |
| 2026-05-12 | 补充 Juretic Fig. 6 flow-rate/residence proxy 检查 | 已加入 16 个 flow-rate 点；residence proxy vs OH Spearman = 0.916；低流量高 OH 的同振幅配对为 24/24 | [juretic_fig6_rtd_proxy](docs/work/2026-05-12_juretic_fig6_rtd_proxy.md) |
| 2026-05-12 | 生成 Figure 1 framework 草图 | 已导出 PNG/PDF 和 panel metadata；图中明确 simulation-only training 与 literature model checking 分离 | [fig1_framework](docs/work/2026-05-12_fig1_framework.md) |
| 2026-05-12 | 建立论文初稿骨架和投稿主张检查表 | 已生成 `manuscript/labp_manuscript_draft_v0.md` 与 `docs/claim_checklist.md`；high-fidelity chemistry 明确标为 pending | [manuscript_draft_v0](docs/work/2026-05-12_manuscript_draft_v0.md) |
| 2026-05-12 | 补充论文方法公式 v0 | 已写入 acoustic field、population prior、state prior、LABP closure、observable heads、loss 和 validation metrics 公式 | [methods_equations_v0](docs/work/2026-05-12_methods_equations_v0.md) |
| 2026-05-12 | 压缩主文 Methods 并建立 Supplementary Information 草稿 | 主文 Methods 已重写为投稿式结构；state-score、head 权重和实现细节已移入补充材料草稿 | [methods_maintext_and_si](docs/work/2026-05-12_methods_maintext_and_si.md) |
| 2026-05-12 | 编写主图和补充图 captions v0 | 已为 Figure 1-7 和 Juretic Fig. 6 补图写入投稿式 caption；SI 增加 S8 补图 caption | [figure_captions_v0](docs/work/2026-05-12_figure_captions_v0.md) |
| 2026-05-12 | 梳理内部验证与消融状态并初始化 git 管理 | 已明确当前结果符合 v1 预期但 baseline/energy/head sensitivity 仍未完成；项目已初始化 git，生成忽略规则避免追踪大数据、模型权重和 PDF | [internal_validation_status](docs/work/2026-05-12_internal_validation_status.md) |
| 2026-05-12 | 补齐 direct MLP 和 representative single-bubble baseline | direct MLP 已整理为正式 baseline；single-bubble representative test log10 MAE mean 3.660，明显弱于 LABP | [direct_mlp_and_single_bubble_baselines](docs/work/2026-05-12_direct_mlp_and_single_bubble_baselines.md) |
| 2026-05-12 | 完成 CatBoost/tree baseline 和 head weight sensitivity | 最佳 direct tree baseline 为 `hgb_pi_like`，test log10 MAE mean 0.707；512 组 head 权重扰动下 SL/OH 主导状态完全稳定，median corr distance 0.018 | [catboost_tree_and_head_sensitivity](docs/work/2026-05-12_catboost_tree_and_head_sensitivity.md) |
| 2026-05-12 | 完成 energy budget diagnostic 和 no-energy ablation | 2160 个 paired worlds 中 19.17% 触发 energy cap；去掉 cap 会系统性抬高 budget-active worlds 的 SL/OH/H₂O₂，state fractions 基本不变 | [energy_budget_no_energy_ablation](docs/work/2026-05-12_energy_budget_no_energy_ablation.md) |
| 2026-05-12 | 更新 Figure 6 内部验证总图和总表 | 已将 no-energy ablation、tree baseline 和 single-bubble baseline 汇入 Fig6；导出 8-panel 总图和 internal validation summary table | [fig6_internal_validation](docs/work/2026-05-12_fig6_internal_validation.md) |
| 2026-05-12 | 扩写 manuscript 内部验证与消融结果段 | Section 3.4 已写成完整结果段，明确 direct ML 可预测但无 latent explanation，single-scalar/single-bubble 失败，以及 shielding/radius/energy 的不同机制作用 | [section7_internal_validation_writeup](docs/work/2026-05-12_section7_internal_validation_writeup.md) |
| 2026-05-12 | 完成 formal cavitation threshold constraint | 已接入 Minnaert-aware soft gate；paired diagnostic 显示 threshold 会选择性压制 s2/s3/s4 并改变 state/radius-state composition | [formal_threshold_constraint](docs/work/2026-05-12_formal_threshold_constraint.md) |
| 2026-05-12 | 生成 Figure 6 v3 并闭合内部验证总表 | threshold gate 已加入 Figure 6 的机制影响、constraint-active shift、latent composition impact 和 internal validation summary table | [fig6_internal_validation](docs/work/2026-05-12_fig6_internal_validation.md) |
| 2026-05-12 | 整理内部验证消融总证据表和 SI 敏感性表 | 已生成 `results/ablations/summary.md` 和 `manuscript/supplementary_tables/internal_validation_sensitivity_v1.md` | [ablation_summary_si_tables](docs/work/2026-05-12_ablation_summary_si_tables.md) |
| 2026-05-12 | 完成投稿前 claim audit | 已确认文献不进入训练、SCL 只作为 correlation-only、uncertainty 不做 coverage 过度表述，并软化潜在过强措辞 | [submission_claim_audit](docs/work/2026-05-12_submission_claim_audit.md) |
| 2026-05-12 | 补齐内部验证与消融剩余 P1 项 | 已完成 freely learned states 诊断、no-RTD flow OH 消融和 no-HF correction 适用性审计，并纳入总证据表 | [internal_validation_p1_completion](docs/work/2026-05-12_internal_validation_p1_completion.md) |
| 2026-05-12 | 启动 high-fidelity chemistry v0 | 已建立 reduced air chemistry 网络、1084 个代表点、高保真运行脚本、failure 记录和 high-vs-low 机制敏感性分析 | [high_fidelity_chemistry_v0](docs/work/2026-05-12_high_fidelity_chemistry_v0.md) |

# Internal Validation Status and Next Step

## 当前判断

当前结果符合实验方案的 v1 预期，但还没有达到投稿前最终版的内部验证要求。

更具体地说：目前已经证明 LABP closure 可以在 simulated prior worlds 上给出合理的 observable prediction 和 latent decomposition；也已经有 no-states、single-scalar、no-shielding、fixed-distribution 四类关键对照支撑主线。但是 `list.md` 中仍有 baseline 和约束类任务未完成，所以不能把内部验证章节标成全部完成。

## 已经达标的核心证据

1. State-resolved LABP v1 已可用。
   - test observable log10 MAE mean: 0.634
   - state-fraction MAE mean: 0.0107
   - correlation Frobenius distance: 0.0938

2. Radius-binned LABP closure 已可用。
   - test observable log10 MAE mean: 0.533
   - radius-state fraction MAE mean: 0.00149
   - 说明当前模型已经不只是预测 `Y_m`，也能预测离散化的 `n(R0,s)` latent decomposition。

3. Single-scalar activity ablation 明显失败。
   - mean observable log10 MAE: 1.381
   - correlation distance: 0.938
   - 这支持“多个 observable 不能压缩成一个 universal activity scalar”的主张。

4. No-states direct MLP 的结果需要谨慎解释。
   - mean observable log10 MAE: 0.648，和 LABP v1 接近。
   - 这说明只看直接预测误差不能证明 latent states 的必要性。
   - 它的主要缺陷是没有 latent decomposition，不能解释不同 observable 来自哪些状态。

5. Mechanism ablations 已有有用结果。
   - no-shielding 在高 attenuation / high pressure 子集下系统改变 SL/OH/H2O2/KI。
   - fixed-distribution 把 radius-frequency response slope 从 full model 的 -0.519 压到 0.010。
   - 这支持 shielding 和动态半径分布不是装饰模块。

## 还未达标的内部验证缺口

1. Direct MLP baseline 需要单独整理。
   - 已有 no-states direct MLP ablation，但还没有按 baseline 目录和论文表格形式整理成 `results/baselines/direct_mlp/`。
   - 需要明确它和 LABP 的区别：direct MLP 可以预测 `Y_m`，但不能输出物理状态分解。

2. CatBoost / Pi-groups baseline 未完成。
   - 这是对 Zhu 2025 路线的关键对照。
   - 若时间紧，可以先做 CatBoost-like tree baseline with raw operating descriptors；Pi-groups 可作为后续增强。

3. Single-bubble representative baseline 未完成。
   - 这是对“只用一个代表气泡半径解释宏观响应”的必要对照。
   - 它通常会弱，有助于证明 population integral 必要。

4. Energy budget constraint 和 no-energy ablation 未完成。
   - 当前 model 有 shielding/attenuation 机制结果，但正式 energy constraint 还没有接入。
   - 所以 no-energy ablation 目前不能直接做，应该先实现 energy budget diagnostic 或 penalty。

5. Head weight sensitivity 未完成。
   - H2O2 和 KI head 有固定权重，需要敏感性分析证明结论不依赖单一权重选择。

6. Freely learned states / no RTD / no high-fidelity correction 仍是 P1 或受阻任务。
   - high-fidelity correction 未实现，所以 `no_hf_correction` 当前只能作为未来工作或设计项。
   - RTD head 未正式实现，所以 `no_rtd` 还不能作为严格消融。

## 是否符合原实验方案预期

结论：部分符合，而且方向正确。

符合的部分：
- 不是 direct ML 主线，而是 state-resolved LABP closure。
- 单泡相图、物理状态先验、virtual prior worlds、LABP v1、radius-state decomposition、核心消融和外部 model checking 都已经形成闭环。
- 当前结果足以支撑 manuscript v0 和 Figure 6 v1。

还不符合的部分：
- 还不能宣称完成“强消融体系”。
- 还不能宣称所有 physics constraints 都已进入训练损失。
- 还不能宣称优于 CatBoost / Pi-groups baseline。
- 还不能宣称能量预算约束已经被 ablation 证明必要。

## 下一步最应该做什么

下一步优先级应是：补齐内部验证中最容易影响审稿判断的 baseline，而不是继续扩写正文。

推荐顺序：

1. 建立 `results/baselines/direct_mlp/`，把 no-states direct MLP 结果整理成正式 direct baseline，必要时用相同 split 重训一个 clean direct MLP。
2. 实现 single-bubble representative baseline，生成 `results/baselines/single_bubble/`。
3. 实现 CatBoost / tree baseline；如果 CatBoost 安装麻烦，先用 scikit-learn HistGradientBoosting 或 RandomForest 作为 tree baseline，再在文稿中说明 CatBoost/Pi-groups 是 planned stronger baseline。
4. 做 head weight sensitivity，因为它计算量小、对审稿质疑很有用。
5. 再进入 energy budget diagnostic / no-energy ablation。

最建议立即执行的任务：

**direct MLP baseline packaging + single-bubble representative baseline。**

原因：
- 这两项都直接对应 `list.md` 中 P0 未完成项。
- 不依赖 high-fidelity chemistry。
- 计算量小。
- 能让内部验证章节从“已有核心消融”推进到“baseline 体系基本完整”。

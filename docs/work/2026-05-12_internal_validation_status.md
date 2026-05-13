# Internal Validation Status and Next Step

## 当前判断

当前结果符合实验方案的 v1 预期，并且 P0 内部验证主链条已经基本闭合。

更具体地说：目前已经证明 LABP closure 可以在 simulated prior worlds 上给出合理的 observable prediction 和 latent decomposition；也已经有 no-states、single-scalar、direct/tree/single-bubble baselines、no-shielding、fixed-distribution 和 no-energy ablation 支撑主线。剩余工作主要是 P1 消融和 formal threshold constraint，而不是 Figure 6 主链条。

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

1. Direct MLP baseline 已完成。
   - 已按 baseline 目录和论文表格形式整理成 `results/baselines/direct_mlp/`。
   - 结论是 direct MLP 可以预测 `Y_m`，但不能输出物理状态分解。

2. CatBoost / tree baseline 已完成。
   - 已输出 `results/baselines/catboost_pi/`。
   - 当前 `pi_like` descriptors 是 dimensionless-inspired internal descriptors，不是完整复现 Zhu 2025 Pi-groups。

3. Single-bubble representative baseline 已完成。
   - 这是对“只用一个代表气泡半径解释宏观响应”的必要对照。
   - 它明显弱，有助于证明 population integral 必要。

4. Energy budget constraint 和 no-energy ablation 已完成。
   - energy cap 在 19.17% paired worlds 中触发。
   - no-energy 在 budget-active worlds 中使 SL/OH/H2O2 median log10 shift 分别为 0.623/0.623/0.549。
   - state fractions 基本不变，说明 v1 energy budget 是 magnitude constraint。

5. Head weight sensitivity 已完成。
   - H2O2 和 KI head 的 dominant state 在部分扰动场景中会在 `s1` 和 `s2` 间切换，但仍保持在预期的 interfacial / radical-producing oxidant states 内。

6. Freely learned states / no RTD / no reduced-chemistry correction 最初属于 P1 或受阻任务；后续已补齐。
   - reduced-chemistry correction 后续已实现 residual correction，并进入 LABP v2 stress-test 配置。
   - OH/TA flow RTD head 后续已作为 reduced-order mean-residence proxy 实现；校准 RTD 仍需要原始 RTD 或自有实验。

## 是否符合原实验方案预期

结论：部分符合，而且方向正确。

符合的部分：
- 不是 direct ML 主线，而是 state-resolved LABP closure。
- 单泡相图、物理状态先验、virtual prior worlds、LABP v1、radius-state decomposition、核心消融和外部 model checking 都已经形成闭环。
- 当前结果足以支撑 manuscript v0 和更新后的 Figure 6 v1。

还不符合的部分：
- P0 强消融主链条已基本完成，但 P1 消融仍未完成。
- 还不能宣称所有 physics constraints 都已进入训练损失。
- 还不能宣称优于 CatBoost / Pi-groups baseline。
- 能量预算约束已通过 no-energy diagnostic 证明其 magnitude-control 作用，但还不能宣称这是特定反应器的校准声功率闭合。

## 下一步最应该做什么

下一步优先级应是：把已闭合的内部验证结果写入正文，并决定是否继续做 P1 消融。

推荐顺序：

1. 做 formal threshold constraint，或将其明确放入下一版模型。
2. 决定 freely learned states / RTD / reduced-chemistry correction 是否作为 P1 消融继续做，还是放入 limitations / future work。
3. 继续扩写 Section 8 external model checking。

最建议立即执行的任务：

**formal threshold constraint 或 Section 8 external model checking 写作。**

原因：
- Figure 6 总图和 Section 7 结果段已经闭合。
- 下一步应在补物理约束和推进文稿之间二选一，避免继续堆不进入论文主线的实验。

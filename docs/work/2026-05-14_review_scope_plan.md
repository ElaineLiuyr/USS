# 2026-05-14 Review Scope and Revision Plan

## 判断

这轮审稿意见整体合理，核心问题不是模型是否有价值，而是当前稿件容易让读者把 simulated prior-world performance 误读为真实实验预测性能。应采纳的主线是：

- 强化“simulation-trained mechanistic closure framework”定位；
- 明确区分 internal/synthetic validation 与 external qualitative model checking；
- 将 OH/H2O2/KI 写成 proxy 或 virtual observables，避免定量产率暗示；
- 将 integrated-head 0.017 logMAE 降级为 internal consistency / oracle-head test；
- 上移 grouped holdout 尤其 leave-reactor 的较弱泛化结果；
- 补可复现材料、声场细节、identifiability 和更强 latent bottleneck baseline。

## 需要谨慎处理的意见

- “必须补真正 setting-level external test”是合理愿望，但公开文献常缺完整 pressure/nuclei/setting-level dosimetry。计划先做 setting-level 数据可用性审计；如果找不到可靠数据，则进一步降低标题、摘要和结论的预测主张。
- “实验验证不足”不一定导致否定稿件，但必须避免把 Kanthale/RSC/Juretic 写成 strict validation。
- “单标量失败”应限定为 proposed virtual-world generator 内的结果；下一步用 2D/3D bottleneck 和 multi-index activity baseline 作为更强对照。

## 已加入 list.md 的新任务

- Claim-scope pass：摘要、结果、结论、图注全部区分 simulated prior-world metrics 和 qualitative external checks。
- Proxy observable pass：OH/H2O2/KI 降级为 proxy/virtual observables。
- Integrated-head demotion：0.017 logMAE 只作为 internal consistency / oracle-head test。
- Grouped holdout 上移：摘要/结论报告 leave-reactor/frequency/nuclei 结果。
- External checks 命名统一为 qualitative consistency checks。
- Setting-level external data audit。
- GitHub review-ready release。
- Identifiability / non-uniqueness analysis。
- 2D/3D latent bottleneck 和 multi-index activity baseline。
- Acoustic field / shielding specification。
- Fig.2/Fig.4/Fig.6/Fig.7 readability and table placement。
- Title / terminology pass。
- Solver failure distribution and surrogate-error propagation。

## 下一步

最优执行顺序是先改文字主张和摘要，再补实验/图表。否则继续增加模型结果会进一步加大“过度预测”风险。

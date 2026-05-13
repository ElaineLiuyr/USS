# 第二轮审稿意见分析与修改计划

日期：2026-05-13

## 总体判断

这轮意见总体合理，且比上一轮更接近真实审稿阶段会关注的问题。当前稿件已经解决了贡献定位、single-bubble 方法可复现性、strong scalar baseline、radius no-state baseline、外部 mapping audit 和 reduced-chemistry 表述等关键问题，但仍有四类风险需要继续补强：

1. `LABP v1` 仍是 joint amortized closure，不是训练时强制 `latent -> head -> observable` 的 integrated model。
2. simulated prior-world 证据仍需更突出 out-of-prior / block-split validation。
3. 外部文献检查仍要避免 strict validation 语气，并补 Kanthale pressure mapping sensitivity。
4. 图件、术语、代码数据 artifact 和基础引用还不够投稿友好。

## 采纳为 P0 的意见

| 审稿意见 | 判断 | 已加入 list.md 的修改 |
|---|---|---|
| 补 integrated-head LABP 或进一步降低 v1 声称 | 合理，直接关系核心主张 | 新增 P0：训练 integrated-head prototype |
| block-split validation 需要主文呈现 | 合理；已有结果但展示不足 | 新增 P0：提升 grouped validation 到主文/Fig.6 |
| Kanthale pressure mapping sensitivity | 合理，当前线性映射仍人为 | 新增 P0：linear/sqrt、`P_min/P_max`、frequency mapping sensitivity |
| `s4` dominant 样本太少 | 合理，需证明不支配结论 | 新增 P0：`s4` merge/threshold sensitivity |
| “high-fidelity chemistry” 术语仍偏强 | 合理，易被误读为详细化学验证 | 新增 P0：全文改称 reduced-chemistry sensitivity/stress test |
| 提供匿名 review artifact / 最小复现包 | 合理，计算链条复杂时很重要 | 新增 P0：review artifact manifest/package |

## 采纳为 P1 的意见

| 审稿意见 | 判断 | 已加入 list.md 的修改 |
|---|---|---|
| scalar baseline 结果应在摘要/结论中突出 | 合理，支持核心 hypothesis | 新增 P1：Abstract/Conclusions 强化信息瓶颈表述 |
| radius no-state baseline 应更醒目 | 合理，公平对照 | 新增 P1：Figure 6 submission 版按 baseline 类型分组 |
| Figure 2/6/7 太密 | 合理，影响审稿体验 | 扩展原 P1 图件任务，允许拆图 |
| cycle-convergence check | 合理，支撑 4-cycle 单泡协议 | 新增 P1：4 vs 8 vs 12 cycles check |
| polytropic model 限制前置 | 合理，避免读者误解 | 新增 P1：Methods 前置 low-fidelity 边界 |
| terminology / nomenclature / references | 合理，提升可读性和期刊适配 | 新增/扩展 P1：符号表、术语 pass、参考文献扩展 |

## 已完成但需要更清楚呈现的点

- grouped validation 已完成，但需进入主文摘要图/表。
- RSC 2025 已改为 summary-statistic correlation check，但仍需在全文术语 pass 中避免任何 setting-level validation 暗示。
- high-fidelity 表述已降级过一次，但术语本身仍建议统一改为 reduced-chemistry sensitivity。
- strong scalar 和 radius no-state baseline 已完成，但摘要、结论和 Fig.6 中还应更直接体现。

## 暂不单独新增的意见

- “Juretic 更突出”：并入外部文献结果写作和 Figure 7 改版，不单列新实验任务。
- “RSC 定量 validation 不足”：当前已明确 summary-statistic model check，后续只做措辞和图件修订；若拿不到完整 114-setting dosimetry 原始数据，不应升级为更强验证。


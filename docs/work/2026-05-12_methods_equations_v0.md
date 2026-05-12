# Methods Equations v0

## 做了什么

- 新增 `manuscript/methods_equations_v0.md`。
- 在 `manuscript/labp_manuscript_draft_v0.md` 中加入 `2.10 Formal model equations`。
- 将当前代码实现对应的 acoustic field、population prior、state prior、LABP closure、observable heads、loss function 和 validation metrics 写成公式。
- 更新 `list.md` 中 Section 3-5 的写作状态说明。

## 输出

- `manuscript/methods_equations_v0.md`
- `manuscript/labp_manuscript_draft_v0.md`
- `list.md`

## 主要结果

已补充以下公式：

- `P_a^0(x)` 和 mean-field shielding `P_a^eff(x)`。
- Minnaert radius proxy 与 mixture-lognormal radius prior。
- Population-prior density `n_u(x,R0|xi,u)`。
- Single-bubble response `q_phi = S_phi(...)`。
- Physics-defined state prior `pi_phys(s|q_phi)` 和当前 s0-s4 score forms。
- Manuscript-level `n_theta(x,R0,s|xi,u)` 与 `pi_theta proportional to pi_phys exp(r_theta)`。
- 当前 v1 离散 closure 的 observable/state/radius-state logits。
- SL、OH、H2O2、KI heads。
- Closure training loss、logMAE、correlation distance 和 one-point calibration。

## 结果

方法公式 v0 已经可以支撑 manuscript 的 Methods 部分。下一步需要把这些公式压缩成主文版，把实现细节移入 Supplementary Information。

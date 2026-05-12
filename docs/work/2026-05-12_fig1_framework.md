# Figure 1 Framework Draft

## 做了什么

- 新增 `scripts/plot_fig1_framework.py`。
- 生成 LABP 论文主线框架图，明确从操作条件、理想声场、单泡声化学、物理定义状态、LABP closure 到 observable heads 的路径。
- 在图中单独标出 simulation-only training 和 external literature model checking，强调文献数据不参与训练。

## 输出

- `figures/draft/Fig1_framework_v1.png`
- `figures/draft/Fig1_framework_v1.pdf`
- `results/figures/fig1_framework_v1/panel_data.json`

## 主要结果

Figure 1 v1 已覆盖：

- acoustic field -> single-bubble chemo-dynamics -> physics-defined states；
- state-resolved LABP closure `n_theta(x, R0, s | xi, u)`；
- energy budget、threshold、shielding、state-prior KL、smoothness 约束；
- SL、OH/TA、H2O2、KI/I3- 和 SCL correlation-only check；
- Kanthale、RSC 2025、Juretic 的外部 model checking。

## 复现命令

```bash
conda run -n SNN python scripts/plot_fig1_framework.py
```

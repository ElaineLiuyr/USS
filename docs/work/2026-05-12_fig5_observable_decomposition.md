# Figure 5 Observable Decomposition v1

## 做了什么

- 修正 `src/observables/heads.py` 中 observable state decomposition 的记录方式。
- 重新生成 `population_prior_v1_2k` virtual worlds 的 `latent_state_decomposition.csv`。
- 新增并运行 `scripts/plot_observable_decomposition.py`。
- 生成 Figure 5 草图和 panel 数据。
- 重跑外部文献 model-checking，保证 RSC SCL sensitivity 与新的 decomposition 一致。

## 关键修正

旧的 state contribution proxy 是把已经混合后的 local observable 再乘状态概率，导致 SL/OH/H2O2/KI 的状态分解过于相似。

现在改为按 observable head 的逐状态组件记录：

- SL: `s3_sl_active + 0.65 s4_over_hot_consuming`
- OH: `0.65 s1_interfacial_ros + s2_radical_producing + 0.25 s3_sl_active`
- H2O2: `s1 + s2 + 0.25 s3` 生成项，并用 `s4` consumption 对 source 贡献做净化缩放
- KI: `s1 + s2 + 0.20 s3` 作用于净氧化 proxy
- SCL*: correlation-only，作为 `s1_interfacial_ros` 相关性检查，不作为定量训练目标

## 输出

- `figures/draft/Fig5_observable_decomposition_v1.png`
- `figures/draft/Fig5_observable_decomposition_v1.pdf`
- `results/figures/fig5_observable_decomposition_v1/panel_a_global_state_contribution_fractions.csv`
- `results/figures/fig5_observable_decomposition_v1/panel_b_contribution_matrix.csv`
- `results/figures/fig5_observable_decomposition_v1/panel_c_frequency_state_contribution_fractions.csv`
- `results/figures/fig5_observable_decomposition_v1/panel_d_enrichment_matrix.csv`
- `results/figures/fig5_observable_decomposition_v1/caption_and_notes.md`

## 主要结果

全局贡献比例：

- SL: `s3_sl_active` 0.998，`s4_over_hot_consuming` 0.0016。
- OH: `s1_interfacial_ros` 0.200，`s2_radical_producing` 0.614，`s3_sl_active` 0.186。
- H2O2: `s1` 0.278，`s2` 0.554，`s3` 0.168。
- KI: `s1` 0.279，`s2` 0.580，`s3` 0.142。
- SCL*: `s1_interfacial_ros` 1.000，correlation-only。

这些结果比旧 decomposition 更符合 LABP 论文主张：SL、bulk radicals、net oxidation 和 SCL-like response 不是同一个 activity scalar 的读数。

## 复现命令

```bash
conda run -n SNN python scripts/run_population_prior_smoke.py --config configs/population_prior_v1_2k.yaml
conda run -n SNN python scripts/plot_observable_decomposition.py
conda run -n SNN python scripts/run_literature_model_checks.py
```


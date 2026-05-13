# LABP v2 Corrected Surrogate + Formal State Correction

## 做了什么

- 在 `src/inference/surrogate_predict.py` 中加入 `ResidualCorrectedSingleBubbleSurrogate`。
- 在 `scripts/run_population_prior_smoke.py` 中接入 residual-corrected surrogate 开关。
- 新增 `configs/population_prior_v2_corrected.yaml`，用 target-weighted `S_phi` 加 reduced-chemistry residual correction 生成 virtual worlds。
- 扩展 `scripts/prepare_labp_closure_smoke_data.py`，支持 `state_prior_csv`，可把 uncorrected v1 state fractions 作为 `pi_phys`。
- 扩展 `scripts/train_labp_closure_smoke.py`，支持 formal state correction：
  - `pi_theta ∝ pi_phys exp(r_theta)`；
  - `KL(pi_theta || pi_phys)`；
  - corrected target state supervision；
  - radius-binned latent target 继续保留。
- 新增 `configs/labp_closure_v2_formal.yaml` 并完成训练。

## 结果

### Corrected virtual worlds

- 配置：`configs/population_prior_v2_corrected.yaml`
- 输出：
  - `data/virtual_worlds/population_prior_v2_corrected/macro_observables.csv`
  - `data/virtual_worlds/population_prior_v2_corrected/latent_state_decomposition.csv`
  - `data/virtual_worlds/population_prior_v2_corrected/radius_state_decomposition.csv`
  - `results/virtual_worlds/population_prior_v2_corrected/summary.csv`
  - `figures/draft/population_prior_v2_corrected.png`
- 规模：2160 worlds。
- residual correction 按 world 加权后的中位修正量：
  - OH: -70.754 / -60.580 / -57.851 log10 units for horn / standing-wave / uniform；
  - H2O2: -72.071 / -64.017 / -63.155 log10 units for horn / standing-wave / uniform。

### Formal LABP v2 training

- 配置：`configs/labp_closure_v2_formal.yaml`
- 数据集：`data/virtual_worlds/labp_closure_v2_formal/`
- checkpoint：`models/labp_closure/labp_closure_v2_formal.pt`
- 结果：`results/labp/labp_closure_v2_formal/`
- 图：`figures/draft/labp_closure_v2_formal_predictions.png`
- split：1512 train / 324 val / 324 test。
- uncorrected prior vs corrected target 的 mean absolute state shift：
  - train 0.0140；
  - val 0.0145；
  - test 0.0139。

## Test metrics

| metric | value |
|---|---:|
| observable log10 MAE mean | 2.699 |
| observable log10 RMSE mean | 4.557 |
| observable log10 R2 mean | 0.898 |
| state-fraction MAE mean | 0.00646 |
| state KL mean | 0.00131 |
| radius-state fraction MAE mean | 0.00184 |
| radius-state KL mean | 0.01448 |

## Observable-level test metrics

| observable | log10 MAE | R2 |
|---|---:|---:|
| `Y_SL` | 0.753 | 0.911 |
| `Y_OH` | 4.183 | 0.885 |
| `Y_H2O2` | 0.695 | 0.941 |
| `Y_KI` | 5.164 | 0.853 |

## 解释

v2 corrected worlds 的 OH/KI 动态范围显著扩大，导致 observable log10 MAE 明显高于 v1 radius closure；但 R2 仍接近 0.90，说明模型主要趋势可学。latent state 与 radius-state decomposition 仍保持较低误差，说明 formal `pi_phys -> pi_theta` 接口已经可以承接 corrected state targets。

这一步不应被表述为“高保真绝对产率预测”。它是 reduced-chemistry residual correction 对 LABP closure 的机制敏感性接入版本。

# Spatial Smoothness Constraint

## 做了什么

- 新增 `src/constraints/smoothness.py`。
- 新增 `scripts/analyze_spatial_smoothness_constraint.py`。
- 实现 pointwise latent population density：

`N_theta(x) = int n_theta(x,R0)dR0`

- 对 log-transformed `N_theta(x)` 构造 graph finite-difference smoothness penalty。
- 为不同反应器设置默认权重：
  - uniform: 0.1；
  - standing-wave: 1.0；
  - horn near-field: 0.25。
- 更新 manuscript methods、SI 和 methods equations 中的 smoothness 公式说明。

## 输入

- `configs/population_prior_v1_2k.yaml`
- `src/acoustics/fields.py`
- `src/population/priors.py`

该诊断不调用 surrogate，只使用 population prior 和 acoustic field 生成 `N_theta(x)`。

## 输出

- `results/acoustics/spatial_smoothness.md`
- `results/acoustics/spatial_smoothness_metrics.csv`
- `results/acoustics/spatial_smoothness_summary.csv`
- `results/acoustics/spatial_smoothness_constant_sanity.csv`
- `figures/draft/spatial_smoothness_v1.png`
- `figures/draft/spatial_smoothness_v1.pdf`

## 主要结果

- Uniform:
  - raw median penalty: 0.000；
  - weighted median penalty: 0.000。
- Standing-wave:
  - raw median penalty: 0.033；
  - weighted median penalty: 0.033。
- Horn near-field:
  - raw median penalty: 0.278；
  - weighted median penalty: 0.069。
- Constant-field sanity max weighted penalty: 0.000e+00。

## 判断

空间平滑约束已作为可接入 `labp_formal_loss(..., smoothness_penalty=...)` 的 regularization/diagnostic term 实现。

horn near-field 的 raw roughness 明显高于 standing-wave，但默认 horn 权重较低，避免把探头近场应有的轴向/径向强梯度抹平。该设计符合论文方案中“standing-wave 与 horn 可设置不同权重”的要求。

## 复现命令

```bash
conda run -n SNN python scripts/analyze_spatial_smoothness_constraint.py
```

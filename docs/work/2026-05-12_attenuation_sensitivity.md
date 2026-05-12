# Mean-Field Attenuation Sensitivity

## 做了什么

- 新增 `scripts/analyze_attenuation_sensitivity.py`。
- 将 full virtual worlds 与 no-shielding worlds 配对，按 attenuation-strength bins 检查：
  - `Pa_eff,max / Pa_nominal`；
  - no-shielding minus full 的 effective-pressure shift；
  - SL/OH/H2O2/KI observable shifts；
  - attenuation strength 与 shift 的 Spearman sensitivity。
- 将 mean-field attenuation 明确定位为 bounded nuisance/sensitivity proxy，而不是校准声衰减模型。
- 更新 `src/acoustics/fields.py`、`docs/population_priors.md`、manuscript methods 和 SI 表述。

## 输入

- `data/virtual_worlds/population_prior_v1_2k/macro_observables.csv`
- `data/virtual_worlds/population_prior_v1_no_shielding/macro_observables.csv`

## 输出

- `results/acoustics/attenuation_sensitivity.md`
- `results/acoustics/attenuation_sensitivity_metrics.csv`
- `results/acoustics/attenuation_sensitivity_by_bin.csv`
- `results/acoustics/attenuation_sensitivity_high_pressure.csv`
- `results/acoustics/attenuation_sensitivity_spearman.csv`
- `figures/draft/attenuation_sensitivity_v1.png`
- `figures/draft/attenuation_sensitivity_v1.pdf`

## 主要结果

- Paired worlds: 2160。
- High-pressure rows (`pressure >= 650000 Pa`): 720。
- Strongest attenuation bin (`1.25-1.5`) median full `Pa_eff,max / Pa_nominal`: 0.412。
- Strongest attenuation bin median no-shielding `Pa_eff,max` log10 shift: 0.040。
- Strongest attenuation bin median no-shielding observable log10 shifts:
  - SL: 0.365；
  - OH: 0.306；
  - H2O2: 0.284；
  - KI: 0.277。
- High-pressure Spearman(attenuation strength, no-shielding `Pa_eff` shift): 0.581。

## 判断

mean-field attenuation 已经可以作为 sensitivity-bounded shielding proxy 收口。它在 virtual worlds 中提供机制性限制作用，但不能写成特定反应器的已校准声衰减系数。

## 复现命令

```bash
conda run -n SNN python scripts/analyze_attenuation_sensitivity.py
```

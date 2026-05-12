# Shielding Sanity

## 做了什么

- 新增 `scripts/analyze_shielding_sanity.py`。
- 将 full virtual worlds 与 no-shielding virtual worlds 按 `condition_id/world_id/reactor/frequency/pressure/nuclei_mode` 配对。
- 单独检查 mean-field shielding 对：
  - effective pressure attenuation；
  - high attenuation / high pressure observable shifts；
  - high-pressure response increments；
  - pressure-response trend diagnostics。

## 输入

- `data/virtual_worlds/population_prior_v1_2k/macro_observables.csv`
- `data/virtual_worlds/population_prior_v1_no_shielding/macro_observables.csv`

## 输出

- `results/acoustics/shielding_sanity.md`
- `results/acoustics/shielding_sanity_metrics.csv`
- `results/acoustics/shielding_sanity_paired_worlds.csv`
- `results/acoustics/shielding_attenuation_factor_by_bin.csv`
- `results/acoustics/shielding_high_pressure_shifts.csv`
- `results/acoustics/shielding_pressure_response.csv`
- `figures/draft/shielding_sanity_v1.png`
- `figures/draft/shielding_sanity_v1.pdf`

## 主要结果

- Paired worlds: 2160。
- High attenuation/high pressure subset rows: 234。
- High-subset median `Pa_eff,max / Pa_nominal`:
  - full shielding: 0.431；
  - no shielding: 0.539。
- High-subset median no-shielding log10 shifts:
  - SL: 0.295；
  - OH: 0.262；
  - H2O2: 0.258；
  - KI: 0.244。
- Positive shift fractions:
  - SL: 0.692；
  - OH: 0.769；
  - H2O2: 0.769；
  - KI: 0.697。
- Plateau-like high-pressure increment fraction from 650 to 800 kPa:
  - full shielding: 0.583；
  - no-shielding: 0.500。

## 判断

这个 sanity check 支持 shielding 是高 attenuation / 高 pressure 条件下的 limiting mechanism：关闭 shielding 会系统性提高 effective pressure 和 observable proxies。

但该结果不应被写成“已复现实验高功率 plateau”。当前 attenuation strength 是 virtual-prior nuisance variable，未用真实声场或声功率标定；pressure-response table 应作为趋势诊断和机制消融证据使用。

## 复现命令

```bash
conda run -n SNN python scripts/analyze_shielding_sanity.py
```

# Shielding Sanity Check

## Purpose

This check isolates the idealized mean-field shielding module by comparing paired virtual worlds generated with the full path-integrated attenuation model and with shielding disabled. It is a sanity check for the reduced-order acoustic-field representation, not a calibrated attenuation model for a specific reactor.

## Key Results

- Paired worlds: 2160.
- High attenuation/high pressure subset rows: 234.
- Median `Pa_eff,max / Pa_nominal` in the high subset: 0.431 with shielding vs 0.539 without shielding.
- High-subset median no-shielding log10 shifts: SL 0.295, OH 0.262, H2O2 0.258, KI 0.244.
- Plateau-like high-pressure increment fraction from 650 to 800 kPa: full 0.583, no-shielding 0.500.

## Attenuation Factor by Reactor and Attenuation Bin

| reactor_type    | attenuation_bin   |   rows |   full_median_Pa_eff_max_over_Pa |   full_p10_Pa_eff_max_over_Pa |   no_shield_median_Pa_eff_max_over_Pa |   Pa_eff_max_median_log10_shift |
|:----------------|:------------------|-------:|---------------------------------:|------------------------------:|--------------------------------------:|--------------------------------:|
| horn_near_field | 0-0.5             |    243 |                         0.573312 |                      0.260123 |                              0.58244  |                      0.00600113 |
| horn_near_field | 0.5-1.0           |    254 |                         0.531959 |                      0.258329 |                              0.563795 |                      0.0233895  |
| horn_near_field | 1.0-1.25          |    113 |                         0.530201 |                      0.279144 |                              0.572711 |                      0.0333492  |
| horn_near_field | >=1.25            |    110 |                         0.449377 |                      0.248813 |                              0.49325  |                      0.0409597  |
| standing_wave   | 0-0.5             |    247 |                         0.480926 |                      0.254844 |                              0.544794 |                      0.0542864  |
| standing_wave   | 0.5-1.0           |    239 |                         0.380516 |                      0.198158 |                              0.521911 |                      0.13469    |
| standing_wave   | 1.0-1.25          |    118 |                         0.373834 |                      0.17354  |                              0.567592 |                      0.189203   |
| standing_wave   | >=1.25            |    116 |                         0.323822 |                      0.189315 |                              0.52701  |                      0.214793   |
| uniform         | 0-0.5             |    237 |                         0.581393 |                      0.281863 |                              0.585654 |                      0.00413094 |
| uniform         | 0.5-1.0           |    238 |                         0.517418 |                      0.256175 |                              0.533937 |                      0.013212   |
| uniform         | 1.0-1.25          |    122 |                         0.50236  |                      0.242434 |                              0.525506 |                      0.0203347  |
| uniform         | >=1.25            |    123 |                         0.549075 |                      0.237325 |                              0.583295 |                      0.0247215  |

## High Attenuation / High Pressure Shifts

| observable   |   rows |   median_log10_shift |   p90_log10_shift |   positive_shift_fraction |
|:-------------|-------:|---------------------:|------------------:|--------------------------:|
| Pa_eff_max   |    234 |            0.0396271 |          0.204673 |                  1        |
| Y_SL         |    234 |            0.294636  |          1.78528  |                  0.692308 |
| Y_OH         |    234 |            0.2615    |          0.945187 |                  0.769231 |
| Y_H2O2       |    234 |            0.25823   |          0.809694 |                  0.769231 |
| Y_KI         |    234 |            0.243652  |          0.8449   |                  0.696581 |

## Pressure Response Metrics

| model          | reactor_type    | observable   |   log10_increment_120_to_800kPa |   log10_increment_350_to_800kPa |   log10_increment_650_to_800kPa | high_pressure_plateau_like   |
|:---------------|:----------------|:-------------|--------------------------------:|--------------------------------:|--------------------------------:|:-----------------------------|
| full_shielding | horn_near_field | Y_SL         |                         7.5887  |                       2.49173   |                      -0.0890672 | True                         |
| full_shielding | standing_wave   | Y_SL         |                        12.565   |                       3.51563   |                       0.928929  | False                        |
| full_shielding | uniform         | Y_SL         |                         6.94029 |                       0.343615  |                      -0.993191  | True                         |
| full_shielding | horn_near_field | Y_OH         |                         4.18881 |                       0.97902   |                      -0.265573  | True                         |
| full_shielding | standing_wave   | Y_OH         |                         6.74457 |                       2.07643   |                       0.711707  | False                        |
| full_shielding | uniform         | Y_OH         |                         3.96483 |                       0.0936739 |                      -0.438493  | True                         |
| full_shielding | horn_near_field | Y_H2O2       |                         3.51512 |                       0.96606   |                      -0.158908  | True                         |
| full_shielding | standing_wave   | Y_H2O2       |                        13.4384  |                       1.63409   |                       0.74619   | False                        |
| full_shielding | uniform         | Y_H2O2       |                         3.16459 |                      -0.0483258 |                      -0.54741   | True                         |
| full_shielding | horn_near_field | Y_KI         |                         7.97218 |                       1.50471   |                       0.130222  | False                        |
| full_shielding | standing_wave   | Y_KI         |                         9.05465 |                       2.26509   |                       0.710533  | False                        |
| full_shielding | uniform         | Y_KI         |                         8.1337  |                       0.339185  |                      -1.01354   | True                         |
| no_shielding   | horn_near_field | Y_SL         |                         8.5668  |                       2.52884   |                       1.01575   | False                        |
| no_shielding   | standing_wave   | Y_SL         |                         6.93636 |                       1.04413   |                       0.455149  | False                        |
| no_shielding   | uniform         | Y_SL         |                         4.1724  |                       0.248976  |                      -0.346808  | True                         |
| no_shielding   | horn_near_field | Y_OH         |                         4.37881 |                       1.05095   |                      -0.25012   | True                         |
| no_shielding   | standing_wave   | Y_OH         |                         3.54532 |                       0.548654  |                       0.397926  | False                        |
| no_shielding   | uniform         | Y_OH         |                         2.12914 |                       0.198961  |                      -0.115385  | True                         |
| no_shielding   | horn_near_field | Y_H2O2       |                         3.65691 |                       1.01999   |                      -0.312265  | True                         |
| no_shielding   | standing_wave   | Y_H2O2       |                         2.97506 |                       0.48111   |                       0.535263  | False                        |
| no_shielding   | uniform         | Y_H2O2       |                         1.48192 |                       0.126045  |                      -0.0777255 | True                         |
| no_shielding   | horn_near_field | Y_KI         |                         8.71374 |                       1.94663   |                       0.651632  | False                        |
| no_shielding   | standing_wave   | Y_KI         |                         9.35116 |                       0.856865  |                       0.16003   | False                        |
| no_shielding   | uniform         | Y_KI         |                         6.6113  |                      -1.571     |                      -1.3608    | True                         |

## Interpretation

The full mean-field shielding path lowers the effective peak pressure relative to the no-shielding ablation and produces systematic observable shifts in high attenuation/high pressure worlds. The pressure-response table is reported as a trend diagnostic; because the current prior worlds are not calibrated to a specific reactor and include changing bubble state composition, this check supports a shielding limiting effect rather than a quantitative claim of a measured high-power plateau.

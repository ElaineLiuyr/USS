# Single-Bubble Surrogate `S_phi` Specification

## Purpose

`S_phi` is the reduced-order surrogate for the low-fidelity Keller-Miksis single-bubble simulator. It maps operating and material inputs to the single-bubble response vector `q_phi`. The surrogate is trained only on simulated low-fidelity data, not on literature validation data.

## Input

The v1 surrogate uses a single-frequency water/air input vector:

| feature | definition |
|---|---|
| `log10_frequency_Hz` | `log10(frequency_Hz)` |
| `pressure_MPa` | acoustic pressure amplitude in MPa |
| `log10_R0_m` | `log10(R0_m)` |
| `temperature_K` | liquid temperature |
| `log10_viscosity_Pa_s` | `log10(viscosity_Pa_s)` |
| `surface_tension_N_m` | surface tension |
| `gas_saturation` | dissolved gas saturation proxy |
| `log10_R0_over_minnaert` | `log10(R0 / R_res(f))` using the Minnaert radius proxy |
| `pressure_over_static` | `Pa / 101325` |
| `mechanical_index_proxy` | `Pa / sqrt(frequency_Hz)` |

All input features are standardized with train-split means and standard deviations.

## Output

The regression target is the low-fidelity single-bubble response vector:

| target | transform |
|---|---|
| `Rmax_over_R0` | `log10(y + eps)` |
| `Rmin_over_R0` | `log10(y + eps)` |
| `Tmax_K` | `log10(y + eps)` |
| `max_wall_velocity_m_s` | `log10(y + eps)` |
| `collapse_severity` | `log10(y + eps)` |
| `E_abs_proxy_J` | `log10(y + eps)` |
| `Phi_OH_low` | `log10(y + eps)` |
| `Phi_H2O2_low` | `log10(y + eps)` |
| `Phi_H2O2_bubble_low` | `log10(y + eps)` |
| `Phi_H2O2_recomb_low` | `log10(y + eps)` |
| `Phi_SL_low` | `log10(y + eps)` |
| `Phi_interface_low` | `log10(y + eps)` |
| `Phi_red_low` | `log10(y + eps)` |
| `Phi_consume_low` | `log10(y + eps)` |
| `Phi_collapse_work_low` | `log10(y + eps)` |

The transformed targets are also standardized with train-split means and standard deviations. The v1 transform uses target-specific log floors: dynamic quantities use small physical floors such as `1e-12`, energy uses `1e-30`, and chemistry / light proxy quantities use `1e-80`. This avoids letting exact zero proxy values dominate the regression loss as artificial `-300` log targets.

## Failure Handling

Rows with `failure_flag = true` are retained in metadata and in split-level failure summaries, but are excluded from the v1 regression loss because their response vector may contain NaN values from solver exceptions.

Rows where the ODE solver terminates through a termination event but does not raise `failure_flag` remain valid. They represent bounded termination behavior already encoded in the low-fidelity simulator.

The v1 pipeline also prepares `failure_<split>.npz` files that retain all rows and use the same standardized input transform. A separate failure-risk classifier is trained from these files. Because failures are very rare, the classifier should be interpreted as a risk-ranking score rather than a hard rejection gate.

## Splits

The prepared files are written under `data/single_bubble/surrogate_v1/`:

| file | content |
|---|---|
| `train.npz` | valid train regression arrays |
| `val.npz` | valid validation regression arrays |
| `test.npz` | valid in-domain test regression arrays |
| `ood_frequency.npz` | valid frequency-OOD regression arrays |
| `ood_radius.npz` | valid radius-OOD regression arrays |
| `metadata_<split>.csv` | valid-row sample metadata for each split |
| `failure_<split>.npz` | all-row arrays for failure-risk classification |
| `failure_metadata_<split>.csv` | all-row metadata for failure-risk classification |
| `all_rows_metadata.csv` | metadata for all rows, including failures |
| `transforms.json` | input and target transform parameters |
| `summary.csv` | split counts and failure counts |

## Baselines

Three first-pass baselines are used:

1. `MLP`: standardized inputs to standardized log-targets.
2. `Fourier-feature MLP`: random Fourier features of standardized inputs followed by the same MLP head.
3. `MoE MLP`: a soft-gated mixture of MLP experts for regime-dependent response surfaces.

Evaluation is reported in transformed log10 space using mean log10 MAE, log10 RMSE and R2 for `val`, `test`, `ood_frequency` and `ood_radius`.

# Population-Prior Worlds

## Purpose

Population-prior worlds provide simulated nuisance-variable ensembles for the LABP closure. They are not treated as recovered true bubble populations. They define physically plausible latent worlds that couple idealized acoustic fields, nuclei distributions, shielding, survival / fragmentation, the trained single-bubble surrogate `S_phi`, and multi-observable heads.

## Nuisance Variable `u`

The current v0 nuisance vector is:

| variable | meaning |
|---|---|
| `nuclei_mode` | radius-distribution family: `small_nuclei`, `resonant`, or `broad_tail` |
| `number_density_m3` | total bubble-number scale |
| `eta_ac` | acoustic coupling factor mapping nominal pressure to local pressure |
| `attenuation_strength` | mean-field cavitation shielding strength |
| `spatial_focus` | exponent controlling how strongly nuclei concentrate in high-pressure regions |
| `fragmentation_strength` | high-pressure / large-radius survival penalty |

## Acoustic Fields

The smoke-test implementation supports three idealized fields:

| reactor | implementation | note |
|---|---|---|
| `uniform` | constant pressure amplitude over 1D points | baseline ideal reactor |
| `standing_wave` | normalized `abs(sin(pi x))` pressure profile with a floor | idealized standing-wave reactor |
| `horn_near_field` | semi-empirical `exp(-z/lz) exp(-r^2/(2 lr^2))` map | idealized near-field representation, not a calibrated horn simulation |

Mean-field attenuation is applied as:

```text
Pa_eff(x) = Pa0(x) exp[-a_u C(x)]
```

where `a_u` is the sampled attenuation strength and `C(x)` is a normalized cumulative density proxy along the propagation coordinate.

`a_u` is treated as a bounded nuisance/sensitivity parameter over the sampled virtual worlds. It is not calibrated to a measured acoustic absorption coefficient. The paired full/no-shielding sensitivity check is reported in `results/acoustics/attenuation_sensitivity.md`.

## Nuclei Priors

Each nuclei mode is represented as a three-component lognormal mixture relative to the Minnaert radius:

| mode | qualitative behavior |
|---|---|
| `small_nuclei` | more sub-resonant nuclei with a small large-radius tail |
| `resonant` | highest weight near the resonance radius |
| `broad_tail` | broad mixture with a stronger large-radius tail |

## Survival / Fragmentation Prior

The v0 survival model is a soft pressure-activation term multiplied by a high-pressure large-radius fragmentation penalty. It is intentionally simple and is used only to generate diverse virtual worlds.

## Observable Heads

The smoke-test heads integrate state-weighted surrogate outputs:

| observable | dominant terms |
|---|---|
| `Y_SL` | `Phi_SL_low` weighted by `s3` and `s4` |
| `Y_OH` | `Phi_OH_low` weighted by `s1`, `s2`, and part of `s3` |
| `Y_H2O2` | `Phi_H2O2_low` plus recombination, with `s4` consumption penalty |
| `Y_KI` | net oxidation proxy using OH/H2O2 minus reducing proxy |

These heads are for virtual-world generation and smoke testing. They are not calibrated to literature magnitudes.

## Current Smoke Test

Configuration:

```text
configs/population_prior_smoke.yaml
```

Outputs:

```text
data/virtual_worlds/population_prior_smoke_v0/macro_observables.csv
data/virtual_worlds/population_prior_smoke_v0/latent_state_decomposition.csv
results/virtual_worlds/population_prior_smoke_v0/summary.csv
figures/draft/population_prior_smoke_v0.png
```

The current smoke test generates 108 worlds: 3 reactor types, 4 frequencies, 3 pressures and 3 nuisance worlds per condition.

## Interpretation

This module currently provides a prior-world generator, not a trained LABP closure. The next step is to train an amortized LABP model to approximate these prior-world outputs and latent decompositions from operating conditions and nuisance variables.

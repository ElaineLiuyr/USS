# State-free population-integral architectural control

This is an internal architectural control within one simulation study, not an external benchmark. All paths use the same state-free dimensionless targets and the same five seed-specific, condition-disjoint splits; no generator factor labels, mechanical-state axis, or auxiliary state/rate supervision enter either primary observable path. P0 uses 12 radius-only quadrature cells.

## Primary paired result

P0 population integral (111,933 parameters) had test macro log10 MAE 0.892924 ± 0.135043 and mean log10-scale R² 0.811108 ± 0.047950.
The capacity-matched direct control (111,898 parameters) had MAE 1.010197 ± 0.115605 and R² 0.782098 ± 0.040450.
The paired direct-minus-integral MAE difference was +0.117273 (95% paired seed-resampling bootstrap interval +0.070671 to +0.172688); P0 had lower MAE on 5/5 splits.
The two primary models differ by 35 parameters (0.031% of P0).

| seed | P0 MAE | matched-direct MAE | direct − P0 | P0 R² | matched-direct R² |
|---:|---:|---:|---:|---:|---:|
| 20260715 | 1.057114 | 1.193674 | +0.136560 | 0.849396 | 0.803477 |
| 20260716 | 1.004224 | 1.052252 | +0.048028 | 0.729397 | 0.719219 |
| 20260717 | 0.737580 | 0.955418 | +0.217838 | 0.837443 | 0.813916 |
| 20260718 | 0.799305 | 0.909880 | +0.110575 | 0.830014 | 0.810119 |
| 20260719 | 0.866398 | 0.939761 | +0.073363 | 0.809289 | 0.763758 |

## Observable-level five-seed aggregates

| observable | P0 MAE ± SD | matched-direct MAE ± SD |
|:--|--:|--:|
| Y_SL | 1.388002 ± 0.258918 | 1.539454 ± 0.198704 |
| Y_OH | 0.679843 ± 0.146341 | 0.751254 ± 0.133489 |
| Y_H2O2 | 0.769140 ± 0.085578 | 0.885358 ± 0.053848 |
| Y_KI | 0.734712 ± 0.155184 | 0.864722 ± 0.133662 |

## Excluded historical control

The five older same-scaffold direct runs are not summarized because they were trained before the mechanical-state axis was collapsed and therefore retain the superseded 12 × 5 topology. Their paths and the exclusion reason are recorded in `integrity.json`.

## Audit

All 5 paired split identities, target truths, run seeds, condition-disjointness checks, parameter counts, radius-only topology, and state-free target contracts passed. See `integrity.json` for paths and SHA-256 identities.
Intervals use 20,000 paired nonparametric bootstrap draws over the five seed/split pairs with fixed RNG seed 20260716. With only five simulation splits, they are descriptive stability summaries rather than evidence of experimental validity.

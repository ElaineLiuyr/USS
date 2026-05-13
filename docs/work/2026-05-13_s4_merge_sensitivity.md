# s4 Merge and Over-Hot Threshold Sensitivity

Date: 2026-05-13

## What Was Done

- Added `scripts/analyze_s4_merge_sensitivity.py`.
- Tested whether `s4_over_hot_consuming` controls the main LABP conclusions.
- Ran two diagnostics:
  - virtual-world label merge: merge `s4` into `s3_sl_active` in the existing population-prior decomposition;
  - formal 100k over-hot threshold sweep: vary over-hot midpoint, width and boost, and compare observable contribution fractions.
- Updated the manuscript, SI, figure captions, reproduce config, progress list and run log.

## Outputs

- `results/states/s4_merge_sensitivity/summary.md`
- `results/states/s4_merge_sensitivity/virtual_world_s4_merge_summary.csv`
- `results/states/s4_merge_sensitivity/single_bubble_s4_variant_summary.csv`
- `results/states/s4_merge_sensitivity/single_bubble_s4_dominant_counts.csv`
- `results/states/s4_merge_sensitivity/single_bubble_s4_contribution_fractions.csv`
- `results/states/s4_merge_sensitivity/single_bubble_s4_decomposition_shift.csv`
- `results/states/s4_merge_sensitivity/s4_sensitivity_compact.csv`
- `manuscript/supplementary_tables/s4_sensitivity_v1.md`
- `manuscript/supplementary_tables/s4_sensitivity_v1.csv`
- `figures/draft/s4_sensitivity_v1.png`
- `figures/draft/s4_sensitivity_v1.pdf`

## Results

Virtual-world decomposition:

- `s4` population fraction: `0.00117`.
- `s4` SL contribution fraction: `0.00160`.
- `s4` direct OH/H2O2/KI contribution fraction: `0`.
- H2O2 consumption/source proxy ratio: `0.0706`.
- KI reduction/source proxy ratio: `0.181`.

Formal 100k over-hot threshold variants:

- Baseline `s4` dominant cases: `14`.
- Merge `s4 -> s3`: `0` dominant `s4` cases by construction.
- Strict midpoint 5500 K: `1` dominant `s4` case.
- Loose midpoint 4800 K and width 800 K: `14` dominant `s4` cases.
- Broad width 1200 K: `1` dominant `s4` case.
- Low boost 0: `1` dominant `s4` case.
- High boost 4: `26` dominant `s4` cases.
- No tested variant produced a dominant `s4` case below 5000 K.

Decomposition stability:

- Maximum contribution-fraction L1 shift across variants and observables: `0.150`.
- Maximum single-state fraction shift: `0.0749`.
- The largest shift is the SL partition between `s3` and `s4`.
- OH/H2O2/KI radical/oxidant group fractions are weakly affected.

## Interpretation

`s4` should be described as a rare high-temperature stress-state. It tags consuming/reducing channels in extreme-collapse regimes, but it does not dominate the virtual-world population or the bulk oxidant observable heads. The core multi-observable conclusion does not depend on treating the 14 baseline dominant `s4` cases as a separate statistically common class.

# Kanthale Pressure-Mapping Sensitivity

Date: 2026-05-13

## What Was Done

- Added `scripts/run_kanthale_mapping_sensitivity.py`.
- Re-ran the Kanthale normalized trend model check over 28 mapping scenarios.
- Varied:
  - reported-power transform: linear vs square-root;
  - pressure endpoints: baseline `0.12--0.80 MPa` plus perturbations spanning `0.10--0.90 MPa`;
  - frequency matching: nearest simulated frequency vs log-frequency interpolation;
  - pressure-grid selection: nearest virtual pressure point after mapping.
- Generated a compact table and sensitivity figure.
- Updated the main manuscript, SI, figure captions, reproduce config, progress list and run log.

## Outputs

- `results/literature/kanthale_mapping_sensitivity/summary.md`
- `results/literature/kanthale_mapping_sensitivity/kanthale_mapping_sensitivity_points.csv`
- `results/literature/kanthale_mapping_sensitivity/kanthale_mapping_sensitivity_metrics.csv`
- `results/literature/kanthale_mapping_sensitivity/kanthale_mapping_sensitivity_summary.csv`
- `results/literature/kanthale_mapping_sensitivity/kanthale_mapping_sensitivity_stability.csv`
- `results/literature/kanthale_mapping_sensitivity/kanthale_mapping_sensitivity_group_summary.csv`
- `manuscript/supplementary_tables/kanthale_mapping_sensitivity_v1.md`
- `manuscript/supplementary_tables/kanthale_mapping_sensitivity_v1.csv`
- `figures/draft/kanthale_mapping_sensitivity_v1.png`
- `figures/draft/kanthale_mapping_sensitivity_v1.pdf`

## Results

Baseline `linear_baseline_nearest` reproduces the main Kanthale trend metrics:

- SL global Spearman: `0.963`
- H2O2 global Spearman: `0.898`
- SL within-frequency Spearman mean: `0.952`
- H2O2 within-frequency Spearman mean: `0.938`

Across all 28 mapping scenarios:

- SL global Spearman range: `0.788--0.963`
- SL within-frequency Spearman mean range: `0.816--0.952`
- H2O2 global Spearman range: `0.589--0.916`
- H2O2 within-frequency Spearman mean range: `0.646--0.938`

The main pattern is stable for SL. H2O2 remains positively ranked but is more sensitive to square-root/high-pressure mappings.

## Interpretation

The Kanthale check should be described as broad normalized trend compatibility under idealized pressure mapping. It should not be used as evidence of a calibrated pressure-power relationship, absolute-yield prediction or peak-power prediction.

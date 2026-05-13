# 2026-05-13 grouped validation and Fig. 6 submission layout

## Completed

- Generated a submission-oriented Figure 6 with six panels:
  - model-family comparison;
  - latent decomposition errors;
  - strengthened scalar bottleneck controls;
  - block-split observable generalization;
  - block-split latent generalization;
  - mechanism-ablation summary.
- Promoted grouped / out-of-prior validation from supplementary diagnostics to the main manuscript text.
- Updated figure captions, supplementary reproducibility notes and `reproduce_all` to use the submission Figure 6.
- Re-ran artifact reproduction; all 14 lightweight steps completed successfully.

## Main Outputs

- `scripts/plot_fig6_submission.py`
- `figures/draft/Fig6_internal_validation_submission.png`
- `figures/draft/Fig6_internal_validation_submission.pdf`
- `results/figures/fig6_internal_validation_submission/`
- `manuscript/elsarticle/labp_manuscript.tex`
- `manuscript/figure_captions_v0.md`
- `manuscript/supplementary_information_draft_v0.md`
- `configs/reproduce_all.yaml`

## Key Results

Random-split radius-binned LABP remains the interpolation reference:

- observable log10 MAE: 0.533
- state-fraction MAE: 0.00745
- radius-state MAE: 0.00149

Grouped holdouts are harder out-of-prior diagnostics:

| split | folds | observable log10 MAE | state MAE | radius-state MAE | correlation distance |
|---|---:|---:|---:|---:|---:|
| leave-frequency | 8 | 1.234 | 0.0182 | 0.00491 | 0.172 |
| leave-reactor | 3 | 2.019 | 0.0362 | 0.00495 | 0.329 |
| leave-nuclei | 3 | 1.157 | 0.0337 | 0.00954 | 0.184 |

Interpretation: random held-out performance should be described as interpolation within the virtual-world prior ensemble. Leave-reactor is the limiting grouped split, so the manuscript should avoid claiming robust out-of-prior reactor extrapolation.

## Manuscript Wording Change

The internal validation section now explicitly states that grouped holdouts are block-split diagnostics, not random splits. The figure caption also states that all Figure 6 panels use simulated prior-world outputs and that literature measurements are not used in these internal tests.

## Next Step

Run Kanthale pressure-mapping sensitivity: linear vs square-root power-to-pressure mapping, pressure-range perturbation and nearest-frequency versus interpolation-style mapping.

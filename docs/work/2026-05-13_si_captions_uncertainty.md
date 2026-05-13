# SI, Figure Captions and Uncertainty Diagnostics

Date: 2026-05-13

## What Was Done

- Updated `manuscript/supplementary_information_draft_v0.md` to SI draft v1.
- Rewrote `manuscript/figure_captions_v0.md` as submission-style main and supplementary figure captions.
- Added `scripts/summarize_uncertainty_coverage.py`.
- Generated:
  - `results/literature/uncertainty_coverage.md`
  - `results/literature/uncertainty_coverage.csv`
  - `results/literature/kanthale/kanthale_uncertainty_band_coverage.csv`
  - `results/literature/rsc_2025/correlation_proxy_envelope.csv`

## Main Results

- Kanthale nuisance-prior q10-q90 inclusion:
  - global normalized H2O2: 8/22.
  - global normalized SL: 7/22.
  - within-frequency H2O2: 22/22.
  - within-frequency SL: 20/22.
- Kanthale one-point calibrated raw-band inclusion:
  - H2O2: 15/22.
  - SL: 15/22.
- RSC 2025 SCL proxy-envelope inclusion:
  - Pearson r: 3/4 SCL-involving pairs.
  - Spearman rho: 4/4 SCL-involving pairs.
- Juretic ordering consistency:
  - batch > flow in 4/4 matched energy-density bins.
  - lower-flow / longer-residence OH/TA ordering in 24/24 same-amplitude flow pairs.

## Interpretation

These diagnostics are not calibrated prediction-interval coverage. They should be reported as:

- nuisance-prior band inclusion;
- SCL proxy-envelope inclusion;
- ordering consistency.

The SI explicitly warns against describing these diagnostics as calibrated uncertainty coverage because the literature checks do not provide calibrated pressure, nuclei, optical or chemical uncertainty models.

## Verification

- `conda run -n SNN python scripts/summarize_uncertainty_coverage.py`
- `python -m py_compile scripts/summarize_uncertainty_coverage.py`
- Checked all S1-S12 supplementary figure file paths exist in `figures/draft/`.
- `conda run -n SNN python scripts/reproduce_all.py --config configs/reproduce_all.yaml`: ok=35, including the new `literature_uncertainty_coverage` step.

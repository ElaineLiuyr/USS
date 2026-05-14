# Claim Checklist

Purpose: keep the manuscript aligned with the LABP v2.0 positioning and avoid overclaiming.

Latest audit: `docs/submission_claim_audit.md`.

## Required Positioning

- The model is a physics-constrained latent closure, not a generic ML predictor.
- Literature data are not used for training or model selection.
- SCL is treated as an external correlation-only diagnostic in the first manuscript.
- `n_theta` is an interpretable latent closure, not a uniquely recovered true bubble population.
- The current chemistry layer is low-fidelity unless explicitly described as reduced-chemistry sensitivity or residual correction.
- Random-split, grouped-holdout, latent MAE and integrated-head metrics apply to simulated prior-world ensembles only.
- Literature comparisons are qualitative consistency checks, not setting-level experimental validation.

## Phrases to Avoid

- "We are the first to consider active bubble populations."
- "The model recovers the true bubble population."
- "The model predicts absolute sonochemical yields without calibration."
- "SCL is quantitatively predicted."
- "The chemistry module validates OH/H2O2 yields" or any phrase implying calibrated detailed chemistry.
- "Integrated-head 0.017 logMAE demonstrates experimental prediction accuracy."
- "External validation against literature data" unless it is explicitly qualified as qualitative model checking.

## Preferred Phrases

- "Existing studies estimate active bubble numbers or directly predict sonochemical observables, whereas this work introduces a state-resolved latent active bubble population as a physically constrained intermediate closure."
- "The inferred population is a physically constrained closure consistent with single-bubble chemo-dynamics, shielding and multi-observable constraints."
- "Literature measurements are reserved for external model checking of trends, correlations and orderings."
- "SCL is used as a correlation-only external diagnostic because absolute SCL intensity depends on luminol chemistry, optical acquisition and interfacial enrichment."
- "The integrated-head prototype is an internal oracle-head consistency test over simulated prior worlds."
- "Grouped block splits expose out-of-prior fragility, especially reactor-type extrapolation."

## Current Evidence Boundaries

| Topic | Current status | Allowed claim |
|---|---|---|
| Single-bubble phase maps | 100k low-fidelity dataset and multi-frequency maps complete | Low-fidelity single-bubble maps define physically motivated activity states |
| Surrogate | MLP, Fourier MLP and MoE baselines trained | MoE is a usable reduced-order surrogate for low-fidelity outputs |
| LABP closure | v1 and radius-binned closure trained on virtual worlds | LABP learns an amortized reduced-order closure over simulated prior worlds |
| Integrated-head prototype | complete | Internal oracle-head consistency test only; do not present as experimental performance |
| Grouped holdouts | leave-frequency, leave-reactor and leave-nuclei complete | Reactor extrapolation is the current limiting case; random split is optimistic interpolation |
| Single scalar ablation | complete | A single scalar activity head loses multi-observable structure in the simulated prior-world test |
| Shielding and fixed distribution | complete | These modules affect high-pressure response and radius-frequency response |
| Literature checks | Kanthale, Zhu et al. 2025 and Juretic v1 complete | External checks support trend/correlation/order plausibility, not absolute prediction |
| Reduced-chemistry sensitivity | completed as stress test | Use only as mechanism-sensitivity evidence; do not present as calibrated absolute chemistry |

## Pre-submission Checks

- Abstract states "simulation-trained" and "literature-checked", not "literature-fitted".
- Introduction distinguishes LABP from active bubble number and CatBoost/Pi-groups studies.
- Methods explicitly says the horn field is idealized.
- Results separate internal simulated-prior validation from qualitative external literature checks.
- Limitations state that true bubble population recovery is not claimed.
- Abstract reports block-split weakness alongside random-split performance.
- Integrated-head 0.017 logMAE is not used as a headline predictor-performance claim.

# Submission Claim Audit

Date: 2026-05-12

Scope:

- `manuscript/labp_manuscript_draft_v0.md`
- `manuscript/figure_captions_v0.md`
- `manuscript/methods_equations_v0.md`
- `manuscript/supplementary_information_draft_v0.md`
- training and validation scripts under `scripts/`
- model configs under `configs/`

## Summary

The current draft is aligned with the intended LABP positioning: a simulation-trained, physics-constrained reduced-order closure checked against external literature trends, correlations and orderings. The audit found no claim that literature data are used for training, no claim that SCL is a fitted quantitative output, and no claim that the true experimental bubble population is uniquely recovered.

During the audit, several potentially over-strong phrases were softened:

- `recover Juretic ... orderings` -> `match Juretic ... orderings`
- `recover the simulated latent decomposition` -> `match the simulated latent decomposition`
- `recovering the latent decomposition` -> `predicting the simulated latent decomposition`

Remaining `recover` occurrences are either explicit negations of true-population recovery or quoted examples of phrases to avoid.

## Checklist

| Check | Status | Evidence | Action |
|---|---|---|---|
| Direct-ML overclaim avoided | Pass | Manuscript frames direct MLP/tree models as predictive baselines without latent decomposition; `results/ablations/summary.md` has the claim-evidence row. | No change needed |
| Literature data excluded from training | Pass | Training configs use simulated `Y_SL`, `Y_OH`, `Y_H2O2`, `Y_KI`; only `scripts/run_literature_model_checks.py` reads `data/literature/*`; `configs/base.yaml` sets `literature_used_for_training: false`. | No change needed |
| SCL remains correlation-only | Pass | LABP closure configs target only `Y_SL`, `Y_OH`, `Y_H2O2`, `Y_KI`; `configs/labp.yaml` lists SCL under `correlation_checks`; `src/observables/scl_check.py` states that SCL is not calibrated or fitted. | No change needed |
| True bubble population recovery not claimed | Pass | The manuscript says the latent population is a constrained closure and not the uniquely recovered true bubble population. Risky unqualified uses of `recover` were replaced. | Completed |
| Absolute yield prediction not overclaimed | Pass | External checks are described as normalized trends, orderings and correlation checks; figure captions state that literature data are insufficient for uncalibrated absolute-yield prediction. | No change needed |
| Reduced-chemistry sensitivity not claimed as validation | Pass | The manuscript now reports residual-correction performance and large log-space shifts, and explicitly treats the reduced chemistry path as a mechanism-sensitivity stress test rather than OH/H2O2 head validation. | Keep this boundary in Abstract, Discussion and figure captions |
| External mapping/proxy rules explicit | Pass | Kanthale power-pressure mapping, one-point calibration rule, RSC summary-statistic status and all predefined SCL proxy sensitivities are documented in `external_check_mapping_audit_v1.*`. | Keep RSC wording as summary-statistic check, not 114-setting validation |
| Uncertainty-band source is explicit | Caution | Virtual-world outputs include nuisance-prior spreads and literature checks use model quantiles, but formal nuisance marginalization and uncertainty coverage remain pending. | Do not claim calibrated uncertainty coverage; keep `results/literature/uncertainty_coverage.md` as future work |

## Remaining Claim Boundaries

- Use "consistent with", "checked against", "trend/order/correlation model checking" for literature comparisons.
- For Kanthale, always mention that reported power is mapped to a virtual pressure grid and that one-point calibration is raw-scale diagnostic only.
- For RSC 2025, call the comparison a summary-statistic correlation check unless full setting-level data are available; report SCL proxy sensitivity rather than a single post-hoc proxy.
- Do not write "absolute prediction", "true bubble population recovery", or "quantitative SCL prediction".
- Treat threshold and energy constraints as idealized virtual-world diagnostics, not calibrated reactor laws.
- Keep reduced-chemistry sensitivity as mechanism sensitivity only. The current residual-correction model has large clipped log-space errors and should not be described as calibrated chemistry or as validation of the OH/H2O2 heads.
- If uncertainty bands are discussed, describe them as virtual-world/nuisance-prior spread, not statistical coverage of experimental measurements.

## Files Checked for Training Separation

- `configs/labp_closure_v1.yaml`
- `configs/labp_closure_v1_radius.yaml`
- `configs/labp_closure_v1_no_states.yaml`
- `configs/labp_closure_v1_single_scalar.yaml`
- `scripts/prepare_labp_closure_smoke_data.py`
- `scripts/train_labp_closure_smoke.py`
- `scripts/run_literature_model_checks.py`

Only the literature model-checking script reads `data/literature/*`.

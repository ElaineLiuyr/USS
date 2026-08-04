# Full-length research article submission checklist

## Required author actions

- Confirm that both Hebei Medical University affiliations are written exactly as required by the institution.
- Supply the corresponding author's full postal address and phone number in the submission system.
- Confirm the CRediT roles for all four authors and whether an acknowledgements section is needed.
- Reconfirm the completed funding statement before submission.
- Archive the exact submitted code, configurations, frozen checkpoints and generated data in a versioned repository with a persistent DOI; add the DOI to the data-and-code statement.
- Check every author name, funding identifier and reference DOI against the submission system.

## Files prepared in this workspace

- Main manuscript: `manuscript_short.tex`
- Supplementary Information: `supplementary_information.tex`
- Combined review PDF: `manuscript_short_with_supplement.pdf`
- Highlights: `highlights.txt`
- Separate editable captions: `figure_captions.txt`
- Cover letter: `cover_letter.tex` / `cover_letter.pdf`
- Main figure suite: `figures/Fig1_cropped.png`, `figures/Fig2_dimensionless_proxy_audit`, `figures/Fig3_statefree_target_landscape`, `figures/Fig4_statefree_prediction_agreement`, `figures/Fig5_statefree_architectural_control` and `figures/Fig6_statefree_radius_contributions`
- Supplementary figure: `figures/FigS_response_proxy_distributions.pdf`
- Figure provenance and derived statistics: `../results/figures/statefree_manuscript_suite/`
- Claim--evidence ledger: `../results/claim_evidence_reconciliation/audit.md` (16/16 pass)
- Optional only: the journal encourages, but does not require, a graphical abstract.

## Positioning that should remain consistent

- Article type: full-length research article; evidence type: purely computational.
- Central contribution: non-equivalent signals are modeled as signal-specific response-kernel projections of a shared latent active-bubble population.
- Mathematical structure: the LABP formulation separates one shared population term from observable-specific response kernels.
- Computational realization: the compact 12-cell LABP model; the direct network is the parameter-matched comparator.
- The 12 cells are computational integration coordinates, not an identified physical radius distribution.
- Submission-primary protocol: five condition-grouped splits; observable-only loss and validation-observable checkpoint selection; no generator factor labels or auxiliary factor losses.
- Primary result: compact LABP model MAE $0.893\pm0.135$, direct-network MAE $1.010\pm0.116$, paired direct-minus-compact-model $+0.117$ (95% split-resampling interval 0.071--0.173; 5/5 wins).
- Report the two predictive paths as the compact LABP model and direct network; do not equate the compact implementation with the complete LABP framework.
- Historical P1, state-recovery, B1/B2/B4 and literature-check numbers are superseded and must not be restored to the current submission.
- Paired intervals use 20000 split-resampling bootstrap draws with random seed 20260716 and are descriptive stability summaries over five simulation splits.
- Input scope: both operating descriptors $\xi$ and generator nuisance coordinates $u$ are supplied; the model does not estimate $u$ or ingest measured proxy signals.
- Literature evidence: qualitative trend, correlation and ordering compatibility only.
- The frozen single-bubble checkpoint is selected by a configuration key named `balanced`, but its authoritative `loss=mse` branch is unweighted standardized-log regression; retain this wording in the manuscript and SI.
- Unsupported claims to avoid: independent validation of population additivity, experimental population inversion, explanation of measured dosimetry signals, calibrated yields, recovery of unknown nuisance quantities, physical state identification, or a validated new sonochemical mechanism.

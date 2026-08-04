# 2026-05-14 Figure readability submission v2

## What was done

- Added `scripts/plot_submission_readability_figures.py`.
- Generated submission-readability main figures:
  - `figures/draft/Fig2_phase_maps_submission_v2.png`
  - `figures/draft/Fig3_state_partition_submission_v2.png`
  - `figures/draft/Fig6_internal_validation_submission_v2.png`
  - `figures/draft/Fig7_external_literature_checks_submission_v2.png`
- Generated split supplementary figures:
  - `figures/draft/FigS_mechanism_ablation_submission_v2.png`
  - `figures/draft/FigS_rsc_scl_proxy_sensitivity_submission_v2.png`
- Updated `manuscript/elsarticle/labp_manuscript.tex` to use the v2 main figures.
- Updated `manuscript/figure_captions_v0.md`, `manuscript/labp_manuscript_draft_v0.md`, `manuscript/supplementary_information_draft_v0.md` and `configs/reproduce_all.yaml`.

## Rationale

- Fig. 2 was reduced from four feature columns to three main columns (`Tmax`, OH proxy and SL proxy) to improve print readability. H2O2 proxy maps remain in the full phase-map and reduced-chemistry sensitivity outputs.
- Fig. 6 was split so the main figure focuses on baselines, scalar bottlenecks and grouped holdouts. Mechanism ablations are moved to a supplementary figure.
- Fig. 7 was split so the main figure focuses on Kanthale mapping sensitivity, Juretic residence ordering and Zhu et al. correlation matrices. SCL proxy sensitivity is moved to a supplementary figure.
- The integrated-head oracle-consistency result is no longer shown as a prominent main-panel performance bar.

## Remaining related items

- LaTeX manuscript compiled after the figure switch.
- Local review release artifact was regenerated after the figure switch.
- Local clean-clone artifact-mode `reproduce_all --check-only` passed from commit `2faaf10` with all 17 steps.
- If final page count becomes too high, consider moving one additional external-check panel to supplementary material.

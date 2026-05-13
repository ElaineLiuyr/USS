# Reproduce All Artifact Run

- Run name: `reproduce_all_artifact_v1`.
- Mode: `artifact`.
- Started UTC: `2026-05-13T03:22:55+00:00`.
- Finished UTC: `2026-05-13T03:23:43+00:00`.
- Python: `/home/worker1/.conda/envs/SNN/bin/python`.
- Git commit: `b9c4e31`.
- Git dirty at start: `True`.
- Status counts: ok=35.

## Step Status

| Step | Status | Elapsed s | Notes |
|---|---:|---:|---|
| `fig1_framework` | ok | 0.860 |  |
| `corrected_phase_maps` | ok | 7.368 |  |
| `fig4_latent_population` | ok | 2.664 |  |
| `fig5_observable_decomposition` | ok | 3.351 |  |
| `fig6_internal_validation` | ok | 2.124 |  |
| `fig7_literature_checks` | ok | 3.429 |  |
| `literature_uncertainty_coverage` | ok | 0.401 |  |
| `ablation_summary_tables` | ok | 0.395 |  |
| `labp_v1_v2_comparison` | ok | 2.515 |  |
| `oh_flow_rtd_head_check` | ok | 1.742 |  |
| `shielding_sanity` | ok | 1.611 |  |
| `attenuation_sensitivity` | ok | 1.870 |  |
| `spatial_smoothness` | ok | 18.789 |  |

## Failed Or Missing

No failed or missing artifacts.

## Scope

This script refreshes lightweight figures, diagnostics, and summary tables. Expensive simulations and model training are treated as frozen inputs and checked as prerequisites.

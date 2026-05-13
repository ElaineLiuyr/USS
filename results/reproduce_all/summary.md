# Reproduce All Artifact Run

- Run name: `reproduce_all_artifact_v1`.
- Mode: `artifact`.
- Started UTC: `2026-05-13T07:38:34+00:00`.
- Finished UTC: `2026-05-13T07:39:22+00:00`.
- Python: `/home/worker1/.conda/envs/SNN/bin/python`.
- Git commit: `44c08c0`.
- Git dirty at start: `True`.
- Status counts: ok=36.

## Step Status

| Step | Status | Elapsed s | Notes |
|---|---:|---:|---|
| `fig1_framework` | ok | 1.017 |  |
| `corrected_phase_maps` | ok | 7.591 |  |
| `fig4_latent_population` | ok | 2.701 |  |
| `fig5_observable_decomposition` | ok | 3.489 |  |
| `fig6_internal_validation` | ok | 2.099 |  |
| `fig7_literature_checks` | ok | 3.362 |  |
| `literature_uncertainty_coverage` | ok | 0.385 |  |
| `external_mapping_audit` | ok | 0.418 |  |
| `ablation_summary_tables` | ok | 0.395 |  |
| `labp_v1_v2_comparison` | ok | 2.668 |  |
| `oh_flow_rtd_head_check` | ok | 1.749 |  |
| `shielding_sanity` | ok | 1.662 |  |
| `attenuation_sensitivity` | ok | 1.857 |  |
| `spatial_smoothness` | ok | 18.446 |  |

## Failed Or Missing

No failed or missing artifacts.

## Scope

This script refreshes lightweight figures, diagnostics, and summary tables. Expensive simulations and model training are treated as frozen inputs and checked as prerequisites.

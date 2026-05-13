# Reproduce All Artifact Run

- Run name: `reproduce_all_artifact_v1`.
- Mode: `artifact`.
- Started UTC: `2026-05-13T08:53:21+00:00`.
- Finished UTC: `2026-05-13T08:54:08+00:00`.
- Python: `/home/worker1/.conda/envs/SNN/bin/python`.
- Git commit: `41f0e11`.
- Git dirty at start: `True`.
- Status counts: ok=39.

## Step Status

| Step | Status | Elapsed s | Notes |
|---|---:|---:|---|
| `fig1_framework` | ok | 0.955 |  |
| `corrected_phase_maps` | ok | 7.417 |  |
| `fig4_latent_population` | ok | 2.631 |  |
| `fig5_observable_decomposition` | ok | 3.406 |  |
| `fig6_internal_validation` | ok | 2.205 |  |
| `fig7_literature_checks` | ok | 3.406 |  |
| `literature_uncertainty_coverage` | ok | 0.401 |  |
| `external_mapping_audit` | ok | 0.393 |  |
| `ablation_summary_tables` | ok | 0.388 |  |
| `labp_v1_v2_comparison` | ok | 2.571 |  |
| `oh_flow_rtd_head_check` | ok | 1.738 |  |
| `shielding_sanity` | ok | 1.582 |  |
| `attenuation_sensitivity` | ok | 1.816 |  |
| `spatial_smoothness` | ok | 18.105 |  |

## Failed Or Missing

No failed or missing artifacts.

## Scope

This script refreshes lightweight figures, diagnostics, and summary tables. Expensive simulations and model training are treated as frozen inputs and checked as prerequisites.

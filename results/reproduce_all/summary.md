# Reproduce All Artifact Run

- Run name: `reproduce_all_artifact_v1`.
- Mode: `artifact`.
- Started UTC: `2026-05-12T11:44:31+00:00`.
- Finished UTC: `2026-05-12T11:45:16+00:00`.
- Python: `/home/worker1/.conda/envs/SNN/bin/python`.
- Git commit: `aab502a`.
- Git dirty at start: `True`.
- Status counts: ok=32.

## Step Status

| Step | Status | Elapsed s | Notes |
|---|---:|---:|---|
| `fig1_framework` | ok | 0.963 |  |
| `corrected_phase_maps` | ok | 7.431 |  |
| `fig4_latent_population` | ok | 1.233 |  |
| `fig5_observable_decomposition` | ok | 3.382 |  |
| `fig6_internal_validation` | ok | 2.124 |  |
| `fig7_literature_checks` | ok | 3.351 |  |
| `ablation_summary_tables` | ok | 0.379 |  |
| `labp_v1_v2_comparison` | ok | 2.483 |  |
| `oh_flow_rtd_head_check` | ok | 1.769 |  |
| `shielding_sanity` | ok | 1.578 |  |
| `attenuation_sensitivity` | ok | 1.861 |  |
| `spatial_smoothness` | ok | 18.357 |  |

## Failed Or Missing

No failed or missing artifacts.

## Scope

This script refreshes lightweight figures, diagnostics, and summary tables. Expensive simulations and model training are treated as frozen inputs and checked as prerequisites.

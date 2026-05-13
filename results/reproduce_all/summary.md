# Reproduce All Artifact Run

- Run name: `reproduce_all_artifact_v1`.
- Mode: `artifact`.
- Started UTC: `2026-05-13T02:16:01+00:00`.
- Finished UTC: `2026-05-13T02:16:47+00:00`.
- Python: `/home/worker1/.conda/envs/SNN/bin/python`.
- Git commit: `64da5c1`.
- Git dirty at start: `True`.
- Status counts: ok=33.

## Step Status

| Step | Status | Elapsed s | Notes |
|---|---:|---:|---|
| `fig1_framework` | ok | 0.949 |  |
| `corrected_phase_maps` | ok | 7.557 |  |
| `fig4_latent_population` | ok | 2.625 |  |
| `fig5_observable_decomposition` | ok | 3.358 |  |
| `fig6_internal_validation` | ok | 2.137 |  |
| `fig7_literature_checks` | ok | 3.352 |  |
| `ablation_summary_tables` | ok | 0.396 |  |
| `labp_v1_v2_comparison` | ok | 2.503 |  |
| `oh_flow_rtd_head_check` | ok | 1.722 |  |
| `shielding_sanity` | ok | 1.577 |  |
| `attenuation_sensitivity` | ok | 1.824 |  |
| `spatial_smoothness` | ok | 18.064 |  |

## Failed Or Missing

No failed or missing artifacts.

## Scope

This script refreshes lightweight figures, diagnostics, and summary tables. Expensive simulations and model training are treated as frozen inputs and checked as prerequisites.

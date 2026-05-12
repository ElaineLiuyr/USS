# Reproduce All Artifact Run

- Run name: `reproduce_all_artifact_v1`.
- Mode: `artifact`.
- Started UTC: `2026-05-12T11:47:26+00:00`.
- Finished UTC: `2026-05-12T11:48:10+00:00`.
- Python: `/home/worker1/.conda/envs/SNN/bin/python`.
- Git commit: `2a8786a`.
- Git dirty at start: `True`.
- Status counts: ok=32.

## Step Status

| Step | Status | Elapsed s | Notes |
|---|---:|---:|---|
| `fig1_framework` | ok | 0.884 |  |
| `corrected_phase_maps` | ok | 7.323 |  |
| `fig4_latent_population` | ok | 1.241 |  |
| `fig5_observable_decomposition` | ok | 3.354 |  |
| `fig6_internal_validation` | ok | 2.097 |  |
| `fig7_literature_checks` | ok | 3.375 |  |
| `ablation_summary_tables` | ok | 0.382 |  |
| `labp_v1_v2_comparison` | ok | 2.507 |  |
| `oh_flow_rtd_head_check` | ok | 1.715 |  |
| `shielding_sanity` | ok | 1.579 |  |
| `attenuation_sensitivity` | ok | 1.875 |  |
| `spatial_smoothness` | ok | 18.286 |  |

## Failed Or Missing

No failed or missing artifacts.

## Scope

This script refreshes lightweight figures, diagnostics, and summary tables. Expensive simulations and model training are treated as frozen inputs and checked as prerequisites.

# Reproduce All Artifact Run

- Run name: `reproduce_all_artifact_v1`.
- Mode: `artifact`.
- Started UTC: `2026-05-13T09:21:03+00:00`.
- Finished UTC: `2026-05-13T09:21:54+00:00`.
- Python: `/home/worker1/.conda/envs/SNN/bin/python`.
- Git commit: `c720d18`.
- Git dirty at start: `True`.
- Status counts: ok=40.

## Step Status

| Step | Status | Elapsed s | Notes |
|---|---:|---:|---|
| `fig1_framework` | ok | 0.943 |  |
| `corrected_phase_maps` | ok | 7.707 |  |
| `fig4_latent_population` | ok | 2.710 |  |
| `fig5_observable_decomposition` | ok | 3.366 |  |
| `fig6_internal_validation` | ok | 2.256 |  |
| `fig7_literature_checks` | ok | 3.376 |  |
| `literature_uncertainty_coverage` | ok | 0.447 |  |
| `external_mapping_audit` | ok | 0.418 |  |
| `kanthale_mapping_sensitivity` | ok | 3.650 |  |
| `ablation_summary_tables` | ok | 0.388 |  |
| `labp_v1_v2_comparison` | ok | 2.629 |  |
| `oh_flow_rtd_head_check` | ok | 1.726 |  |
| `shielding_sanity` | ok | 1.668 |  |
| `attenuation_sensitivity` | ok | 1.853 |  |
| `spatial_smoothness` | ok | 18.260 |  |

## Failed Or Missing

No failed or missing artifacts.

## Scope

This script refreshes lightweight figures, diagnostics, and summary tables. Expensive simulations and model training are treated as frozen inputs and checked as prerequisites.

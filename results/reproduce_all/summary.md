# Reproduce All Artifact Run

- Run name: `reproduce_all_artifact_v1`.
- Mode: `artifact`.
- Started UTC: `2026-05-13T09:41:59+00:00`.
- Finished UTC: `2026-05-13T09:42:55+00:00`.
- Python: `/home/worker1/.conda/envs/SNN/bin/python`.
- Git commit: `d327093`.
- Git dirty at start: `True`.
- Status counts: ok=41.

## Step Status

| Step | Status | Elapsed s | Notes |
|---|---:|---:|---|
| `fig1_framework` | ok | 0.963 |  |
| `corrected_phase_maps` | ok | 7.382 |  |
| `fig4_latent_population` | ok | 2.690 |  |
| `fig5_observable_decomposition` | ok | 3.353 |  |
| `fig6_internal_validation` | ok | 2.282 |  |
| `fig7_literature_checks` | ok | 3.439 |  |
| `literature_uncertainty_coverage` | ok | 0.394 |  |
| `external_mapping_audit` | ok | 0.437 |  |
| `kanthale_mapping_sensitivity` | ok | 3.682 |  |
| `s4_merge_sensitivity` | ok | 4.504 |  |
| `ablation_summary_tables` | ok | 0.373 |  |
| `labp_v1_v2_comparison` | ok | 2.490 |  |
| `oh_flow_rtd_head_check` | ok | 1.755 |  |
| `shielding_sanity` | ok | 1.589 |  |
| `attenuation_sensitivity` | ok | 1.843 |  |
| `spatial_smoothness` | ok | 18.356 |  |

## Failed Or Missing

No failed or missing artifacts.

## Scope

This script refreshes lightweight figures, diagnostics, and summary tables. Expensive simulations and model training are treated as frozen inputs and checked as prerequisites.

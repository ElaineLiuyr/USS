# Reproduce All Artifact Run

- Run name: `reproduce_all_artifact_v1`.
- Mode: `artifact`.
- Started UTC: `2026-05-13T10:00:00+00:00`.
- Finished UTC: `2026-05-13T10:00:56+00:00`.
- Python: `/home/worker1/.conda/envs/SNN/bin/python`.
- Git commit: `cc89f34`.
- Git dirty at start: `True`.
- Status counts: ok=41.

## Step Status

| Step | Status | Elapsed s | Notes |
|---|---:|---:|---|
| `fig1_framework` | ok | 0.939 |  |
| `corrected_phase_maps` | ok | 7.724 |  |
| `fig4_latent_population` | ok | 2.699 |  |
| `fig5_observable_decomposition` | ok | 3.402 |  |
| `fig6_internal_validation` | ok | 2.299 |  |
| `fig7_literature_checks` | ok | 3.408 |  |
| `literature_uncertainty_coverage` | ok | 0.421 |  |
| `external_mapping_audit` | ok | 0.395 |  |
| `kanthale_mapping_sensitivity` | ok | 3.732 |  |
| `s4_merge_sensitivity` | ok | 4.444 |  |
| `ablation_summary_tables` | ok | 0.384 |  |
| `labp_v1_v2_comparison` | ok | 2.618 |  |
| `oh_flow_rtd_head_check` | ok | 1.753 |  |
| `shielding_sanity` | ok | 1.615 |  |
| `attenuation_sensitivity` | ok | 1.850 |  |
| `spatial_smoothness` | ok | 18.392 |  |

## Failed Or Missing

No failed or missing artifacts.

## Scope

This script refreshes lightweight figures, diagnostics, and summary tables. Expensive simulations and model training are treated as frozen inputs and checked as prerequisites.

# Reproduce All Artifact Run

- Run name: `reproduce_all_artifact_v1`.
- Mode: `check_only`.
- Started UTC: `2026-05-14T05:58:15+00:00`.
- Finished UTC: `2026-05-14T05:58:15+00:00`.
- Python: `/home/worker1/.conda/envs/SNN/bin/python`.
- Git commit: `db92380`.
- Git dirty at start: `True`.
- Status counts: ok=45.

## Step Status

| Step | Status | Elapsed s | Notes |
|---|---:|---:|---|
| `fig1_framework` | ok |  | check_only |
| `corrected_phase_maps` | ok |  | check_only |
| `cycle_convergence` | ok |  | check_only |
| `fig4_latent_population` | ok |  | check_only |
| `fig5_observable_decomposition` | ok |  | check_only |
| `fig6_internal_validation` | ok |  | check_only |
| `fig7_literature_checks` | ok |  | check_only |
| `submission_readability_figures` | ok |  | check_only |
| `literature_uncertainty_coverage` | ok |  | check_only |
| `external_mapping_audit` | ok |  | check_only |
| `kanthale_mapping_sensitivity` | ok |  | check_only |
| `s4_merge_sensitivity` | ok |  | check_only |
| `ablation_summary_tables` | ok |  | check_only |
| `labp_v1_v2_comparison` | ok |  | check_only |
| `oh_flow_rtd_head_check` | ok |  | check_only |
| `shielding_sanity` | ok |  | check_only |
| `attenuation_sensitivity` | ok |  | check_only |
| `spatial_smoothness` | ok |  | check_only |

## Failed Or Missing

No failed or missing artifacts.

## Scope

This script refreshes lightweight figures, diagnostics, and summary tables. Expensive simulations and model training are treated as frozen inputs and checked as prerequisites.

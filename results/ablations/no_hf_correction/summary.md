# No Reduced-Chemistry Correction Ablation Audit

This audit checks whether the planned no-HF-correction ablation can be run with the current v1 artifacts.

## Status

| status                    |   high_fidelity_artifact_count | can_measure_oh_h2o2_optimum_shift   | conclusion                                                                                                |
|:--------------------------|-------------------------------:|:------------------------------------|:----------------------------------------------------------------------------------------------------------|
| ready_for_paired_ablation |                              4 | True                                | Residual-correction artifacts were found; a paired low-vs-corrected optimum-shift ablation should be run. |

## Artifact Scan

- `configs/residual_correction_v0.yaml`
- `models/residual_correction/residual_correction_v0.joblib`
- `results/labp/v1_v2_comparison/residual_correction_shift_summary.csv`
- `src/models/residual_correction.py`

## Interpretation

- The current v1 internal validation chain is based on the low-fidelity Keller-Miksis/thermal-proxy dataset and the trained surrogate.
- Because no trained reduced-chemistry residual correction has been implemented yet, OH/H2O2 optimum shift from removing that correction cannot be measured as a paired ablation.
- This item should be reported as a v1 limitation or moved to the reduced-chemistry sensitivity work package before manuscript claims are made about residual-correction effects.

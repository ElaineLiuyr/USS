# No High-Fidelity Correction Ablation Audit

This audit checks whether the planned no-HF-correction ablation can be run with the current v1 artifacts.

## Status

| status               |   high_fidelity_artifact_count | can_measure_oh_h2o2_optimum_shift   | conclusion                                                                                                                                                                             |
|:---------------------|-------------------------------:|:------------------------------------|:---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| not_applicable_in_v1 |                              0 | False                               | No trained high-fidelity residual-correction model exists in v1. High-fidelity target data may exist, but a no-HF correction ablation requires a paired corrected surrogate/phase map. |

## Artifact Scan

No paired high-fidelity correction artifacts found.

## Interpretation

- The current v1 internal validation chain is based on the low-fidelity Keller-Miksis/thermal-proxy dataset and the trained surrogate.
- Because no trained high-fidelity chemistry residual correction has been implemented yet, OH/H2O2 optimum shift from removing that correction cannot be measured as a paired ablation.
- This item should be reported as a v1 limitation or moved to the high-fidelity chemistry work package before manuscript claims are made about high-fidelity correction effects.

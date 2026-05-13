# Supplementary Internal Validation and Sensitivity Tables v1

These tables collect the internal validation, ablation and sensitivity evidence supporting Figure 6. They are intended for Supplementary Information rather than main-text placement.

## Table S1. Claim-Evidence Summary

| claim                                                                                         | evidence                                                                                                                                                                                                                                                    | status                                              |
|:----------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:----------------------------------------------------|
| LABP predicts observables while retaining latent decomposition                                | LABP test log10 MAE 0.634; radius-binned LABP test log10 MAE 0.533; radius-state MAE 0.00149.                                                                                                                                                               | supports manuscript claim                           |
| Direct prediction alone is not a mechanism                                                    | Direct MLP test log10 MAE 0.648; Tree/Pi test log10 MAE 0.707; both lack latent decomposition.                                                                                                                                                              | supports framing against direct ML                  |
| One universal activity scalar is insufficient                                                 | Single-scalar test log10 MAE 1.381; correlation distance 0.938.                                                                                                                                                                                             | key support for central hypothesis                  |
| A representative single bubble cannot replace population integration                          | Representative single-bubble test log10 MAE 3.660.                                                                                                                                                                                                          | supports population integration                     |
| Shielding changes high-drive/high-density response                                            | No-shielding mean paired log10 MAE 1.178; high-attenuation/high-pressure median shifts SL/OH/H2O2/KI = 0.295/0.262/0.258/0.244.                                                                                                                             | supports shielding mechanism                        |
| Dynamic radius redistribution is mechanism-bearing                                            | Fixed-distribution mean paired log10 MAE 0.711; median radius-frequency slope changes from -0.519 to 0.010; radius-state MAE 0.0177.                                                                                                                        | supports dynamic population prior                   |
| Energy budget primarily controls magnitude in v1                                              | Budget-active fraction 0.192; no-energy active median shifts SL/OH/H2O2/KI = 0.623/0.623/0.549/0.054; state-fraction MAE ~0.                                                                                                                                | supports energy-budget caveat                       |
| Threshold gate controls latent strong-state composition                                       | Threshold-active fraction 0.990; active median shifts SL/OH/H2O2/KI = -0.449/-0.102/-0.022/-0.004; state-fraction MAE 0.049.                                                                                                                                | supports threshold constraint                       |
| Observable-state interpretation is stable to head-weight perturbations                        | Dominant-state match fractions SL/OH/H2O2/KI = 1.000/1.000/0.941/0.953; median correlation distance 0.018.                                                                                                                                                  | supports sensitivity claim                          |
| Freely learned state labels are not automatically interpretable                               | Free five-component NMF reconstructs scaled log observables with median RMSE 0.0006, but median component-physics cosine is 0.621, state-weight MAE after matching is 0.237, ARI vs physics-dominant states is 0.036, and pairwise free-label ARI is 0.378. | supports physics-defined state prior                |
| Residence/RTD information is required for Juretic flow OH ordering                            | Same-amplitude Juretic Fig. 6 pairs: 24; RTD strict ordering accuracy 1.000; no-RTD strict accuracy 0.000 (tie-aware 0.500); Spearman amplitude-only vs OH 0.218 versus residence proxy 0.916.                                                              | supports RTD/proxy flow head                        |
| Reduced-chemistry residual correction can shift single-bubble optima                          | Residual-correction artifact count 4; status ready_for_paired_ablation. Low-vs-corrected phase-map peaks changed in 0.800 of frequency groups for OH and 0.800 for H2O2; median absolute pressure shift is 0.167/0.167 MPa.                                 | supports reduced-chemistry sensitivity work package |
| Current evidence is simulation-trained and literature-checked, not a true-population recovery | Virtual-world ablations are controlled paired diagnostics; literature data are held out for external model checks.                                                                                                                                          | required limitation                                 |

## Table S2. Internal Validation Summary

| category             | entry              | primary_metric                   |   primary_value | secondary_metric                        | secondary_value                   | source                                                   |
|:---------------------|:-------------------|:---------------------------------|----------------:|:----------------------------------------|:----------------------------------|:---------------------------------------------------------|
| predictive baseline  | LABP               | test observable log10 MAE        |        0.634493 | correlation distance                    | 0.0937822521014083                | results/labp/labp_closure_v1                             |
| predictive baseline  | LABP + R bins      | test observable log10 MAE        |        0.533249 | correlation distance                    | 0.1485099920479691                | results/labp/labp_closure_v1_radius                      |
| predictive baseline  | Direct MLP         | test observable log10 MAE        |        0.648025 | correlation distance                    | 0.1010802480838194                | results/ablations/no_states/labp_closure_v1              |
| predictive baseline  | Tree/Pi            | test observable log10 MAE        |        0.70735  | correlation distance                    | 0.1300729752242022                | results/baselines/catboost_pi/hgb_pi_like                |
| predictive baseline  | Single scalar      | test observable log10 MAE        |        1.38081  | correlation distance                    | 0.9381542260031724                | results/ablations/single_scalar_activity/labp_closure_v1 |
| predictive baseline  | Single bubble      | test observable log10 MAE        |        3.66001  | correlation distance                    | 0.0965501264115099                | data/single_bubble/dataset_v1_100k_low_fidelity.csv      |
| mechanism ablation   | No shielding       | mean paired observable log10 MAE |        1.17833  | state / radius-state fraction MAE       | 0.02488 / 0.002394                | results/ablations/mechanism_v1                           |
| mechanism ablation   | Fixed distribution | mean paired observable log10 MAE |        0.711251 | state / radius-state fraction MAE       | 0.07015 / 0.01767                 | results/ablations/mechanism_v1                           |
| mechanism ablation   | No energy cap      | budget-active fraction           |        0.191667 | active median log10 shift SL/OH/H2O2/KI | 0.623 / 0.623 / 0.549 / 0.054     | results/ablations/no_energy                              |
| mechanism constraint | Threshold gate     | threshold-active fraction        |        0.990278 | active median log10 shift SL/OH/H2O2/KI | -0.449 / -0.102 / -0.022 / -0.004 | results/ablations/threshold_constraint                   |

## Table S3. Observable-Head Dominant-State Stability

| observable   |   scenarios |   dominant_match_fraction | dominant_states_seen                    |
|:-------------|------------:|--------------------------:|:----------------------------------------|
| SL           |         512 |                  1        | s3_sl_active                            |
| OH           |         512 |                  1        | s2_radical_producing                    |
| H2O2         |         512 |                  0.941406 | s1_interfacial_ros;s2_radical_producing |
| KI           |         512 |                  0.953125 | s1_interfacial_ros;s2_radical_producing |

## Table S4. Observable-Head Correlation Sensitivity

|   scenarios |   median_corr_frobenius_distance |   p90_corr_frobenius_distance |   max_corr_frobenius_distance |   median_corr_mean_abs_error |   p90_corr_mean_abs_error |
|------------:|---------------------------------:|------------------------------:|------------------------------:|-----------------------------:|--------------------------:|
|         512 |                        0.0180861 |                     0.0501023 |                     0.0769008 |                   0.00306288 |                0.00798237 |

## Table S5. Observable-Head Magnitude Sensitivity

| observable   |   median_of_median_abs_log10_shift |   p90_of_median_abs_log10_shift |   median_of_p90_abs_log10_shift |
|:-------------|-----------------------------------:|--------------------------------:|--------------------------------:|
| SL           |                          0.122907  |                        0.247382 |                       0.123129  |
| OH           |                          0.0767216 |                        0.181188 |                       0.0868333 |
| H2O2         |                          0.0716386 |                        0.163774 |                       0.0929959 |
| KI           |                          0.0714287 |                        0.175309 |                       0.0844804 |

Notes: all sensitivity values are from simulated prior worlds. They are used to test qualitative robustness of the mechanism interpretation, not to fit observable-head weights.

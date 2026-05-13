# Integrated-Head LABP Prototype

This run trains a mechanistic-consistency prototype in which the neural network predicts only the discretized radius-state distribution. The four observables are computed during training from fixed radius-state observable-head coefficients. It therefore differs from the v1 joint amortized closure, which predicts observables and latent fractions in parallel.

## Split Metrics

| split   |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   state_fraction_mae_mean |   state_kl_mean |   radius_state_fraction_mae_mean |   radius_state_kl_mean |   observable_corr_distance |
|:--------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|----------------:|---------------------------------:|-----------------------:|---------------------------:|
| train   |   1512 |              0.01166 |               0.01935 |        1      |                  0.002901 |       0.0002767 |                        0.0005578 |               0.001262 |                  0.001275  |
| val     |    324 |              0.0169  |               0.03949 |        0.9999 |                  0.004558 |       0.0009915 |                        0.0007492 |               0.002741 |                  0.0008617 |
| test    |    324 |              0.01697 |               0.03859 |        0.9999 |                  0.00425  |       0.0007806 |                        0.0007313 |               0.002691 |                  0.0007188 |

## Test Observable Metrics

| split   | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:-------------|------------:|-------------:|-----------:|
| test    | Y_SL         |    0.03489  |      0.1085  |     0.9998 |
| test    | Y_OH         |    0.0132   |      0.01667 |     1      |
| test    | Y_H2O2       |    0.01179  |      0.01599 |     1      |
| test    | Y_KI         |    0.008019 |      0.0132  |     1      |

## Test State Metrics

| split   | state                 |   fraction_mae |   true_mean_fraction |   pred_mean_fraction |
|:--------|:----------------------|---------------:|---------------------:|---------------------:|
| test    | s0_low_activity       |      0.008274  |            0.6783    |            0.6798    |
| test    | s1_interfacial_ros    |      0.00431   |            0.1111    |            0.1115    |
| test    | s2_radical_producing  |      0.004014  |            0.1144    |            0.1143    |
| test    | s3_sl_active          |      0.004558  |            0.09525   |            0.09362   |
| test    | s4_over_hot_consuming |      9.596e-05 |            0.0009268 |            0.0008751 |

## Correlation Distance

| split   | method          |   observable_corr_distance |
|:--------|:----------------|---------------------------:|
| train   | integrated_head |                  0.001275  |
| val     | integrated_head |                  0.0008617 |
| test    | integrated_head |                  0.0007188 |

## Context Against Existing v1 Diagnostics

| model                                  | training_graph                                                      |   obs_log10_mae_mean |   state_fraction_mae_mean |   radius_state_fraction_mae_mean |   observable_corr_distance |
|:---------------------------------------|:--------------------------------------------------------------------|---------------------:|--------------------------:|---------------------------------:|---------------------------:|
| integrated_head_v1                     | predict radius-state fractions; compute observables via fixed heads |              0.01697 |                  0.00425  |                        0.0007313 |                  0.0007188 |
| joint_v1_radius_direct_observable_head | predict observables and radius-state fractions in parallel          |              0.5332  |                  0.007445 |                        0.001492  |                  0.1485    |
| joint_v1_posthoc_latent_recomputed     | post-hoc fixed-head substitution using joint model latents          |              0.1017  |                nan        |                      nan         |                  0.1239    |

## Interpretation

- The prototype is a stricter computational-graph check, not the highest-accuracy predictor.
- Any observable prediction reported here is forced to pass through the predicted radius-state population.
- Comparison with the joint v1 and post-hoc latent consistency audit separates predictive accuracy from mechanistic integration.

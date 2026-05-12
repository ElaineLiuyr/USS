# Internal Baseline Summary

This table packages the current direct-MLP baseline and adds a representative single-bubble baseline.
All rows use the LABP closure v1 split convention. The single-bubble baseline uses the Minnaert resonance radius and Pa_eff_max for each world, then fits one train-split log-scale intercept per observable.

| model                        |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |   corr_frobenius_distance |   corr_mean_abs_error | has_latent_decomposition   | notes                                                                                                    | source                                              |
|:-----------------------------|-------:|---------------------:|----------------------:|--------------:|--------------------------:|----------------------:|:---------------------------|:---------------------------------------------------------------------------------------------------------|:----------------------------------------------------|
| state_resolved_labp_v1       |    324 |             0.634493 |               1.32544 |      0.91317  |                 0.0937823 |             0.0169789 | True                       | Reference LABP model for baseline comparison.                                                            | results/labp/labp_closure_v1                        |
| radius_binned_labp_v1        |    324 |             0.533249 |               1.16341 |      0.93194  |                 0.14851   |             0.0276176 | True                       | Reference LABP model for baseline comparison.                                                            | results/labp/labp_closure_v1_radius                 |
| direct_mlp                   |    324 |             0.648025 |               1.19529 |      0.927373 |                 0.10108   |             0.0184594 | False                      | Packaged from no-states direct MLP ablation; predicts observables only.                                  | results/ablations/no_states/labp_closure_v1         |
| single_bubble_representative |    324 |             3.66001  |               5.29272 |     -0.326747 |                 0.0965501 |             0.0159613 | False                      | Minnaert-radius representative bubble at Pa_eff_max; one train-split log-scale intercept per observable. | data/single_bubble/dataset_v1_100k_low_fidelity.csv |

Interpretation:

- Direct MLP can match observable accuracy but has no latent decomposition.
- Representative single-bubble response is expected to be weak because it cannot represent nuisance-dependent population redistribution.

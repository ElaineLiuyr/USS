# Spatial Smoothness Constraint

## Purpose

This diagnostic implements the spatial smoothness constraint for the latent population density `N_theta(x) = int n_theta(x,R0)dR0`. The penalty is computed on log-transformed pointwise population density using finite-difference graph edges. It is intended as a regularization/diagnostic term rather than a hard smoothing operation on generated data.

## Default reactor weights

- Uniform: 0.1.
- Standing-wave: 1.
- Horn near-field: 0.25.

The horn weight is deliberately lower because the idealized horn near-field is expected to contain strong axial/radial gradients. Standing-wave worlds use a higher weight because their spatial density should vary more smoothly at the scale of the coarse reactor grid.

## Key results

- uniform: raw median 0.000, weighted median 0.000, edge count 23.
- standing_wave: raw median 0.033, weighted median 0.033, edge count 23.
- horn_near_field: raw median 0.278, weighted median 0.069, edge count 40.
- Constant-field sanity max weighted penalty: 0.000e+00.

## Reactor summary

| reactor_type    |   rows |   smoothness_weight |   raw_penalty_median |   raw_penalty_p90 |   weighted_penalty_median |   weighted_penalty_p90 |   log_value_range_median |   edge_count_median |   pressure_Pa |   scope |
|:----------------|-------:|--------------------:|---------------------:|------------------:|--------------------------:|-----------------------:|-------------------------:|--------------------:|--------------:|--------:|
| horn_near_field |    720 |                0.25 |          0.277541    |        0.416855   |               0.0693852   |             0.104214   |                 2.50426  |                  40 |           nan |     nan |
| standing_wave   |    720 |                1    |          0.032791    |        0.0543366  |               0.032791    |             0.0543366  |                 1.8167   |                  23 |           nan |     nan |
| uniform         |    720 |                0.1  |          0.000113775 |        0.00063476 |               1.13775e-05 |             6.3476e-05 |                 0.231875 |                  23 |           nan |     nan |

## Constant-field sanity

| reactor_type    |   smoothness_raw_penalty |   smoothness_weight |   smoothness_weighted_penalty |   smoothness_edge_count |   smoothness_value_min |   smoothness_value_median |   smoothness_value_max |   smoothness_log_value_range |
|:----------------|-------------------------:|--------------------:|------------------------------:|------------------------:|-----------------------:|--------------------------:|-----------------------:|-----------------------------:|
| uniform         |                        0 |                0.1  |                             0 |                      23 |                      1 |                         1 |                      1 |                            0 |
| standing_wave   |                        0 |                1    |                             0 |                      23 |                      1 |                         1 |                      1 |                            0 |
| horn_near_field |                        0 |                0.25 |                             0 |                      40 |                      1 |                         1 |                      1 |                            0 |

## Interpretation

The constraint is now implemented with reactor-specific weights. It can be passed to the formal LABP loss through the existing `smoothness_penalty` hook, or used as a virtual-world diagnostic. Current results show that horn worlds have larger raw spatial roughness, but the lower horn weight prevents the constraint from erasing the intended near-field localization.

# Figure 4 Radius-Binned Latent Population

## Files

- PNG: `figures/draft/Fig4_radius_binned_latent_population_v2.png`
- PDF: `figures/draft/Fig4_radius_binned_latent_population_v2.pdf`
- Panel data: `results/figures/fig4_radius_binned_latent_population_v2/panel_data_radius_state_condition_summary.csv`
- Condition metrics: `results/figures/fig4_radius_binned_latent_population_v2/condition_metrics.csv`

## Caption Draft

Radius-binned latent active bubble population predicted by the LABP closure on held-out virtual worlds. Columns show representative low/high-pressure conditions at low and mid ultrasound frequencies. The first row shows the simulation-generated latent distribution, the second row shows the amortized LABP prediction, and the third row shows the absolute fraction error on the same radius-state grid. The figure is intended to demonstrate that the closure recovers not only integrated observables but also the interpretable radius-state decomposition used by the state-resolved model.

## Numeric Summary

- Mean radius-state MAE across displayed conditions: 0.00065.
- Mean radius-state total variation across displayed conditions: 0.01964.

|   frequency_Hz |   pressure_Pa |   rows |   radius_state_mae |   radius_state_rmse |   radius_state_total_variation |   max_abs_error |   true_s4_fraction |   pred_s4_fraction |
|---------------:|--------------:|-------:|-------------------:|--------------------:|-------------------------------:|----------------:|-------------------:|-------------------:|
|          20000 |        120000 |      8 |        0.000509008 |          0.0014479  |                      0.0152702 |      0.00730755 |        0.00051136  |        0.000482306 |
|          20000 |        800000 |      6 |        0.000888138 |          0.00255696 |                      0.0266441 |      0.0165584  |        0.00191605  |        0.00197421  |
|         500000 |        120000 |      9 |        0.000610208 |          0.00123805 |                      0.0183063 |      0.00564119 |        0.000451197 |        0.000389774 |
|         500000 |        800000 |      8 |        0.000611187 |          0.0011883  |                      0.0183356 |      0.00571936 |        0.000988236 |        0.00102541  |

## Interpretation Guardrail

The plotted distribution is a physically constrained latent closure, not a direct recovery of a uniquely true experimental bubble population.

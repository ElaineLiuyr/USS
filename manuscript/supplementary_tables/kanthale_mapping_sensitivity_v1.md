# Kanthale Mapping Sensitivity v1

This diagnostic varies the idealized mapping from Kanthale reported acoustic power to virtual pressure amplitude. Literature measurements are not used for fitting.

## Scenario Space

- Power mapping: linear and square-root in normalized reported power.
- Pressure range: baseline 0.12--0.80 MPa plus low/high/compressed/expanded endpoint perturbations.
- Frequency mapping: nearest simulated frequency and log-frequency interpolation of log10 virtual-world medians.
- Pressure selection after mapping: nearest virtual pressure-grid point.

## Baseline Scenario

| scenario_id             | power_mapping   | pressure_range   | frequency_mapping   |   SL_global_spearman |   H2O2_global_spearman |   SL_within_spearman_mean |   H2O2_within_spearman_mean |   SL_trend_sign_accuracy_mean |   H2O2_trend_sign_accuracy_mean |
|:------------------------|:----------------|:-----------------|:--------------------|---------------------:|-----------------------:|--------------------------:|----------------------------:|------------------------------:|--------------------------------:|
| linear_baseline_nearest | linear          | baseline         | nearest             |                0.963 |                  0.898 |                     0.952 |                       0.938 |                         0.550 |                           0.500 |

## Stability Ranges

| observable   | metric                     |   min |   median |   max |   baseline |
|:-------------|:---------------------------|------:|---------:|------:|-----------:|
| SL           | global_spearman            | 0.788 |    0.923 | 0.963 |      0.963 |
| SL           | global_norm_rmse           | 0.317 |    0.423 | 0.541 |      0.351 |
| SL           | within_spearman_mean       | 0.816 |    0.904 | 0.952 |      0.952 |
| SL           | trend_sign_accuracy_mean   | 0.338 |    0.444 | 0.550 |      0.550 |
| SL           | within_spearman_all_series | 0.577 |    0.899 | 0.986 |    nan     |
| H2O2         | global_spearman            | 0.589 |    0.749 | 0.916 |      0.898 |
| H2O2         | global_norm_rmse           | 0.151 |    0.229 | 0.279 |      0.189 |
| H2O2         | within_spearman_mean       | 0.646 |    0.860 | 0.938 |      0.938 |
| H2O2         | trend_sign_accuracy_mean   | 0.337 |    0.394 | 0.513 |      0.500 |
| H2O2         | within_spearman_all_series | 0.105 |    0.894 | 0.975 |    nan     |

## Grouped Scenario Summary

| group             | value      |   scenarios |   SL_global_spearman_min |   SL_global_spearman_median |   SL_global_spearman_max |   H2O2_global_spearman_min |   H2O2_global_spearman_median |   H2O2_global_spearman_max |   mean_within_spearman_median |
|:------------------|:-----------|------------:|-------------------------:|----------------------------:|-------------------------:|---------------------------:|------------------------------:|---------------------------:|------------------------------:|
| power_mapping     | linear     |          14 |                    0.788 |                       0.925 |                    0.963 |                      0.689 |                         0.837 |                      0.916 |                         0.906 |
| power_mapping     | sqrt       |          14 |                    0.885 |                       0.922 |                    0.949 |                      0.589 |                         0.700 |                      0.756 |                         0.809 |
| frequency_mapping | log_interp |          14 |                    0.788 |                       0.921 |                    0.955 |                      0.623 |                         0.746 |                      0.881 |                         0.874 |
| frequency_mapping | nearest    |          14 |                    0.813 |                       0.928 |                    0.963 |                      0.589 |                         0.756 |                      0.916 |                         0.867 |
| pressure_range    | baseline   |           4 |                    0.930 |                       0.932 |                    0.963 |                      0.682 |                         0.779 |                      0.898 |                         0.874 |
| pressure_range    | compressed |           4 |                    0.885 |                       0.892 |                    0.901 |                      0.689 |                         0.735 |                      0.751 |                         0.876 |
| pressure_range    | expanded   |           4 |                    0.916 |                       0.925 |                    0.946 |                      0.659 |                         0.770 |                      0.896 |                         0.880 |
| pressure_range    | pmax_high  |           4 |                    0.921 |                       0.941 |                    0.955 |                      0.589 |                         0.707 |                      0.825 |                         0.844 |
| pressure_range    | pmax_low   |           4 |                    0.917 |                       0.922 |                    0.951 |                      0.737 |                         0.791 |                      0.866 |                         0.872 |
| pressure_range    | pmin_high  |           4 |                    0.909 |                       0.915 |                    0.928 |                      0.646 |                         0.712 |                      0.803 |                         0.829 |
| pressure_range    | pmin_low   |           4 |                    0.788 |                       0.879 |                    0.949 |                      0.744 |                         0.818 |                      0.916 |                         0.870 |

## Best Mean Global Spearman Scenarios

| scenario_id                | power_mapping   | pressure_range   | frequency_mapping   |   SL_global_spearman |   H2O2_global_spearman |   SL_within_spearman_mean |   H2O2_within_spearman_mean |   SL_trend_sign_accuracy_mean |   H2O2_trend_sign_accuracy_mean |
|:---------------------------|:----------------|:-----------------|:--------------------|---------------------:|-----------------------:|--------------------------:|----------------------------:|------------------------------:|--------------------------------:|
| linear_baseline_nearest    | linear          | baseline         | nearest             |                0.963 |                  0.898 |                     0.952 |                       0.938 |                         0.550 |                           0.500 |
| linear_expanded_nearest    | linear          | expanded         | nearest             |                0.946 |                  0.896 |                     0.913 |                       0.919 |                         0.500 |                           0.500 |
| linear_pmax_low_nearest    | linear          | pmax_low         | nearest             |                0.951 |                  0.866 |                     0.887 |                       0.874 |                         0.500 |                           0.513 |
| linear_baseline_log_interp | linear          | baseline         | log_interp          |                0.931 |                  0.849 |                     0.952 |                       0.938 |                         0.550 |                           0.500 |
| linear_pmax_high_nearest   | linear          | pmax_high        | nearest             |                0.953 |                  0.825 |                     0.892 |                       0.905 |                         0.438 |                           0.500 |

## Lowest Mean Global Spearman Scenarios

| scenario_id                  | power_mapping   | pressure_range   | frequency_mapping   |   SL_global_spearman |   H2O2_global_spearman |   SL_within_spearman_mean |   H2O2_within_spearman_mean |   SL_trend_sign_accuracy_mean |   H2O2_trend_sign_accuracy_mean |
|:-----------------------------|:----------------|:-----------------|:--------------------|---------------------:|-----------------------:|--------------------------:|----------------------------:|------------------------------:|--------------------------------:|
| sqrt_pmax_high_nearest       | sqrt            | pmax_high        | nearest             |                0.928 |                  0.589 |                     0.904 |                       0.674 |                         0.488 |                           0.338 |
| sqrt_pmax_high_log_interp    | sqrt            | pmax_high        | log_interp          |                0.921 |                  0.623 |                     0.904 |                       0.674 |                         0.438 |                           0.338 |
| sqrt_pmin_high_nearest       | sqrt            | pmin_high        | nearest             |                0.909 |                  0.646 |                     0.816 |                       0.646 |                         0.388 |                           0.338 |
| linear_compressed_log_interp | linear          | compressed       | log_interp          |                0.890 |                  0.689 |                     0.887 |                       0.882 |                         0.375 |                           0.388 |
| sqrt_pmin_high_log_interp    | sqrt            | pmin_high        | log_interp          |                0.909 |                  0.677 |                     0.907 |                       0.646 |                         0.438 |                           0.338 |

## Interpretation

The Kanthale comparison should remain framed as normalized trend model checking under an idealized pressure mapping. The sensitivity table reports whether the ranking evidence survives reasonable mapping perturbations; it does not turn the literature comparison into a calibrated pressure or absolute-yield validation.

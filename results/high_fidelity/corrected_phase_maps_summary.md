# Corrected Phase Maps v0

- Corrected phase-map CSV: `data/single_bubble/phase_maps_multifrequency_corrected.csv`.
- Corrected phase-map figure: `figures/draft/Fig2_phase_maps_corrected.png`.
- Median predicted Delta log10 OH: -78.262.
- Median predicted Delta log10 H2O2: -78.053.
- Dominant state changed fraction after replacing OH/H2O2 proxies: 0.030.

## Summary

| summary_type    | label                |   count |   median_delta_log10_OH_pred |   median_delta_log10_H2O2_pred |   median_log10_OH_low |   median_log10_OH_corrected |   median_log10_H2O2_low |   median_log10_H2O2_corrected |   state_changed_fraction |
|:----------------|:---------------------|--------:|-----------------------------:|-------------------------------:|----------------------:|----------------------------:|------------------------:|------------------------------:|-------------------------:|
| overall         | all                  |     500 |                     -78.2616 |                       -78.053  |              -35.9866 |                   -113.31   |                -31.5537 |                     -109.495  |               0.03       |
| frequency       | 20000                |     100 |                     -79.7451 |                       -79.6649 |              -36.864  |                   -116.623  |                -32.3704 |                     -111.738  |               0          |
| frequency       | 100000               |     100 |                     -79.7799 |                       -79.8831 |              -37.0571 |                   -116.995  |                -32.6119 |                     -112.26   |               0          |
| frequency       | 500000               |     100 |                     -76.1465 |                       -78.1698 |              -34.8346 |                   -110.455  |                -31.1213 |                     -107.848  |               0.05       |
| frequency       | 1e+06                |     100 |                     -73.3019 |                       -75.7496 |              -33.5301 |                   -106.595  |                -29.405  |                     -106.145  |               0.04       |
| frequency       | 2e+06                |     100 |                     -72.3021 |                       -76.4749 |              -34.8754 |                   -106.701  |                -30.5389 |                     -107.263  |               0.06       |
| low_state       | s0_low_activity      |     371 |                     -76.217  |                       -77.6443 |              -35.7408 |                   -110.931  |                -31.3468 |                     -108.632  |               0.0107817  |
| low_state       | s1_interfacial_ros   |      91 |                     -80      |                       -80      |              -37.3862 |                   -117.044  |                -32.9073 |                     -112.555  |               0          |
| low_state       | s2_radical_producing |      15 |                     -22.0749 |                       -39.1751 |              -21.8014 |                    -44.2285 |                -21.2247 |                      -60.9853 |               0.666667   |
| low_state       | s3_sl_active         |      23 |                     -15.1527 |                       -29.6318 |              -21.1023 |                    -37.1193 |                -19.877  |                      -48.7623 |               0.0434783  |
| corrected_state | s0_low_activity      |     369 |                     -76.2341 |                       -77.6996 |              -35.7696 |                   -110.955  |                -31.3684 |                     -108.681  |               0.00542005 |
| corrected_state | s1_interfacial_ros   |      91 |                     -80      |                       -80      |              -37.3862 |                   -117.044  |                -32.9073 |                     -112.555  |               0          |
| corrected_state | s2_radical_producing |      10 |                     -11.8568 |                       -29.3947 |              -23.6152 |                    -34.5706 |                -22.6556 |                      -51.4992 |               0.5        |
| corrected_state | s3_sl_active         |      30 |                     -19.9155 |                       -36.0825 |              -21.5272 |                    -41.8891 |                -20.8516 |                      -58.2069 |               0.266667   |

These corrected maps are mechanism-sensitivity maps from the reduced high-fidelity v0 residual model. They should not be treated as calibrated absolute yields.

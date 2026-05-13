# Reduced Air-Chemistry v0 Mechanism Sensitivity

This analysis compares the reduced air-chemistry sensitivity targets against the low-fidelity thermal proxies on the representative point set. The reduced-chemistry v0 mechanism is a correction target generator, not a calibrated absolute yield model.

## Overall

- Rows: 1084.
- HF failure fraction: 0.0018.
- Inactive chemistry-window fraction: 0.2435.
- Median `Delta_log10_OH_high_minus_low`: -21.860.
- Median `Delta_log10_H2O2_high_minus_low`: -42.320.
- Spearman low-vs-high OH: 0.565.
- Spearman low-vs-high H2O2: 0.566.

## By Reduced-Chemistry Stratum

| summary_type   | label                         |   count |   hf_failures |   hf_failure_fraction |   inactive_fraction |   median_Tmax_K |   median_hf_Tmax_window_K |   median_delta_log10_OH |   p10_delta_log10_OH |   p90_delta_log10_OH |   median_delta_log10_H2O2 |   p10_delta_log10_H2O2 |   p90_delta_log10_H2O2 |   spearman_low_vs_high_OH |   spearman_low_vs_high_H2O2 |   median_log10_NOx_high |
|:---------------|:------------------------------|--------:|--------------:|----------------------:|--------------------:|----------------:|--------------------------:|------------------------:|---------------------:|---------------------:|--------------------------:|-----------------------:|-----------------------:|--------------------------:|----------------------------:|------------------------:|
| stratum        | high_pressure_tail            |     100 |             0 |            0          |           0.76      |         306.558 |                   308.984 |              -262.627   |            -265.344  |             -2.00995 |                 -267.005  |              -269.607  |              -12.7894  |                  0.668886 |                    0.662205 |               -300      |
| stratum        | high_temperature_tail         |     180 |             1 |            0.00555556 |           0.0166667 |        4519.26  |                  4514.54  |                -8.63378 |             -46.6688 |              9.84586 |                  -23.8986 |               -71.8088 |               16.6808  |                  0.122089 |                    0.104373 |                -51.8208 |
| stratum        | interfacial_ros_control       |      50 |             0 |            0          |           1         |         303.953 |                   304.276 |              -264.078   |            -265.514  |           -261.731   |                 -268.377  |              -269.906  |             -265.976   |                nan        |                  nan        |               -300      |
| stratum        | low_activity_control          |      80 |             0 |            0          |           0.7125    |         331.519 |                   347.749 |              -261.567   |            -269.181  |             -7.92042 |                 -265.966  |              -272.063  |              -26.3174  |                  0.700769 |                    0.701708 |               -300      |
| stratum        | over_hot_dominant_all         |      14 |             0 |            0          |           0         |        5531.85  |                  5531.88  |               -10.9639  |             -38.5307 |              9.22435 |                  -26.9129 |               -70.1957 |               16.1308  |                  0.2      |                    0.186813 |                -55.5465 |
| stratum        | radical_producing_dominant    |     220 |             0 |            0          |           0         |        1987.42  |                  2139.98  |               -20.2358  |             -34.5912 |             -4.6878  |                  -38.7386 |               -55.8466 |              -17.6186  |                  0.174238 |                    0.261163 |                -79.262  |
| stratum        | sl_active_dominant            |     220 |             0 |            0          |           0.136364  |        1196.02  |                  1600.27  |               -19.6662  |            -269.762  |              0.38769 |                  -40.875  |              -272.847  |               -6.66286 |                  0.340522 |                    0.345949 |                -82.2258 |
| stratum        | threshold_mixed_strong_states |     220 |             1 |            0.00454545 |           0.218182  |         884.873 |                  1431.37  |               -15.5387  |            -269.198  |              2.20402 |                  -36.1578 |              -271.968  |               -6.36371 |                  0.454887 |                    0.461664 |                -75.107  |

## By Physics-Dominant State

| summary_type   | label                 |   count |   hf_failures |   hf_failure_fraction |   inactive_fraction |   median_Tmax_K |   median_hf_Tmax_window_K |   median_delta_log10_OH |   p10_delta_log10_OH |   p90_delta_log10_OH |   median_delta_log10_H2O2 |   p10_delta_log10_H2O2 |   p90_delta_log10_H2O2 |   spearman_low_vs_high_OH |   spearman_low_vs_high_H2O2 |   median_log10_NOx_high |
|:---------------|:----------------------|--------:|--------------:|----------------------:|--------------------:|----------------:|--------------------------:|------------------------:|---------------------:|---------------------:|--------------------------:|-----------------------:|-----------------------:|--------------------------:|----------------------------:|------------------------:|
| dominant_state | s0_low_activity       |     318 |             1 |            0.00314465 |            0.374214 |         801.938 |                   1179.69 |                -22.333  |            -267.644  |            -0.230819 |                  -44.465  |              -271.328  |               -11.2654 |                  0.658129 |                    0.659944 |                -91.9285 |
| dominant_state | s1_interfacial_ros    |     100 |             0 |            0          |            1        |         303.781 |                    304.02 |               -264.01   |            -265.344  |          -261.247    |                 -268.324  |              -269.607  |              -265.655  |                nan        |                  nan        |               -300      |
| dominant_state | s2_radical_producing  |     220 |             0 |            0          |            0        |        1987.42  |                   2139.98 |                -20.2358 |             -34.5912 |            -4.6878   |                  -38.7386 |               -55.8466 |               -17.6186 |                  0.174238 |                    0.261163 |                -79.262  |
| dominant_state | s3_sl_active          |     432 |             1 |            0.00231481 |            0.104167 |        2064.06  |                   2653.24 |                -16.7335 |            -265.758  |             9.01252  |                  -36.8191 |              -269.925  |                15.7313 |                  0.34656  |                    0.334104 |                -72.0199 |
| dominant_state | s4_over_hot_consuming |      14 |             0 |            0          |            0        |        5531.85  |                   5531.88 |                -10.9639 |             -38.5307 |             9.22435  |                  -26.9129 |               -70.1957 |                16.1308 |                  0.2      |                    0.186813 |                -55.5465 |

## Interpretation

- The reduced chemistry changes OH/H2O2 magnitudes by many orders of magnitude relative to the smooth low-fidelity proxies; this is expected for an uncalibrated stiff mechanism and motivates residual correction rather than direct replacement.
- High-temperature and over-hot strata produce the largest positive reduced-chemistry excursions, while many control/low-temperature points remain inactive.
- Solver failures are rare in this v0 run and are written to `data/single_bubble/high_fidelity_failures.csv`.
- Do not use these values as absolute sonochemical yields. Use them as mechanism-sensitivity and residual-correction targets.

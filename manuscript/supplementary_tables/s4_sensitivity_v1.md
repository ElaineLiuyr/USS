# s4 Merge and Over-Hot Threshold Sensitivity v1

This diagnostic tests whether the rare `s4_over_hot_consuming` state controls the main LABP conclusions.

## Virtual-World s4 Share

| diagnostic                   | quantity                                     |      value | interpretation                                                    |
|:-----------------------------|:---------------------------------------------|-----------:|:------------------------------------------------------------------|
| virtual_world_share          | s4_population_fraction                       | 0.00117142 | s4 population share in population-prior v1 worlds                 |
| virtual_world_merge          | population_fraction_shift_if_s4_merged_to_s3 | 0.00117142 | mass added to s3 under label merge                                |
| virtual_world_share          | s4_SL_contribution_fraction                  | 0.00160253 | s4 share of SL observable-head contribution                       |
| virtual_world_share          | s4_OH_contribution_fraction                  | 0          | s4 share of OH observable-head contribution                       |
| virtual_world_share          | s4_H2O2_contribution_fraction                | 0          | s4 share of H2O2 observable-head contribution                     |
| virtual_world_share          | s4_KI_contribution_fraction                  | 0          | s4 share of KI observable-head contribution                       |
| virtual_world_stress_channel | H2O2_consumption_over_source                 | 0.0705785  | stress-channel proxy relative to positive observable contribution |
| virtual_world_stress_channel | KI_reduction_over_source                     | 0.181117   | stress-channel proxy relative to positive observable contribution |

## Formal 100k Threshold Variants

| variant                | label              |   over_hot_mid_K |   over_hot_width_K |   over_hot_boost | merge_s4_to_s3   |   s4_dominant_count |   s4_dominant_fraction |   s4_dominant_Tmax_lt_5000_count |   s4_prob_max |
|:-----------------------|:-------------------|-----------------:|-------------------:|-----------------:|:-----------------|--------------------:|-----------------------:|---------------------------------:|--------------:|
| baseline               | baseline           |             5000 |                500 |                2 | False            |                  14 |            0.000140238 |                                0 |      0.906522 |
| merge_s4_to_s3         | merge s4->s3       |             5000 |                500 |                2 | True             |                   0 |            0           |                                0 |      0        |
| strict_mid5500         | strict mid 5500 K  |             5500 |                500 |                2 | False            |                   1 |            1.0017e-05  |                                0 |      0.615968 |
| loose_mid4800_width800 | loose mid 4800 K   |             4800 |                800 |                2 | False            |                  14 |            0.000140238 |                                0 |      0.828437 |
| broad_width1200        | broad width 1200 K |             5000 |               1200 |                2 | False            |                   1 |            1.0017e-05  |                                0 |      0.554912 |
| low_boost0             | low boost 0        |             5000 |                500 |                0 | False            |                   1 |            1.0017e-05  |                                0 |      0.488353 |
| high_boost4            | high boost 4       |             5000 |                500 |                4 | False            |                  26 |            0.000260443 |                                0 |      0.989953 |

## Decomposition Shift from Baseline

| variant                | label              | observable   |   l1_fraction_distance |   max_abs_fraction_shift |   s4_fraction_baseline |   s4_fraction_variant |   key_group_fraction_baseline |   key_group_fraction_variant |
|:-----------------------|:-------------------|:-------------|-----------------------:|-------------------------:|-----------------------:|----------------------:|------------------------------:|-----------------------------:|
| baseline               | baseline           | SL           |             0          |              0           |               0.074883 |             0.074883  |                      1        |                     1        |
| baseline               | baseline           | OH           |             0          |              0           |               0        |             0         |                      0.776117 |                     0.776117 |
| baseline               | baseline           | H2O2         |             0          |              0           |               0        |             0         |                      0.804761 |                     0.804761 |
| baseline               | baseline           | KI           |             0          |              0           |               0        |             0         |                      0.834789 |                     0.834789 |
| merge_s4_to_s3         | merge s4->s3       | SL           |             0.149766   |              0.074883    |               0.074883 |             0         |                      1        |                     1        |
| merge_s4_to_s3         | merge s4->s3       | OH           |             0.01712    |              0.00856002  |               0        |             0         |                      0.776117 |                     0.767557 |
| merge_s4_to_s3         | merge s4->s3       | H2O2         |             0.00884044 |              0.00442022  |               0        |             0         |                      0.804761 |                     0.800341 |
| merge_s4_to_s3         | merge s4->s3       | KI           |             0.00930264 |              0.00465132  |               0        |             0         |                      0.834789 |                     0.830137 |
| strict_mid5500         | strict mid 5500 K  | SL           |             0.113799   |              0.0568993   |               0.074883 |             0.0179837 |                      1        |                     1        |
| strict_mid5500         | strict mid 5500 K  | OH           |             0.00665898 |              0.00332949  |               0        |             0         |                      0.776117 |                     0.778508 |
| strict_mid5500         | strict mid 5500 K  | H2O2         |             0.00418283 |              0.00209142  |               0        |             0         |                      0.804761 |                     0.806032 |
| strict_mid5500         | strict mid 5500 K  | KI           |             0.00469154 |              0.00234577  |               0        |             0         |                      0.834789 |                     0.836094 |
| loose_mid4800_width800 | loose mid 4800 K   | SL           |             0.0325318  |              0.0162659   |               0.074883 |             0.0911489 |                      1        |                     1        |
| loose_mid4800_width800 | loose mid 4800 K   | OH           |             0.0168415  |              0.00842073  |               0        |             0         |                      0.776117 |                     0.768774 |
| loose_mid4800_width800 | loose mid 4800 K   | H2O2         |             0.0123453  |              0.00617264  |               0        |             0         |                      0.804761 |                     0.799767 |
| loose_mid4800_width800 | loose mid 4800 K   | KI           |             0.0126689  |              0.00633443  |               0        |             0         |                      0.834789 |                     0.83003  |
| broad_width1200        | broad width 1200 K | SL           |             0.0325181  |              0.016259    |               0.074883 |             0.058624  |                      1        |                     1        |
| broad_width1200        | broad width 1200 K | OH           |             0.0281827  |              0.0140914   |               0        |             0         |                      0.776117 |                     0.763265 |
| broad_width1200        | broad width 1200 K | H2O2         |             0.0226099  |              0.011305    |               0        |             0         |                      0.804761 |                     0.795104 |
| broad_width1200        | broad width 1200 K | KI           |             0.0223617  |              0.0111808   |               0        |             0         |                      0.834789 |                     0.825855 |
| low_boost0             | low boost 0        | SL           |             0.094241   |              0.0471205   |               0.074883 |             0.0277625 |                      1        |                     1        |
| low_boost0             | low boost 0        | OH           |             0.00312867 |              0.00156433  |               0        |             0         |                      0.776117 |                     0.774552 |
| low_boost0             | low boost 0        | H2O2         |             0.00169963 |              0.000849817 |               0        |             0         |                      0.804761 |                     0.803912 |
| low_boost0             | low boost 0        | KI           |             0.00175351 |              0.000876757 |               0        |             0         |                      0.834789 |                     0.833912 |
| high_boost4            | high boost 4       | SL           |             0.0934203  |              0.0467102   |               0.074883 |             0.121593  |                      1        |                     1        |
| high_boost4            | high boost 4       | OH           |             0.00303976 |              0.00151988  |               0        |             0         |                      0.776117 |                     0.777636 |
| high_boost4            | high boost 4       | H2O2         |             0.00168332 |              0.000841662 |               0        |             0         |                      0.804761 |                     0.805603 |
| high_boost4            | high boost 4       | KI           |             0.00172333 |              0.000861666 |               0        |             0         |                      0.834789 |                     0.83565  |

## Compact Summary

| section                 | metric                                            |       value |
|:------------------------|:--------------------------------------------------|------------:|
| virtual_world           | s4_population_fraction                            |  0.00117142 |
| virtual_world           | s4_SL_contribution_fraction                       |  0.00160253 |
| virtual_world           | s4_H2O2_contribution_fraction                     |  0          |
| virtual_world           | H2O2_consumption_over_source                      |  0.0705785  |
| virtual_world           | KI_reduction_over_source                          |  0.181117   |
| single_bubble_threshold | baseline_s4_dominant_count                        | 14          |
| single_bubble_threshold | baseline_s4_low_temp_count                        |  0          |
| single_bubble_threshold | merge_s4_to_s3_s4_dominant_count                  |  0          |
| single_bubble_threshold | merge_s4_to_s3_s4_low_temp_count                  |  0          |
| single_bubble_threshold | strict_mid5500_s4_dominant_count                  |  1          |
| single_bubble_threshold | strict_mid5500_s4_low_temp_count                  |  0          |
| single_bubble_threshold | loose_mid4800_width800_s4_dominant_count          | 14          |
| single_bubble_threshold | loose_mid4800_width800_s4_low_temp_count          |  0          |
| single_bubble_threshold | broad_width1200_s4_dominant_count                 |  1          |
| single_bubble_threshold | broad_width1200_s4_low_temp_count                 |  0          |
| single_bubble_threshold | low_boost0_s4_dominant_count                      |  1          |
| single_bubble_threshold | low_boost0_s4_low_temp_count                      |  0          |
| single_bubble_threshold | high_boost4_s4_dominant_count                     | 26          |
| single_bubble_threshold | high_boost4_s4_low_temp_count                     |  0          |
| decomposition_shift     | max_l1_fraction_distance_all_variants_observables |  0.149766   |
| decomposition_shift     | max_abs_fraction_shift_all_variants_observables   |  0.074883   |

## Interpretation

The baseline formal 100k map has 14 dominant s4 cases, and none occur below 5000 K.
The label-merge variant has 0 dominant s4 cases by construction.
Across over-hot threshold variants, the maximum contribution-fraction L1 shift is 0.150 and the maximum single-state fraction shift is 0.075.
The virtual-world decomposition shows that s4 is a rare stress-state: it contributes a small population and SL share, carries the explicit consumption/reduction stress-channel proxy, and does not dominate OH/H2O2/KI observable contributions.

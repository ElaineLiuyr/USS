# Single-Bubble Surrogate Error Tables

## Test Split Per-Target Errors

| split   | target                |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:----------------------|------------:|-------------:|-----------:|
| test    | Rmax_over_R0          |     0.03379 |      0.09581 |     0.9757 |
| test    | Rmin_over_R0          |     0.05804 |      0.09982 |     0.8237 |
| test    | Tmax_K                |     0.06959 |      0.1198  |     0.8238 |
| test    | max_wall_velocity_m_s |     0.1705  |      0.246   |     0.9366 |
| test    | collapse_severity     |     0.3485  |      0.502   |     0.9221 |
| test    | E_abs_proxy_J         |     0.1365  |      0.3208  |     0.977  |
| test    | Phi_OH_low            |     1.189   |      1.963   |     0.914  |
| test    | Phi_H2O2_low          |     0.9159  |      1.503   |     0.9191 |
| test    | Phi_H2O2_bubble_low   |     0.9133  |      1.503   |     0.9191 |
| test    | Phi_H2O2_recomb_low   |     2.445   |      4.026   |     0.9131 |
| test    | Phi_SL_low            |     3.969   |      7.108   |     0.888  |
| test    | Phi_interface_low     |     0.3856  |      0.6414  |     0.9529 |
| test    | Phi_red_low           |     0.129   |      0.2801  |     0.9859 |
| test    | Phi_consume_low       |     0.1271  |      0.2795  |     0.9859 |
| test    | Phi_collapse_work_low |     6.875   |     14.56    |     0.8437 |

## All Splits Per-Target Errors

| split         | target                |   log10_mae |   log10_rmse |   r2_log10 |
|:--------------|:----------------------|------------:|-------------:|-----------:|
| val           | Rmax_over_R0          |     0.03408 |      0.09651 |    0.976   |
| val           | Rmin_over_R0          |     0.05892 |      0.1013  |    0.8196  |
| val           | Tmax_K                |     0.07069 |      0.1217  |    0.8194  |
| val           | max_wall_velocity_m_s |     0.1701  |      0.248   |    0.9354  |
| val           | collapse_severity     |     0.348   |      0.5064  |    0.9205  |
| val           | E_abs_proxy_J         |     0.1382  |      0.3226  |    0.9768  |
| val           | Phi_OH_low            |     1.216   |      2.017   |    0.9098  |
| val           | Phi_H2O2_low          |     0.9374  |      1.546   |    0.9151  |
| val           | Phi_H2O2_bubble_low   |     0.9347  |      1.545   |    0.9152  |
| val           | Phi_H2O2_recomb_low   |     2.5     |      4.138   |    0.9088  |
| val           | Phi_SL_low            |     3.988   |      7.197   |    0.8853  |
| val           | Phi_interface_low     |     0.3943  |      0.6609  |    0.9505  |
| val           | Phi_red_low           |     0.132   |      0.2834  |    0.9856  |
| val           | Phi_consume_low       |     0.13    |      0.2833  |    0.9856  |
| val           | Phi_collapse_work_low |     6.744   |     14.35    |    0.8478  |
| test          | Rmax_over_R0          |     0.03379 |      0.09581 |    0.9757  |
| test          | Rmin_over_R0          |     0.05804 |      0.09982 |    0.8237  |
| test          | Tmax_K                |     0.06959 |      0.1198  |    0.8238  |
| test          | max_wall_velocity_m_s |     0.1705  |      0.246   |    0.9366  |
| test          | collapse_severity     |     0.3485  |      0.502   |    0.9221  |
| test          | E_abs_proxy_J         |     0.1365  |      0.3208  |    0.977   |
| test          | Phi_OH_low            |     1.189   |      1.963   |    0.914   |
| test          | Phi_H2O2_low          |     0.9159  |      1.503   |    0.9191  |
| test          | Phi_H2O2_bubble_low   |     0.9133  |      1.503   |    0.9191  |
| test          | Phi_H2O2_recomb_low   |     2.445   |      4.026   |    0.9131  |
| test          | Phi_SL_low            |     3.969   |      7.108   |    0.888   |
| test          | Phi_interface_low     |     0.3856  |      0.6414  |    0.9529  |
| test          | Phi_red_low           |     0.129   |      0.2801  |    0.9859  |
| test          | Phi_consume_low       |     0.1271  |      0.2795  |    0.9859  |
| test          | Phi_collapse_work_low |     6.875   |     14.56    |    0.8437  |
| ood_frequency | Rmax_over_R0          |     0.05376 |      0.1634  |    0.9745  |
| ood_frequency | Rmin_over_R0          |     0.0265  |      0.05639 |    0.8717  |
| ood_frequency | Tmax_K                |     0.03148 |      0.06746 |    0.8723  |
| ood_frequency | max_wall_velocity_m_s |     0.1777  |      0.3005  |    0.9568  |
| ood_frequency | collapse_severity     |     0.3645  |      0.608   |    0.9522  |
| ood_frequency | E_abs_proxy_J         |     0.2165  |      0.5402  |    0.9743  |
| ood_frequency | Phi_OH_low            |     0.6729  |      1.295   |    0.9097  |
| ood_frequency | Phi_H2O2_low          |     0.5184  |      0.9924  |    0.9121  |
| ood_frequency | Phi_H2O2_bubble_low   |     0.522   |      0.9969  |    0.9113  |
| ood_frequency | Phi_H2O2_recomb_low   |     1.351   |      2.619   |    0.9169  |
| ood_frequency | Phi_SL_low            |     2.552   |      4.667   |    0.9207  |
| ood_frequency | Phi_interface_low     |     0.2615  |      0.4728  |    0.9419  |
| ood_frequency | Phi_red_low           |     0.1864  |      0.4674  |    0.9863  |
| ood_frequency | Phi_consume_low       |     0.1867  |      0.47    |    0.9861  |
| ood_frequency | Phi_collapse_work_low |     5.471   |     11.17    |    0.9061  |
| ood_radius    | Rmax_over_R0          |     0.07942 |      0.253   |    0.04188 |
| ood_radius    | Rmin_over_R0          |     0.028   |      0.06131 |    0.8894  |
| ood_radius    | Tmax_K                |     0.03397 |      0.07377 |    0.8892  |
| ood_radius    | max_wall_velocity_m_s |     0.1789  |      0.4048  |    0.9561  |
| ood_radius    | collapse_severity     |     0.388   |      0.8142  |    0.9041  |
| ood_radius    | E_abs_proxy_J         |     0.4062  |      0.8979  |    0.9644  |
| ood_radius    | Phi_OH_low            |     0.8381  |      1.228   |    0.9621  |
| ood_radius    | Phi_H2O2_low          |     0.704   |      0.9853  |    0.9647  |
| ood_radius    | Phi_H2O2_bubble_low   |     0.7046  |      0.9863  |    0.9646  |
| ood_radius    | Phi_H2O2_recomb_low   |     1.637   |      2.459   |    0.9649  |
| ood_radius    | Phi_SL_low            |     3.387   |      5.369   |    0.8821  |
| ood_radius    | Phi_interface_low     |     0.4529  |      0.58    |    0.9725  |
| ood_radius    | Phi_red_low           |     0.4086  |      0.7833  |    0.9697  |
| ood_radius    | Phi_consume_low       |     0.4123  |      0.7884  |    0.9693  |
| ood_radius    | Phi_collapse_work_low |     7.126   |     13.34    |    0.7784  |

## Regression Split and Failure Summary

| split         |   total_rows |   valid_regression_rows |   excluded_rows |   failure_rows |   failure_fraction |   sample_weight_min |   sample_weight_mean |   sample_weight_max |   failure_classifier_rows |   failure_classifier_positive_rows |
|:--------------|-------------:|------------------------:|----------------:|---------------:|-------------------:|--------------------:|---------------------:|--------------------:|--------------------------:|-----------------------------------:|
| train         |        67900 |                   67779 |             121 |            121 |           0.001782 |              0.7003 |                    1 |              36.3   |                     67900 |                                121 |
| val           |        14550 |                   14531 |              19 |             19 |           0.001306 |              0.7063 |                    1 |              24.41  |                     14550 |                                 19 |
| test          |        14550 |                   14524 |              26 |             26 |           0.001787 |              0.7064 |                    1 |              24.41  |                     14550 |                                 26 |
| ood_frequency |         1500 |                    1498 |               2 |              2 |           0.001333 |              0.8601 |                    1 |               3.716 |                      1500 |                                  2 |
| ood_radius    |         1500 |                    1498 |               2 |              2 |           0.001333 |              0.7502 |                    1 |              11.67  |                      1500 |                                  2 |

# Latent-to-Observable Consistency Diagnostic

This diagnostic distinguishes the current joint amortized LABP v1 implementation from a strictly latent-integrated observable graph. It substitutes predicted radius-state fractions into fixed radius-state observable-head coefficients from the virtual-world generator. The result should be interpreted as an audit of whether the learned latent decomposition carries observable information, not as a calibrated experimental predictor.

## Summary Metrics

| split   | method                    |   rows |   obs_log10_mae_mean |   obs_log10_rmse_mean |   obs_r2_mean |
|:--------|:--------------------------|-------:|---------------------:|----------------------:|--------------:|
| train   | direct_pred               |   1512 |            0.1711    |             0.2448    |        0.9971 |
| train   | latent_recomputed         |   1512 |            0.05353   |             0.3334    |        0.9917 |
| train   | true_component_recomputed |   1512 |            4.441e-07 |             5.395e-07 |        1      |
| val     | direct_pred               |    324 |            0.6213    |             1.5       |        0.9056 |
| val     | latent_recomputed         |    324 |            0.06282   |             0.2952    |        0.9949 |
| val     | true_component_recomputed |    324 |            4.478e-07 |             5.43e-07  |        1      |
| test    | direct_pred               |    324 |            0.5332    |             1.163     |        0.9319 |
| test    | latent_recomputed         |    324 |            0.1017    |             0.4814    |        0.9879 |
| test    | true_component_recomputed |    324 |            4.491e-07 |             5.436e-07 |        1      |

## Correlation Distances

| split   | method                    |   observable_corr_distance |
|:--------|:--------------------------|---------------------------:|
| train   | direct_pred               |                  0.008707  |
| train   | latent_recomputed         |                  0.08886   |
| train   | true_component_recomputed |                  2.051e-08 |
| val     | direct_pred               |                  0.174     |
| val     | latent_recomputed         |                  0.07368   |
| val     | true_component_recomputed |                  0.02344   |
| test    | direct_pred               |                  0.1485    |
| test    | latent_recomputed         |                  0.1239    |
| test    | true_component_recomputed |                  0.02334   |

## Per-Observable Metrics

| split   | method                    | observable   |   log10_mae |   log10_rmse |   r2_log10 |
|:--------|:--------------------------|:-------------|------------:|-------------:|-----------:|
| train   | direct_pred               | Y_SL         |   0.2441    |    0.3564    |     0.9973 |
| train   | direct_pred               | Y_OH         |   0.1199    |    0.1664    |     0.9975 |
| train   | direct_pred               | Y_H2O2       |   0.1368    |    0.1992    |     0.9972 |
| train   | direct_pred               | Y_KI         |   0.1835    |    0.2572    |     0.9965 |
| train   | latent_recomputed         | Y_SL         |   0.1562    |    1.247     |     0.9668 |
| train   | latent_recomputed         | Y_OH         |   0.02314   |    0.03224   |     0.9999 |
| train   | latent_recomputed         | Y_H2O2       |   0.02066   |    0.03008   |     0.9999 |
| train   | latent_recomputed         | Y_KI         |   0.01413   |    0.02432   |     1      |
| train   | true_component_recomputed | Y_SL         |   5.971e-07 |    7.428e-07 |     1      |
| train   | true_component_recomputed | Y_OH         |   3.784e-07 |    4.534e-07 |     1      |
| train   | true_component_recomputed | Y_H2O2       |   3.043e-07 |    3.815e-07 |     1      |
| train   | true_component_recomputed | Y_KI         |   4.965e-07 |    5.803e-07 |     1      |
| val     | direct_pred               | Y_SL         |   0.772     |    2.084     |     0.9243 |
| val     | direct_pred               | Y_OH         |   0.3617    |    0.7719    |     0.9558 |
| val     | direct_pred               | Y_H2O2       |   0.6542    |    1.611     |     0.859  |
| val     | direct_pred               | Y_KI         |   0.6971    |    1.533     |     0.8834 |
| val     | latent_recomputed         | Y_SL         |   0.1806    |    1.075     |     0.9798 |
| val     | latent_recomputed         | Y_OH         |   0.03011   |    0.04087   |     0.9999 |
| val     | latent_recomputed         | Y_H2O2       |   0.02472   |    0.03648   |     0.9999 |
| val     | latent_recomputed         | Y_KI         |   0.01586   |    0.02826   |     1      |
| val     | true_component_recomputed | Y_SL         |   6.025e-07 |    7.497e-07 |     1      |
| val     | true_component_recomputed | Y_OH         |   3.831e-07 |    4.604e-07 |     1      |
| val     | true_component_recomputed | Y_H2O2       |   2.808e-07 |    3.574e-07 |     1      |
| val     | true_component_recomputed | Y_KI         |   5.247e-07 |    6.043e-07 |     1      |
| test    | direct_pred               | Y_SL         |   0.5892    |    1.276     |     0.9762 |
| test    | direct_pred               | Y_OH         |   0.2818    |    0.5006    |     0.9804 |
| test    | direct_pred               | Y_H2O2       |   0.5244    |    1.273     |     0.9069 |
| test    | direct_pred               | Y_KI         |   0.7376    |    1.604     |     0.8643 |
| test    | latent_recomputed         | Y_SL         |   0.3288    |    1.813     |     0.9519 |
| test    | latent_recomputed         | Y_OH         |   0.03274   |    0.04362   |     0.9999 |
| test    | latent_recomputed         | Y_H2O2       |   0.02812   |    0.03981   |     0.9999 |
| test    | latent_recomputed         | Y_KI         |   0.01703   |    0.02937   |     1      |
| test    | true_component_recomputed | Y_SL         |   6.061e-07 |    7.466e-07 |     1      |
| test    | true_component_recomputed | Y_OH         |   3.767e-07 |    4.599e-07 |     1      |
| test    | true_component_recomputed | Y_H2O2       |   2.907e-07 |    3.628e-07 |     1      |
| test    | true_component_recomputed | Y_KI         |   5.229e-07 |    6.052e-07 |     1      |

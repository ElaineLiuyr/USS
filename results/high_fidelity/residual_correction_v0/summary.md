# Residual Correction v0

The residual model learns clipped log-space corrections:

`log10(q_high + eps) = log10(q_low + eps) + Delta_theta(x)`

- Training/evaluation rows after filtering reduced-chemistry failures: 1082.
- Valid target rows: 1082.
- Target clip range: [-80.0, 25.0].

## Primary Targets

| split   | target                          |   rows |   delta_mae |   delta_rmse |   delta_r2 |   corrected_log10_mae |   corrected_log10_rmse |
|:--------|:--------------------------------|-------:|------------:|-------------:|-----------:|----------------------:|-----------------------:|
| train   | Delta_log10_OH_high_minus_low   |    757 |    0.263503 |     0.549239 |   0.999687 |              0.263503 |               0.549239 |
| val     | Delta_log10_OH_high_minus_low   |    162 |   14.3307   |    20.7305   |   0.553099 |             14.3307   |              20.7305   |
| test    | Delta_log10_OH_high_minus_low   |    163 |   13.1773   |    18.2103   |   0.640707 |             13.1773   |              18.2103   |
| train   | Delta_log10_H2O2_high_minus_low |    757 |    0.289146 |     0.602372 |   0.999586 |              0.289146 |               0.602372 |
| val     | Delta_log10_H2O2_high_minus_low |    162 |   17.7978   |    24.9954   |   0.283464 |             17.7978   |              24.9954   |
| test    | Delta_log10_H2O2_high_minus_low |    163 |   17.2992   |    23.0808   |   0.322534 |             17.2992   |              23.0808   |

## All Targets

| split   | target                             |   rows |   delta_mae |   delta_rmse |    delta_r2 |   corrected_log10_mae |   corrected_log10_rmse |
|:--------|:-----------------------------------|-------:|------------:|-------------:|------------:|----------------------:|-----------------------:|
| train   | Delta_log10_OH_high_minus_low      |    757 |    0.263503 |     0.549239 |  0.999687   |              0.263503 |               0.549239 |
| val     | Delta_log10_OH_high_minus_low      |    162 |   14.3307   |    20.7305   |  0.553099   |             14.3307   |              20.7305   |
| test    | Delta_log10_OH_high_minus_low      |    163 |   13.1773   |    18.2103   |  0.640707   |             13.1773   |              18.2103   |
| train   | Delta_log10_H2O2_high_minus_low    |    757 |    0.289146 |     0.602372 |  0.999586   |              0.289146 |               0.602372 |
| val     | Delta_log10_H2O2_high_minus_low    |    162 |   17.7978   |    24.9954   |  0.283464   |             17.7978   |              24.9954   |
| test    | Delta_log10_H2O2_high_minus_low    |    163 |   17.2992   |    23.0808   |  0.322534   |             17.2992   |              23.0808   |
| train   | Delta_log10_red_high_minus_low     |    757 |    0.270277 |     0.574458 |  0.999656   |              0.270277 |               0.574458 |
| val     | Delta_log10_red_high_minus_low     |    162 |   13.7168   |    19.9045   |  0.58131    |             13.7168   |              19.9045   |
| test    | Delta_log10_red_high_minus_low     |    163 |   13.2092   |    18.2564   |  0.639451   |             13.2092   |              18.2564   |
| train   | Delta_log10_consume_high_minus_low |    757 |    0.395603 |     0.71864  |  0.999392   |              0.395603 |               0.71864  |
| val     | Delta_log10_consume_high_minus_low |    162 |   20.7186   |    28.2788   |  0.0258013  |             20.7186   |              28.2788   |
| test    | Delta_log10_consume_high_minus_low |    163 |   19.1537   |    26.8299   | -0.00671058 |             19.1537   |              26.8299   |

## Interpretation

- This v0 model is a correction target surrogate, not a calibrated chemistry model.
- Corrected phase maps should be interpreted as a mechanism-sensitivity visualization.
- The no-HF paired ablation can now be revisited after corrected maps are generated.

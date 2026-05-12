# Failure Classifier Evaluation

## Purpose

The failure classifier estimates whether a single-bubble input is likely to trigger a low-fidelity solver failure. It is intended as a risk-ranking signal for downstream LABP integration, not as a hard physical cavitation threshold.

## Data

The classifier uses the same 10 standardized input features as `S_phi` and includes all 100000 rows, including solver failures.

| split | rows | positives | positive fraction |
|---|---:|---:|---:|
| train | 67900 | 121 | 0.00178 |
| val | 14550 | 19 | 0.00131 |
| test | 14550 | 26 | 0.00179 |
| ood_frequency | 1500 | 2 | 0.00133 |
| ood_radius | 1500 | 2 | 0.00133 |

## Models Tested

Two models were trained:

1. `surrogate_v1_failure_classifier`: PyTorch MLP with class-balanced BCE.
2. `surrogate_v1_failure_risk_hgb`: sklearn `HistGradientBoostingClassifier` with balanced class weights.

The HGB model is preferred as the current risk-ranking baseline because it gives slightly better and more stable ROC-AUC on held-out splits.

## HGB Metrics

| split | ROC-AUC | average precision | threshold recall | threshold precision |
|---|---:|---:|---:|---:|
| train | 0.9272 | 0.0346 | 0.9256 | 0.0199 |
| val | 0.8003 | 0.0068 | 0.5263 | 0.0086 |
| test | 0.7977 | 0.0063 | 0.2308 | 0.0053 |
| ood_frequency | 0.9892 | 0.1303 | 0.5000 | 0.0455 |
| ood_radius | 0.8194 | 0.0094 | 0.5000 | 0.0159 |

The validation-selected threshold is intentionally recall-oriented, but it produces many false positives. This is expected because the base failure rate is only about 0.17%.

## Top-Risk Recall

HGB top-risk recall:

| split | top fraction | top k | hits | positives | recall |
|---|---:|---:|---:|---:|---:|
| test | 0.02 | 291 | 3 | 26 | 0.1154 |
| test | 0.05 | 728 | 5 | 26 | 0.1923 |
| test | 0.10 | 1455 | 8 | 26 | 0.3077 |
| ood_frequency | 0.05 | 75 | 2 | 2 | 1.0000 |
| ood_radius | 0.05 | 75 | 1 | 2 | 0.5000 |

## Conclusion

The classifier should be used as a soft risk feature:

```text
r_fail(x) = P(failure_flag = 1 | input)
```

Recommended downstream use:

* report high `r_fail` as an uncertainty / caution flag;
* avoid using a hard threshold to discard LABP samples;
* use top-risk ranking for active re-simulation or more robust solver settings;
* keep the original `failure_flag` rows in the data manifest for transparency.

Current checkpoint:

```text
models/single_bubble_surrogate/surrogate_v1_failure_risk_hgb.joblib
```

The PyTorch MLP checkpoint is retained but not recommended as the primary failure-risk model.

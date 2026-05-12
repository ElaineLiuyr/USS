# Kanthale 2008 Model Check

- Literature points are approximate digitizations and are not used for training.
- Acoustic power is linearly mapped to the virtual-world pressure grid; primary reactor proxy: `standing_wave`.
- Metrics are therefore trend/model-check diagnostics, not absolute acoustic calibration.

## Global normalized metrics

| observable   | scope             | series_id   |   rows |   spearman |   normalized_rmse |   trend_sign_accuracy |   peak_power_exp_W |   peak_power_model_W |
|:-------------|:------------------|:------------|-------:|-----------:|------------------:|----------------------:|-------------------:|---------------------:|
| H2O2         | global_observable | all         |     22 |   0.897618 |          0.189133 |                   nan |               29   |                 15   |
| SL           | global_observable | all         |     22 |   0.962575 |          0.351466 |                   nan |               19.5 |                 19.5 |

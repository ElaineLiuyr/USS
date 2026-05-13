# Kanthale 2008 Model Check

- Literature points are approximate digitizations and are not used for training.
- Reported acoustic power is linearly mapped to the virtual-world pressure grid; primary reactor proxy: `standing_wave`.
- Mapping rule: `P_map = P_min + clip((W-W_min)/(W_max-W_min),0,1)*(P_max-P_min)`, followed by nearest-neighbor selection on the simulated pressure grid.
- For the current audit, `W_min=2.4 W`, `W_max=29 W`, `P_min=0.12 MPa`, `P_max=0.80 MPa`, and the pressure grid is `[0.12, 0.20, 0.35, 0.50, 0.65, 0.80] MPa`.
- Literature frequencies are mapped to the nearest simulated frequencies: 213->150 kHz, 355->300 kHz, 647->500 kHz, and 1056->1000 kHz.
- One-point calibration is reported only as a raw-scale diagnostic. It uses one scale per observable-frequency series from the first finite positive experimental/model pair in ascending digitized power order.
- Metrics are therefore trend/model-check diagnostics, not absolute acoustic calibration.
- Full mapping and calibration tables are stored in `results/literature/external_mapping_audit/` and `manuscript/supplementary_tables/external_check_mapping_audit_v1.*`.

## Global normalized metrics

| observable   | scope             | series_id   |   rows |   spearman |   normalized_rmse |   trend_sign_accuracy |   peak_power_exp_W |   peak_power_model_W |
|:-------------|:------------------|:------------|-------:|-----------:|------------------:|----------------------:|-------------------:|---------------------:|
| H2O2         | global_observable | all         |     22 |   0.897618 |          0.189133 |                   nan |               29   |                 15   |
| SL           | global_observable | all         |     22 |   0.962575 |          0.351466 |                   nan |               19.5 |                 19.5 |

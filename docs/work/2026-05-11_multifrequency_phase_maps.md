# 2026-05-11 Multi-Frequency Phase Maps

## What Was Done

1. Added `scripts/run_phase_maps_multifrequency.py`.
2. Ran multi-frequency low-fidelity single-bubble maps over:
   * 20 kHz;
   * 100 kHz;
   * 500 kHz;
   * 1000 kHz;
   * 2000 kHz.
3. Used a 10 x 10 `R0-Pa` grid for each frequency:
   * `R0`: 0.2-30 um;
   * `Pa`: 0.05-0.8 MPa.
4. Applied physics-defined state priors to every grid point.
5. Generated feature phase maps and state-partition maps.

## Results

Outputs:

* `data/single_bubble/phase_maps_multifrequency.csv`
* `results/states/phase_maps_multifrequency_state_counts.csv`
* `figures/draft/Fig2_phase_maps_multifrequency_features.png`
* `figures/draft/Fig3_state_partition_multifrequency.png`

Run summary:

* total points: 500
* solver failures: 0

Dominant-state pattern:

* 20 kHz: mostly `s1_interfacial_ros`.
* 100 kHz: mostly `s0_low_activity`, with `s1_interfacial_ros` and `s3_sl_active` regions.
* 500 kHz: mostly `s0_low_activity`, with small `s2_radical_producing` and `s3_sl_active` regions.
* 1000-2000 kHz: mostly `s0_low_activity`, with small `s2_radical_producing` regions.

## Notes

The current 0.05-0.8 MPa range does not trigger `s4_over_hot_consuming` as a dominant state. That is acceptable for the planned first-pass range and keeps the over-hot state physically gated. A later stress-test map can extend pressure or chemistry correction settings if over-hot behavior needs to be visualized.

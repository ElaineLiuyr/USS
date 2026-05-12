# 2026-05-11 Low-Fidelity Phase-Map Pilot

## What Was Done

1. Added `scripts/run_phase_map_pilot.py`.
2. Ran a fixed-frequency pilot phase map:
   * frequency: 500 kHz;
   * grid: 12 R0 points by 12 pressure points;
   * R0 range: 0.2-30 um;
   * pressure range: 0.05-0.8 MPa;
   * cycles: 7;
   * points per cycle: 100.
3. Applied `pi_phys(s | q_phi)` to every grid point.
4. Generated a combined low-fidelity feature/state figure.

## Results

Outputs:

* `data/single_bubble/phase_map_pilot_500kHz.csv`
* `figures/draft/Fig2_Fig3_phase_map_pilot_500kHz.png`

Run summary:

* rows: 144
* solver failures: 0
* figure panels:
  * `Tmax`;
  * `log10 OH proxy`;
  * `log10 H2O2 proxy`;
  * `log10 SL proxy`;
  * dominant `pi_phys` state;
  * state counts.

## Interpretation

At this single 500 kHz pilot setting, the dominant states are mostly `s0_low_activity` and `s3_sl_active`. This is not yet the final state-partition map; the full figure should use multiple frequencies and denser sampling to expose the interfacial, radical-producing and over-hot regions.

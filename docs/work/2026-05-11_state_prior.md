# 2026-05-11 Physics-Defined State Prior

## What Was Done

1. Added `docs/state_definitions.md` with definitions for:
   * `s0_low_activity`
   * `s1_interfacial_ros`
   * `s2_radical_producing`
   * `s3_sl_active`
   * `s4_over_hot_consuming`
2. Implemented `src/models/state_prior.py`.
3. Added `append_state_priors()` to attach `pi_phys(s | q_phi)` to a feature table.
4. Applied the state prior to the 64-row low-fidelity preview table.
5. Generated a preview partition figure and state-count summary.
6. Added synthetic representative cases to verify that all five states can be activated.

## Results

Preview outputs:

* `data/single_bubble/low_fidelity_preview_with_states.csv`
* `results/states/state_prior_preview_summary.csv`
* `figures/draft/Fig3_state_partition_preview.png`

Preview dominant-state counts:

* `s0_low_activity`: 42
* `s1_interfacial_ros`: 9
* `s2_radical_producing`: 1
* `s3_sl_active`: 12
* `s4_over_hot_consuming`: 0

Synthetic check:

* `results/states/state_prior_synthetic_cases.csv`
* Each synthetic representative row maps to its intended dominant state.

## Important Fix

The first preview assigned a few low-temperature, large-expansion rows to `s4_over_hot_consuming`. The scoring was corrected so `s4` requires the high-temperature `over_hot_gate`. After the fix, no low-temperature preview rows are classified as over-hot.

## Remaining Work

The current figure is only a preview from a 64-sample Latin-hypercube table. The final Figure 3 should be generated from a denser `R0-Pa` phase map after the low-fidelity map is expanded.

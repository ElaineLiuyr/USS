# 2026-05-11 Low-Fidelity Chemistry Proxies

## What Was Done

1. Added `src/chemistry/low_fidelity.py`.
2. Implemented first-pass proxy outputs:
   * `Phi_OH_low`
   * `Phi_H2O2_low`
   * `Phi_H2O2_bubble_low`
   * `Phi_H2O2_recomb_low`
   * `Phi_SL_low`
   * `Phi_interface_low`
   * `Phi_red_low`
   * `Phi_consume_low`
   * `Phi_collapse_work_low`
3. Updated the Keller-Miksis solver so `result.features` includes these proxy fields.
4. Added `scripts/run_single_bubble_low_fidelity_batch.py` for grid-level simulation.
5. Ran a 64-sample preview batch from `data/single_bubble/sampling_preview.csv`.

## Results

* Sanity check still completes without failure flags.
* Preview batch output:
  * `data/single_bubble/low_fidelity_preview.csv`
  * 64 rows.
  * 0 solver failures.
* The preview covers wide behavior:
  * `Rmax/R0` range: about 1.03 to 488.
  * `Tmax` range: about 294 K to 4215 K.
  * proxy outputs span many orders of magnitude, so downstream losses should use log-space.

## Notes

These proxy values are not final chemical yields. They are smooth low-fidelity features for phase maps, state priors and surrogate pretraining. High-fidelity chemistry remains a separate correction step.

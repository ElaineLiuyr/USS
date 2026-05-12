# Population-Prior Smoke v0 Coverage

## Run

Configuration:

```text
configs/population_prior_smoke.yaml
```

Main outputs:

```text
data/virtual_worlds/population_prior_smoke_v0/macro_observables.csv
data/virtual_worlds/population_prior_smoke_v0/latent_state_decomposition.csv
figures/draft/population_prior_smoke_v0.png
```

## Dataset Size

| item | count |
|---|---:|
| virtual worlds | 108 |
| unique reactor types | 3 |
| unique frequency values | 4 |
| unique pressure values | 3 |
| nuclei modes | 3 |
| latent state rows | 540 |

## Observable Dynamic Range

Values below are log10 ranges over all 108 worlds.

| observable | min | median | max |
|---|---:|---:|---:|
| `Y_SL` | -73.77 | -26.11 | -21.55 |
| `Y_OH` | -27.10 | -16.18 | -12.75 |
| `Y_H2O2` | -300.00 | -14.81 | -11.25 |
| `Y_KI` | -300.00 | -16.73 | -12.28 |

`Y_H2O2` and `Y_KI` include exact-zero cases under the current clipping rules, shown as `-300` after the reporting floor.

## State Population Fractions

State population contribution integrated over all worlds:

| state | fraction |
|---|---:|
| `s0_low_activity` | 0.6013 |
| `s2_radical_producing` | 0.1433 |
| `s1_interfacial_ros` | 0.1331 |
| `s3_sl_active` | 0.1211 |
| `s4_over_hot_consuming` | 0.0011 |

The over-hot state remains rare, consistent with the single-bubble phase-map calibration.

## Median Trends

Median virtual observables vary by reactor and frequency. In this smoke run:

* 100 kHz often gives higher median OH/H2O2 activity than 20 kHz, 500 kHz and 1 MHz.
* horn and standing-wave fields produce distinct median activity levels because the pressure and spatial weighting differ.
* nuisance variables produce large world-to-world spread, which is useful for later uncertainty-aware LABP training.

## Failure-Risk Signal

The weighted mean failure-risk score ranges from about `0.246` to `0.615`. This risk score is not calibrated as an absolute probability; it should be interpreted as a soft caution/ranking feature.

## Conclusion

The smoke test passes:

* the full chain runs end-to-end;
* all three idealized acoustic fields produce outputs;
* nuisance worlds produce observable spread;
* state decomposition is nontrivial and includes all `s0-s4` states;
* outputs are suitable for the next LABP closure smoke test.

# Reduced Air-Chemistry Sensitivity v0

## Purpose

The reduced air-chemistry sensitivity work package is used as a correction target for the low-fidelity thermal/Arrhenius proxies. It should not silently replace the existing low-fidelity maps until it has been tested on representative points and its stiff-regime failures have been recorded.

Current v0 implements a reduced air-chemistry post-processor:

1. Re-run Keller-Miksis on selected representative points.
2. Extract the active high-temperature collapse window.
3. Solve a stiff zero-dimensional reduced reaction network driven by the KM temperature and compression traces.
4. Output `q_high` reduced-chemistry correction targets and failure metadata.

This is a reduced correction mechanism, not a fully validated gas-phase kinetics model.

## Species

The v0 network explicitly includes:

| group | species |
|---|---|
| parent gas/vapor | `H2O`, `O2`, `N2` |
| radicals | `H`, `O`, `OH`, `HO2`, `N` |
| stable oxidant | `H2O2` |
| NOx channel | `NO`, `NO2` |

This satisfies the first-pass requirement to cover `H2O/O2/N2/OH/H/O/HO2/H2O2/NOx`.

## Reduced Reactions

| id | reaction | role |
|---|---|---|
| R1 | `H2O + M -> H + OH + M` | water vapor dissociation |
| R2 | `O2 + M -> 2 O + M` | oxygen dissociation |
| R3 | `N2 + M -> 2 N + M` | nitrogen activation for NOx |
| R4 | `H + O2 -> O + OH` | chain branching |
| R5 | `O + H2O -> 2 OH` | OH formation |
| R6 | `H + O2 + M -> HO2 + M` | hydroperoxyl formation |
| R7 | `OH + OH -> H2O2` | peroxide formation |
| R8 | `H2O2 + M -> 2 OH + M` | peroxide thermal cleavage |
| R9 | `OH + H2O2 -> HO2 + H2O` | OH consumption |
| R10 | `H + HO2 -> 2 OH` | HO2 conversion |
| R11 | `H + OH -> H2O` | radical recombination |
| R12 | `N + O2 -> NO + O` | NO formation |
| R13 | `N + OH -> NO + H` | NO formation coupled to OH loss |
| R14 | `NO + O + M -> NO2 + M` | NO2 formation |
| R15 | `NO2 + O -> NO + O2` | NOx cycling |

The Arrhenius constants in `src/chemistry/high_fidelity.py` are scaled for relative correction targets, not for direct molar yield prediction.

## Outputs

The solver returns:

| output | meaning |
|---|---|
| `Phi_OH_high` | integrated OH exposure over the active chemistry window |
| `Phi_H2O2_high` | final plus integrated H2O2 proxy |
| `Phi_O_high` | integrated atomic oxygen proxy |
| `Phi_HO2_high` | integrated hydroperoxyl proxy |
| `Phi_NOx_high` | final plus integrated NO/NO2 proxy |
| `Phi_red_high` | integrated reducing radical proxy from `H + HO2` |
| `Phi_consume_high` | OH/H2O2/NOx consumption-channel flux proxy |
| `hf_failure_*` | solver status and stiff-regime metadata |

Downstream residual correction should use log-space differences such as:

```text
Delta_log10_OH = log10(Phi_OH_high + eps) - log10(Phi_OH_low + eps)
Delta_log10_H2O2 = log10(Phi_H2O2_high + eps) - log10(Phi_H2O2_low + eps)
```

## Representative Points

The v0 sampling config is `configs/high_fidelity_points.yaml`.

It selects 1200 representative points from `dataset_v1_100k_low_fidelity.csv`, covering:

- radical-producing dominant points;
- SL-active dominant points;
- high `s4` over-hot probability points;
- threshold mixed-state points;
- high-temperature and high-pressure tails;
- low-activity and interfacial controls.

## Failure Policy

Reduced air-chemistry sensitivity runs can fail because of:

- KM re-integration failure;
- non-finite KM trajectory;
- no active high-temperature chemistry window;
- stiff chemistry integration failure;
- non-finite chemistry solution.

Failures must be written to `data/single_bubble/high_fidelity_failures.csv`. They should not be silently dropped from correction-model training.

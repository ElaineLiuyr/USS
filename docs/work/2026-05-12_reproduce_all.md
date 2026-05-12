# Reproduce All Artifact Entry Point

## What Was Done

- Added `configs/reproduce_all.yaml` to define the reproducibility scope.
- Added `scripts/reproduce_all.py` as the one-command artifact reproduction entry point.
- Separated frozen expensive inputs from lightweight reproducible steps.
- Fixed child-process `MPLBACKEND`, `PYTHONHASHSEED`, and `SOURCE_DATE_EPOCH` to reduce repeat-run PDF metadata churn.
- Ran both check-only validation and the default artifact-mode reproduction flow in conda environment `SNN`.

## Scope

The script checks frozen inputs instead of regenerating expensive artifacts:

- 100k single-bubble low-fidelity dataset.
- Multi-frequency low-fidelity phase maps.
- High-fidelity chemistry v0 points.
- Residual-correction model.
- Population-prior virtual worlds.
- Trained LABP v1/v2 model artifacts.
- Extracted literature model-checking CSV files.

The default run refreshes lightweight artifacts:

- Figure 1 framework.
- Corrected Figure 2 phase maps.
- Figure 4 latent population prediction.
- Figure 5 observable decomposition.
- Figure 6 internal validation and ablation.
- Figure 7 external literature checks.
- Ablation summary tables.
- LABP v1-v2 diagnostic comparison.
- OH/TA flow RTD head diagnostic.
- Shielding, attenuation, and spatial-smoothness diagnostics.

## Result

- Check-only run passed after correcting the Figure 5 expected output path.
- Default artifact-mode run completed successfully.
- Step status: 12/12 ok.
- Total checked statuses in `results/reproduce_all/summary.md`: ok=32.
- No failed or missing artifacts.
- A repeated artifact-mode run produced stable hashes for spot-checked PDFs (`Fig1`, `Fig6`, spatial smoothness).

## Primary Outputs

- `configs/reproduce_all.yaml`
- `scripts/reproduce_all.py`
- `results/reproduce_all/manifest.csv`
- `results/reproduce_all/summary.md`

## Command

```bash
conda run -n SNN python scripts/reproduce_all.py
```

For fast artifact presence checking without regenerating figures:

```bash
conda run -n SNN python scripts/reproduce_all.py --check-only
```

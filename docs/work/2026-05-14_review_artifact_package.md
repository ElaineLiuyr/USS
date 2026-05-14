# 2026-05-14 Review Artifact Package

## What was done

- Added root `README.md` with reviewer-oriented quick start, conda setup, artifact reproduction commands, manuscript build commands and evidence boundaries.
- Added `docs/review_artifact_manifest.md` with required frozen artifacts, expected paths, approximate directory sizes and release checklist.
- Updated `docs/data_code_availability.md` to point to the README and artifact manifest.
- Ran `conda run -n SNN python scripts/reproduce_all.py --config configs/reproduce_all.yaml --check-only`.
- Updated `results/reproduce_all/summary.md` and `results/reproduce_all/manifest.csv`.
- Updated `list.md` and `log_work.md`.

## Result

- `reproduce_all --check-only` completed with `ok=41`.
- No failed or missing frozen artifacts were reported in the current workspace.
- The package is documented for review, but not yet public-release complete because there is no configured GitHub remote, no confirmed code/data license and no clean-clone run after uploading large datasets/checkpoints.

## Remaining release actions

- Configure/push to `https://github.com/ElaineLiuyr/USS.git`.
- Decide final code and data licenses.
- Upload or track large generated datasets and model checkpoints while preserving relative paths.
- Run `scripts/reproduce_all.py --check-only` and then full artifact mode in a clean clone.

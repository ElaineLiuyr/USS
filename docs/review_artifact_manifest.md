# Review Artifact Manifest

Date: 2026-05-14

Repository URL planned for review/public release:

<https://github.com/ElaineLiuyr/USS.git>

The local Git remote `origin` is configured to this URL.

This document identifies the minimum code, data and generated artifacts needed for a reviewer to reproduce the manuscript-facing results without rerunning the expensive ODE sweeps and neural-network training jobs.

## Artifact Modes

| Mode | Command | Expected use |
|---|---|---|
| Check only | `python scripts/reproduce_all.py --config configs/reproduce_all.yaml --check-only` | Verifies required frozen inputs and expected outputs are present. |
| Artifact reproduction | `python scripts/reproduce_all.py --config configs/reproduce_all.yaml` | Regenerates lightweight figures, diagnostics and summary tables. |
| Full regeneration | individual scripts/configs listed in `configs/` | Expensive; includes CPU-parallel single-bubble data generation and model training. |

## Environment

Use the conda environment in `environment.yml`.

```bash
conda env create -f environment.yml
conda activate SNN
```

The artifact pipeline assumes Python 3.10 and the packages listed in `environment.yml`, including NumPy, SciPy, pandas, matplotlib, scikit-learn, PyTorch and CatBoost.

## Required Frozen Inputs

These paths are checked by `configs/reproduce_all.yaml`. They should be present in the GitHub repository, Git LFS, or release asset archive before review. Relative paths must be preserved.

| ID | Required path | Reason | Large/expensive |
|---|---|---|---|
| single_bubble_dataset_v1_100k | `data/single_bubble/dataset_v1_100k_low_fidelity.csv` | Formal 100k low-fidelity Keller--Miksis/proxy dataset | yes |
| phase_maps_multifrequency | `data/single_bubble/phase_maps_multifrequency.csv` | Multi-frequency phase-map grid for Figure 2/3 inputs | yes |
| reduced_chemistry_points | `data/single_bubble/high_fidelity_v0.csv` | Reduced air-chemistry sensitivity points | yes |
| residual_correction_model | `models/residual_correction/residual_correction_v0.joblib` | Frozen residual stress-test model | no |
| virtual_worlds_v1 | `data/virtual_worlds/population_prior_v1_2k/macro_observables.csv` | Baseline population-prior virtual worlds | yes |
| virtual_worlds_v2_corrected | `data/virtual_worlds/population_prior_v2_corrected/macro_observables.csv` | Reduced-chemistry corrected virtual worlds | yes |
| labp_v1_radius_model | `models/labp_closure/labp_closure_v1_radius.pt` | Radius-binned LABP v1 checkpoint | no |
| grouped_holdout_summary | `results/labp/grouped_validation/grouped_validation_summary.csv` | Leave-frequency/reactor/nuclei out-of-prior summary | no |
| major_revision_baselines | `results/ablations/major_revision_baselines/summary.csv` | Direct/scalar/radius-only baseline summary | no |
| integrated_head_summary | `results/labp/labp_integrated_head_v1/comparison_to_joint_v1.csv` | Integrated-head prototype summary | no |
| labp_v2_formal_model | `models/labp_closure/labp_closure_v2_formal.pt` | Corrected formal LABP v2 checkpoint | no |
| literature_kanthale | `data/literature/kanthale_2008.csv` | Extracted Kanthale trend-check data | no |
| literature_zhu_correlations | `data/literature/extracted/rsc_2025_reported_correlations.csv` | Zhu et al. 2025 reported correlation matrix | no |
| literature_zhu_sl_scl | `data/literature/rsc_2025.csv` | Zhu et al. 2025 setting-level SL/SCL table | no |
| literature_juretic | `data/literature/juretic_2015.csv` | Extracted Juretic OH/TA ordering data | no |

## Current Local Artifact Size

Approximate local size by directory:

| Directory | Size | Notes |
|---|---:|---|
| `data/single_bubble/` | 181 MB | Generated single-bubble datasets and surrogate splits |
| `data/virtual_worlds/` | 280 MB | LABP and grouped-holdout datasets |
| `models/` | 19 MB | Trained checkpoints and residual model |
| `results/` | 138 MB | Diagnostics, summaries and panel data |
| `figures/` | 22 MB | Manuscript and supplementary figures |
| `manuscript/supplementary_tables/` | 192 KB | Tables intended for review/SI |

## Tracked Small Data

These small extracted literature tables are tracked directly:

- `data/literature/kanthale_2008.csv`
- `data/literature/juretic_2015.csv`
- `data/literature/rsc_2025.csv`
- `data/literature/extracted/rsc_2025_reported_correlations.csv`
- `data/literature/extracted/rsc_2025_data_closure_summary.csv`
- `data/literature/extracted/juretic_2015_table1_gas_sparging_rates.csv`

Downloaded publisher PDFs and page-render images are not intended for redistribution.

## Review Commands

Recommended reviewer sequence after cloning and restoring large artifacts:

```bash
conda env create -f environment.yml
conda activate SNN
python scripts/reproduce_all.py --config configs/reproduce_all.yaml --check-only
python scripts/reproduce_all.py --config configs/reproduce_all.yaml
```

To rerun only selected figures:

```bash
python scripts/reproduce_all.py --config configs/reproduce_all.yaml --only fig6_internal_validation,fig7_literature_checks
```

To build the manuscript:

```bash
cd manuscript/elsarticle
pdflatex -interaction=nonstopmode labp_manuscript.tex
bibtex labp_manuscript
pdflatex -interaction=nonstopmode labp_manuscript.tex
pdflatex -interaction=nonstopmode labp_manuscript.tex
```

To package the large frozen artifacts for upload as a GitHub Release asset:

```bash
bash scripts/package_review_artifacts.sh
```

The packaging and upload strategy is documented in:

```text
docs/release_artifacts/upload_strategy.md
docs/release_artifacts/large_artifact_manifest.csv
```

## Current Verification Status

The latest check-only run stored in `results/reproduce_all/summary.md` completed with `ok=41` and no failed or missing artifacts. A full artifact-mode run can be launched with the same script after the frozen artifacts are restored in a clean clone.

This verification is intentionally not a proof of experimental validation. It checks that the simulated-prior inputs, ablations, figures, qualitative literature consistency checks and supplementary tables are present and ready for regeneration from the frozen artifacts.

## Release Checklist

- [x] Root README with quick-start reproduction commands.
- [x] Conda environment file.
- [x] Reproduce-all script and YAML config.
- [x] Small extracted literature tables tracked.
- [x] Manifest of required frozen large artifacts.
- [x] Public GitHub remote configured.
- [ ] Large generated datasets restored in GitHub release assets or Git LFS.
- [ ] Model checkpoints restored in GitHub release assets or Git LFS.
- [ ] Final code license selected by author.
- [ ] Final data license selected by author.
- [ ] Clean-clone artifact run verified after public upload.

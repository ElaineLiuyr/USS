# USS LABP Reproducibility Package

This repository supports the manuscript:

**A simulation-trained latent active bubble population closure for interpreting non-equivalent sonochemical proxy observables**

The project develops a simulation-trained, physics-constrained latent active bubble population (LABP) closure for interpreting non-equivalent sonochemical proxy observables. The main performance metrics are internal to simulated prior-world ensembles. Literature comparisons are qualitative consistency checks, not setting-level validation of absolute experimental yields.

## Repository URL

Planned public repository:

<https://github.com/ElaineLiuyr/USS.git>

## Quick Start

Create and activate the conda environment:

```bash
conda env create -f environment.yml
conda activate SNN
```

Check that required frozen artifacts are present:

```bash
python scripts/reproduce_all.py --config configs/reproduce_all.yaml --check-only
```

Regenerate lightweight manuscript figures, diagnostic tables and summaries:

```bash
python scripts/reproduce_all.py --config configs/reproduce_all.yaml
```

The artifact-mode reproduction treats expensive simulations and model training as frozen inputs. It reruns manuscript-facing figures, literature checks, ablation summaries and diagnostic tables. On the current workstation the full artifact-mode run takes about one minute when all frozen artifacts are present.

## What Is Reproduced

The main artifact entry point is:

```text
configs/reproduce_all.yaml
scripts/reproduce_all.py
```

It checks the frozen datasets/checkpoints listed in `configs/reproduce_all.yaml` and regenerates:

- Figure 1 framework schematic;
- corrected phase-map sensitivity outputs;
- latent population and observable-decomposition figures;
- Figure 6 internal simulated-prior checks, grouped holdout and ablation summary;
- Figure 7 qualitative literature consistency checks;
- Kanthale pressure-mapping sensitivity;
- s4 merge/threshold sensitivity;
- shielding, attenuation, spatial-smoothness and OH/TA flow-RTD diagnostics;
- manuscript supplementary summary tables.

The latest reproduce-all summary is stored at:

```text
results/reproduce_all/summary.md
results/reproduce_all/manifest.csv
```

## Frozen Artifacts

The review-ready package requires the generated datasets and model checkpoints to retain the relative paths expected by `configs/reproduce_all.yaml`.

Important frozen artifact groups:

- `data/single_bubble/`: single-bubble low-fidelity maps, surrogate splits and reduced-chemistry sensitivity tables;
- `data/virtual_worlds/`: population-prior worlds and LABP train/validation/test arrays;
- `models/`: trained surrogate, residual-correction and LABP checkpoints;
- `results/`: summary tables and diagnostics;
- `figures/draft/`: generated manuscript and supplementary figures.

Because these artifacts are large, they may be stored in Git LFS or GitHub release assets, but the relative paths must be restored before running `scripts/reproduce_all.py`.

See:

```text
docs/review_artifact_manifest.md
docs/release_artifacts/upload_strategy.md
```

To create the large artifact archive locally:

```bash
bash scripts/package_review_artifacts.sh
```

The current local archive is:

```text
release_artifacts/uss_review_artifacts_v1.tar.gz
release_artifacts/uss_review_artifacts_v1.tar.gz.sha256
```

It should be uploaded as a GitHub Release asset after the source repository is pushed.

## Manuscript Build

Build the Elsevier LaTeX draft:

```bash
cd manuscript/elsarticle
pdflatex -interaction=nonstopmode labp_manuscript.tex
bibtex labp_manuscript
pdflatex -interaction=nonstopmode labp_manuscript.tex
pdflatex -interaction=nonstopmode labp_manuscript.tex
```

The current manuscript PDF is:

```text
manuscript/elsarticle/labp_manuscript.pdf
```

## Data Boundaries

The generated simulation datasets, model checkpoints, extracted literature tables and reproduction scripts are intended to be made available with the public repository/release.

Downloaded publisher PDFs are not redistributed. The repository contains derived literature tables and citation metadata instead. Users should obtain publisher PDFs through the cited DOI or journal sources.

## Reproducibility Notes

- Primary conda environment: `SNN`.
- Environment specification: `environment.yml`.
- Configured random seeds are stored in `configs/*.yaml` and generated grouped-holdout configs under `configs/generated/`.
- `scripts/reproduce_all.py` sets `PYTHONHASHSEED=0`, `MPLBACKEND=Agg` and a fixed `SOURCE_DATE_EPOCH` for child scripts.
- Literature checks use approximate digitization and explicit mapping audits; they are qualitative consistency checks only.

## License

Code and data license files are pending author confirmation before public release.

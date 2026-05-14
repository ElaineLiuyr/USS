# Data and Code Availability Plan

This document prepares the repository and data-release description for the LABP manuscript:

**A simulation-trained latent active bubble population closure for interpreting non-equivalent sonochemical proxy observables**

## Repository Scope

The public repository should contain:

- source code under `src/`;
- runnable scripts under `scripts/`;
- configuration files under `configs/`;
- generated simulation datasets under `data/single_bubble/` and `data/virtual_worlds/`;
- model checkpoints under `models/`;
- manuscript-facing tables and diagnostics under `results/`;
- manually extracted literature tables under `data/literature/`;
- figure-generation outputs under `figures/draft/`;
- manuscript and supplementary draft files under `manuscript/`;
- run logs and implementation notes under `docs/work/`;
- environment specification in `environment.yml`.

The recommended reproduction entry point is:

```bash
conda env create -f environment.yml
conda run -n SNN python scripts/reproduce_all.py --config configs/reproduce_all.yaml
```

The current artifact-mode reproduction refreshes lightweight figures, diagnostics and summary tables. Expensive ODE simulations and neural-network training runs are treated as frozen prerequisites.

For reviewer-facing instructions and the required frozen artifact list, see:

```text
README.md
docs/review_artifact_manifest.md
docs/release_artifacts/upload_strategy.md
docs/release_artifacts/large_artifact_manifest.csv
```

## Data Categories

| Category | Current path | Release plan |
|---|---|---|
| Manually extracted literature tables | `data/literature/*.csv`, `data/literature/extracted/*.csv` | Include in GitHub repository with citation metadata |
| Downloaded publisher PDFs | `docs/references/pdfs/`, `PDF/` if present | Do not redistribute; cite DOI and ask users to download from publishers |
| Single-bubble generated datasets | `data/single_bubble/` | Include in GitHub repository |
| Virtual-world datasets | `data/virtual_worlds/` | Include in GitHub repository |
| Model checkpoints | `models/` | Include in GitHub repository |
| Summary tables | `results/**/*.csv`, `results/**/*.md` | Include in GitHub repository |
| Figures | `figures/draft/*.png`, `figures/draft/*.pdf` | Include in GitHub repository |

## Frozen Artifacts Needed for Artifact-Mode Reproduction

The current `configs/reproduce_all.yaml` checks the following expensive prerequisites:

- `data/single_bubble/dataset_v1_100k_low_fidelity.csv`
- `data/single_bubble/phase_maps_multifrequency.csv`
- `data/single_bubble/high_fidelity_v0.csv`
- `models/residual_correction/residual_correction_v0.joblib`
- `data/virtual_worlds/population_prior_v1_2k/macro_observables.csv`
- `data/virtual_worlds/population_prior_v2_corrected/macro_observables.csv`
- `models/labp_closure/labp_closure_v1_radius.pt`
- `models/labp_closure/labp_closure_v2_formal.pt`

These artifacts should retain the same relative paths in the GitHub repository so that users can clone the repository and run `scripts/reproduce_all.py` directly.

## Repository Layout

```text
USS/
  src/
  scripts/
  configs/
  data/
    literature/
    single_bubble/
    virtual_worlds/
  models/
  results/
  figures/
  manuscript/
  docs/
  environment.yml
```

## Proposed Manuscript Statement

All code and data supporting this study, including source code, configuration files, generated simulation datasets, model checkpoints, extracted literature tables, generated summary tables, figures and reproduction scripts, will be made available at <https://github.com/ElaineLiuyr/USS.git>. Downloaded copyrighted publisher PDFs are not redistributed.

## License Placeholders

- Code license: pending author confirmation. Common choices are MIT or BSD-3-Clause for academic computational code.
- Data license: pending author confirmation. Common choices are CC BY 4.0 for generated data and extracted tables where permitted.
- Repository URL: <https://github.com/ElaineLiuyr/USS.git>.

## Pre-Release Checklist

- [x] Add root README with quick-start reproduction commands.
- [x] Add review artifact manifest with required frozen data/checkpoints.
- [x] Configure GitHub remote.
- [x] Add large-artifact upload strategy and packaging script.
- [x] Generate local review archive and SHA256 file under `release_artifacts/`.
- [x] Run clean-checkout artifact-mode `reproduce_all --check-only` using the local archive.
- [ ] Remove private or machine-specific paths from configs and logs.
- [ ] Confirm that no downloaded copyrighted PDFs are included.
- [ ] Push source repository and upload generated datasets/model checkpoints as GitHub Release assets with the expected relative paths.
- [ ] Add final code license.
- [ ] Add final data license.
- [x] Add final repository URL to the manuscript.
- [x] Run `conda run -n SNN python scripts/reproduce_all.py --config configs/reproduce_all.yaml --check-only` after a clean checkout with the restored local review artifact.
- [x] Update `Data and code availability` in `manuscript/elsarticle/labp_manuscript.tex`.

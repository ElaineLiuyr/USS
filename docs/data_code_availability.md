# Data and Code Availability Plan

This document prepares the repository and data-release description for the LABP manuscript:

**A physics-constrained latent active bubble population model for multi-observable sonochemical activity**

## Repository Scope

The public repository should contain:

- source code under `src/`;
- runnable scripts under `scripts/`;
- configuration files under `configs/`;
- manuscript-facing lightweight tables under `results/`;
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

## Data Categories

| Category | Current path | Release plan |
|---|---|---|
| Manually extracted literature tables | `data/literature/*.csv`, `data/literature/extracted/*.csv` | Include in repository if source copyright allows extracted numeric tables and citation metadata |
| Downloaded publisher PDFs | `docs/references/pdfs/`, `PDF/` if present | Do not redistribute; cite DOI and ask users to download from publishers |
| Single-bubble generated datasets | `data/single_bubble/` | Deposit as Zenodo/OSF archive because files are large and generated |
| Virtual-world datasets | `data/virtual_worlds/` | Deposit as Zenodo/OSF archive because files are large and generated |
| Model checkpoints | `models/` | Deposit as optional archive; repository should include scripts/configs needed to regenerate them |
| Summary tables | `results/**/*.csv`, `results/**/*.md` | Include key lightweight summaries in repository or archive |
| Figures | `figures/draft/*.png`, `figures/draft/*.pdf` | Include final manuscript figures; keep intermediate exploratory figures optional |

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

These artifacts should be packaged in a separate archive with the same relative paths so that users can place them into the repository root and run `scripts/reproduce_all.py`.

## Suggested Archive Layout

```text
labp-release/
  code/
    src/
    scripts/
    configs/
    manuscript/
    docs/
    environment.yml
  data_archive/
    data/single_bubble/
    data/virtual_worlds/
    models/
  results_archive/
    results/
    figures/
```

## Proposed Manuscript Statement

Code, configuration files, extracted literature tables, generated summary tables and lightweight reproduction scripts are available at <https://github.com/ElaineLiuyr/USS.git>. A permanent archive DOI will be added before final submission. Large generated simulation datasets and model checkpoints are excluded from the git repository and will be deposited as accompanying data archives where permitted. Downloaded copyrighted publisher PDFs are not redistributed.

## License and DOI Placeholders

- Code license: pending author confirmation. Common choices are MIT or BSD-3-Clause for academic computational code.
- Data license: pending author confirmation. Common choices are CC BY 4.0 for generated data and extracted tables where permitted.
- Repository URL: <https://github.com/ElaineLiuyr/USS.git>.
- Data archive DOI: `TBD`.

## Pre-Release Checklist

- [ ] Remove private or machine-specific paths from configs and logs.
- [ ] Confirm that no downloaded copyrighted PDFs are included.
- [ ] Confirm that large generated datasets are in the archive, not git history.
- [ ] Add final code license.
- [ ] Add final data license.
- [~] Add final repository URL and archive DOI to the manuscript. Repository URL is set; archive DOI remains pending.
- [ ] Run `conda run -n SNN python scripts/reproduce_all.py --config configs/reproduce_all.yaml` after a clean checkout plus archive restore.
- [x] Update `Data and code availability` in `manuscript/elsarticle/labp_manuscript.tex`.

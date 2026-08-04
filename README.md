# Reviewer data and code package

This repository accompanies the manuscript:

**A latent active-bubble population framework for modeling non-equivalent sonochemical dosimetry signals**

It provides the manuscript submitted for review, frozen simulation data, held-condition outputs, figure provenance, and executable reproducibility checks. The checks below use committed artifacts; model retraining and regeneration of the single-bubble simulations are not required.

## Review package

| Item | File |
|---|---|
| Combined manuscript and Supplementary Information | [manuscript_short_with_supplement.pdf](manuscript_short/manuscript_short_with_supplement.pdf) |
| Main manuscript | [manuscript_short.pdf](manuscript_short/manuscript_short.pdf) · [LaTeX source](manuscript_short/manuscript_short.tex) |
| Supplementary Information | [supplementary_information.pdf](manuscript_short/supplementary_information.pdf) · [LaTeX source](manuscript_short/supplementary_information.tex) |
| Figure provenance | [figure_manifest.json](results/figures/statefree_manuscript_suite/figure_manifest.json) |
| Figure-derived values | [derived_statistics.json](results/figures/statefree_manuscript_suite/derived_statistics.json) |
| Five-seed model comparison | [summary.md](results/labp/statefree_primary_comparison/summary.md) |
| Claim–evidence verification record | [audit.md](results/claim_evidence_reconciliation/audit.md) |

## Quick verification

Create the recorded software environment:

```bash
conda env create -f environment.yml
conda activate SNN
```

Run the dimensional-consistency and target-separation checks:

```bash
python scripts/audit_dimensionless_proxy_references.py
python scripts/audit_statefree_target_separation.py
```

Run the focused tests used for the submitted analysis:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  tests/test_dimensionless_population_integral_model.py \
  tests/test_dimensionless_proxies.py \
  tests/test_energy_budget_units.py \
  tests/test_generator_model_decoupling.py \
  tests/test_statefree_target_separation_audit.py
```

Expected result: both audits report `audit_pass: true`; the focused test suite reports `22 passed, 1 skipped`. The archived claim–evidence review records 16/16 checks as passed.

## Reproduce figures and PDFs

Regenerate the data-dependent panels for Figs. 2–6 and the supplementary distribution figure:

```bash
python scripts/plot_statefree_manuscript_suite.py
python scripts/plot_statefree_supplementary_audit.py
```

Generated figures are written to `manuscript_short/figures/`; their source files and derived panel values are recorded in `results/figures/statefree_manuscript_suite/`.

With a LaTeX installation available, rebuild the main manuscript, Supplementary Information, and combined review PDF:

```bash
python scripts/build_supplement_pdf.py --current-tex --compile --combine
```

## Evidence index

| Manuscript result | Archived data or result |
|---|---|
| Dimensionless response scores (Fig. 2) | [single-bubble response table](data/single_bubble/dataset_v1_100k_low_fidelity.csv) · [normalization audit](results/proxy_normalization/) |
| Shared trends and signal non-equivalence (Fig. 3) | [macro_observables.csv](data/virtual_worlds/population_prior_v3_statefree/macro_observables.csv) |
| Held-condition prediction (Fig. 4) | [five-seed LABP outputs](results/labp/) |
| Architectural comparison (Fig. 5 and Table 3) | [statefree_primary_comparison](results/labp/statefree_primary_comparison/) |
| Bubble-size contributions (Fig. 6) | [radius_observable_decomposition.csv](data/virtual_worlds/population_prior_v3_statefree/radius_observable_decomposition.csv) |
| Supplementary response distributions (Fig. S1) | [macro_observables.csv](data/virtual_worlds/population_prior_v3_statefree/macro_observables.csv) |

## Frozen datasets

| Dataset | Records | Location |
|---|---:|---|
| Single-bubble response table | 100,000 | [`data/single_bubble/`](data/single_bubble/) |
| Virtual-reactor observables | 2,160 | [`population_prior_v3_statefree/`](data/virtual_worlds/population_prior_v3_statefree/) |
| Radius–observable decomposition | 25,920 | [`radius_observable_decomposition.csv`](data/virtual_worlds/population_prior_v3_statefree/radius_observable_decomposition.csv) |
| Radius–state diagnostic decomposition | 129,600 | [`radius_state_decomposition.csv`](data/virtual_worlds/population_prior_v3_statefree/radius_state_decomposition.csv) |
| Five held-condition data splits | 1,440 training, 360 validation, and 360 test cases per split | [`data/virtual_worlds/`](data/virtual_worlds/) |

All data in this repository are simulated. No human, animal, clinical, or personally identifiable data are included. Third-party publisher PDFs are not redistributed.

Repository: <https://github.com/ElaineLiuyr/USS>

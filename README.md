# LABP sonochemical-dosimetry reproducibility package

This repository supports the full-length manuscript:

**A latent active-bubble population framework for modeling non-equivalent sonochemical dosimetry signals**

The manuscript presents a latent active-bubble population (LABP) framework in which an unobserved active-bubble population is coupled to observable-specific SL-, OH-, H$_2$O$_2$- and KI-like response kernels through the LABP population integral. A compact 12-cell LABP model provides the predictive implementation used for held-condition evaluation, and the direct network is its parameter-matched comparator.

The evidence supports an inductive-bias comparison inside one explicitly population-additive simulation prior. It does not independently validate population additivity, identify a physical radius or state distribution, infer populations from measured dosimetry, or calibrate chemical yields.

## Authoritative submission files

- Main source and PDF: `manuscript_short/manuscript_short.tex` and `manuscript_short/manuscript_short.pdf`
- Supplementary source and PDF: `manuscript_short/supplementary_information.tex` and `manuscript_short/supplementary_information.pdf`
- Combined review PDF: `manuscript_short/manuscript_short_with_supplement.pdf`
- Highlights, cover letter and captions: `manuscript_short/highlights.txt`, `manuscript_short/cover_letter.tex` and `manuscript_short/figure_captions.txt`
- Revision summary and claim boundary: `result.md`
- Submission checklist: `manuscript_short/submission_checklist.md`

Historical state-defined targets, 60-cell radius-state models, generator-factor supervision and the earlier benchmark-style figures are superseded and are not evidence for the current manuscript.

## Environment

Create and activate the recorded environment:

```bash
conda env create -f environment.yml
conda activate SNN
```

## Corrected-path audits and tests

Run the dimensional and graph-separation audits:

```bash
python scripts/audit_dimensionless_proxy_references.py
python scripts/audit_statefree_target_separation.py
python scripts/audit_pure_model_positioning.py
python scripts/audit_claim_evidence_reconciliation.py
```

Run the current test suite:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q --ignore=tests/test_supervision_pathway_factorial.py
conda run -n SNN python -m unittest -v tests.test_supervision_pathway_factorial
```

The authoritative audit outputs are under `results/proxy_normalization/`, `results/labp/statefree_primary_comparison/`, `results/claim_evidence_reconciliation/` and `results/simulation_prior_robustness/`.

## Rebuild manuscript figures and PDFs

Regenerate the six main figures and the supplementary integrity figure from recorded data:

```bash
python scripts/plot_statefree_manuscript_suite.py
python scripts/plot_statefree_supplementary_audit.py
```

Figure provenance, panel sources and derived statistics are recorded in:

```text
results/figures/statefree_manuscript_suite/README.md
results/figures/statefree_manuscript_suite/figure_manifest.json
results/figures/statefree_manuscript_suite/derived_statistics.json
```

Compile the authoritative TeX sources and combine the PDFs:

```bash
python scripts/build_supplement_pdf.py --current-tex --compile --combine
```

## Primary artifacts

- Single-bubble reference design: `data/single_bubble/dataset_v1_100k_low_fidelity.csv`
- State-free virtual worlds: `data/virtual_worlds/population_prior_v3_statefree/`
- Clean condition-grouped datasets: `data/virtual_worlds/labp_v3_statefree_condition*/`
- Frozen single-bubble surrogate and reliability model: `models/single_bubble_surrogate/`
- Five-seed compact LABP model and direct-network results: `results/labp/statefree_primary_comparison/`
- Dimensionless proxy implementation: `src/chemistry/dimensionless_proxies.py`
- State-free target boundary: `src/observables/state_free_targets.py`
- Compact LABP model: `src/models/labp_closure.py`

Large frozen artifacts may require Git LFS or a versioned release asset. Preserve the recorded relative paths and SHA-256 identities when packaging them.

## Data and interpretation boundaries

The SL-, OH-, H2O2- and KI-like outputs are dimensionless virtual scoring rules, not photon energy, molar concentrations or reaction rates. In the LABP framework, ``latent'' means that the population is not directly observed or uniquely identifiable from the macroscopic signals; it does not imply recovery of a physical bubble population. The 12 learned cells of the compact LABP model are computational integration coordinates and are not treated as an identified physical radius distribution. Generator-side radius accounting is descriptive and excluded from model supervision.

Downloaded publisher PDFs are not redistributed. The repository contains citation metadata and derived analysis records; readers should obtain publications through the cited DOI or publisher.

## Release actions still required

Before journal submission, archive the exact revision, configurations, frozen checkpoints and generated data under a persistent version identifier or DOI. Confirm the code and data licenses, upload any large release assets, and replace the provisional data-availability wording in the manuscript with the final persistent link.

Public repository: <https://github.com/ElaineLiuyr/USS.git>

# LABP sonochemical dosimetry

Reproducible code and frozen simulation data for latent active-bubble population (LABP) modeling of non-equivalent sonochemical signals.

## Environment

```bash
conda env create -f environment.yml
conda activate SNN
```

## Data

| Dataset | Records | Location |
|---|---:|---|
| Single-bubble response table | 100,000 | [`data/single_bubble/`](data/single_bubble/) |
| Virtual-reactor observables | 2,160 | [`population_prior_v3_statefree/`](data/virtual_worlds/population_prior_v3_statefree/) |
| Radius–observable decomposition | 25,920 | [`radius_observable_decomposition.csv`](data/virtual_worlds/population_prior_v3_statefree/radius_observable_decomposition.csv) |
| Radius–state diagnostic decomposition | 129,600 | [`radius_state_decomposition.csv`](data/virtual_worlds/population_prior_v3_statefree/radius_state_decomposition.csv) |
| Five held-condition data splits | 1,440 training, 360 validation, and 360 test cases per split | [`data/virtual_worlds/`](data/virtual_worlds/) |

Aggregate metrics and frozen model outputs are stored under [`results/`](results/). Data-generation and model configurations are stored under [`configs/`](configs/).

## Verification

Run the dimensional-consistency and target-separation checks:

```bash
python scripts/audit_dimensionless_proxy_references.py
python scripts/audit_statefree_target_separation.py
```

Run the focused test suite:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  tests/test_dimensionless_population_integral_model.py \
  tests/test_dimensionless_proxies.py \
  tests/test_energy_budget_units.py \
  tests/test_generator_model_decoupling.py \
  tests/test_statefree_target_separation_audit.py
```

Expected result: both audits report `audit_pass: true`; the focused test suite reports `22 passed, 1 skipped`.

All included datasets are simulated. No human, animal, clinical, or personally identifiable data are included.

Repository: <https://github.com/ElaineLiuyr/USS>

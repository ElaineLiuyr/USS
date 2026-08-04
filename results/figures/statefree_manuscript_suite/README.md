# State-free manuscript figure suite

All panels use the corrected dimensionless, state-free, radius-only pathway. Diagnostic state columns and generator-factor labels are not read.

## Fig1_statefree_workflow

- Panel a source: src/chemistry/dimensionless_proxies.py and manuscript equations
- Panel a conclusion: Unlike native trajectory integrals are normalized by matching measures before any cross-channel sum.

- Panel b source: configs/labp_v3_statefree_condition.yaml and src/models/labp_closure.py
- Panel b conclusion: The compact LABP model uses a 12-bin nonnegative population integral as its sole output path.

- Panel c source: results/proxy_normalization/statefree_target_separation_audit.json
- Panel c conclusion: The study design connects the fine-grid LABP formulation with a compact 12-cell model across five held-condition splits.

## Fig2_dimensionless_proxy_audit

- Panel a source: data/single_bubble/dataset_v1_100k_low_fidelity.csv; valid rows after canonical Phi-to-Psi-to-Z conversion
- Panel a conclusion: The positive-value 95th percentile is ln(2) for all seven frozen channels by construction.

- Panel b source: same canonical Z fields, Spearman correlations over 99,830 valid trajectories
- Panel b conclusion: Normalization makes scores dimensionless but does not force identical response structure; hot loss is especially distinct.

## Fig3_statefree_target_landscape

- Panel all source: data/virtual_worlds/population_prior_v3_statefree/macro_observables.csv; median over 15 nuisance worlds per reactor-frequency-pressure condition
- Panel all conclusion: The four dimensionless signals have related but non-identical operating maps across reactor templates; inactive zero medians are shown explicitly rather than logged.

## Fig4_statefree_prediction_agreement

- Panel a-d source: five seed-specific results/labp/labp_v3_statefree_condition*/predictions_test.csv files listed by seed_metrics.csv
- Panel a-d conclusion: The compact LABP model generalizes to held-out complete conditions across all four signals, with the widest error and split variability for SL.

## Fig5_statefree_architectural_control

- Panel a source: results/labp/statefree_primary_comparison/seed_metrics.csv
- Panel a conclusion: The compact LABP model has lower aggregate test MAE on all five paired condition splits.

- Panel b source: same paired seed metrics
- Panel b conclusion: The aggregate R2 advantage is positive on all five splits, although smaller and variable.

- Panel c source: results/labp/statefree_primary_comparison/observable_seed_metrics.csv
- Panel c conclusion: The direct-minus-quadrature MAE difference is positive for every signal on average; this is an internal architectural control, not an external benchmark.

## Fig6_statefree_radius_contributions

- Panel a source: data/virtual_worlds/population_prior_v3_statefree/radius_observable_decomposition.csv; observable curves condition on a positive world total
- Panel a conclusion: Signal contribution is more concentrated in large-radius cells than population mass alone.

- Panel b source: same radius fractions; per-world radius at 50 percent cumulative contribution
- Panel b conclusion: OH, H2O2 and KI generally have larger median contributing radii than the population distribution.

- Panel c source: same fractions grouped by frequency; contribution-weighted geometric radius
- Panel c conclusion: The effective contributing radius decreases strongly with increasing frequency.

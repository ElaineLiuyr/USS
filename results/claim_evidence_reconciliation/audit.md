# State-free claim--evidence reconciliation audit

Result: **16/16 claims reconciled**.

Only the dimensionless state-free target audits, clean five-seed paired comparison, generator-side bookkeeping records and disclosed surrogate errors are authoritative. Historical state/factor-supervised and benchmark-style result directories are excluded.

## Claim ledger

| claim_id   | claim                                                                                                  | status   | protocol_id                   | estimate                                                        | supported_scope                                         |
|:-----------|:-------------------------------------------------------------------------------------------------------|:---------|:------------------------------|:----------------------------------------------------------------|:--------------------------------------------------------|
| CE01       | All seven native proxy channels pass matched nondimensionalization and frozen-reference checks         | PASS     | dimensionless_reference_audit | 7/7 channels; 99,830 valid trajectories                         | dimensional closure and transform reproducibility       |
| CE02       | Unlike native dimensions are not combined before channel-wise normalization                            | PASS     | dimensionless_reference_audit | L2T, L4T, L3T and L channels normalized separately              | mathematically defined dimensionless virtual scores     |
| CE03       | Stored targets are invariant to post hoc diagnostic-state mutation                                     | PASS     | statefree_dependency_audit    | maximum target change=0.0; 0 macro rows use state probabilities | removal of the labelled state-to-target loop            |
| CE04       | Primary preparation and training use no generator factor labels or auxiliary factor losses             | PASS     | statefree_dependency_audit    | 0 active factor labels; all factor-loss weights=0               | observable-only forward emulation                       |
| CE05       | The authoritative virtual design contains 2,160 state-free worlds in 144 complete conditions           | PASS     | statefree_dependency_audit    | 144 conditions x 15 nuisance worlds                             | declared simulation-prior design                        |
| CE06       | Five-seed held-condition performance of the population-integral path matches the frozen summary        | PASS     | five_seed_primary             | MAE=0.893 +/- 0.135; R2=0.811 +/- 0.048                         | forward emulation of the frozen virtual targets         |
| CE07       | The capacity-matched direct path is an internal architectural control with matching frozen metrics     | PASS     | paired_architectural_control  | MAE=1.010 +/- 0.116; R2=0.782 +/- 0.040                         | control for the implemented observable calculation path |
| CE08       | The paired integral-path advantage is positive on all five splits under the declared bootstrap         | PASS     | paired_architectural_control  | +0.117 MAE; 95% interval +0.071 to +0.173; 5/5 wins             | repeatable relative inductive bias in the frozen study  |
| CE09       | Both paths use identical condition-disjoint state-free protocols and nearly identical capacity         | PASS     | paired_architectural_control  | 35-parameter difference (0.031%); zero condition overlap        | isolated calculation-path comparison                    |
| CE10       | The four virtual target landscapes are correlated but not rank-equivalent                              | PASS     | virtual_landscape_description | SL ordering reversals=6.7%, 9.2% and 9.1%                       | non-equivalence within the frozen virtual design        |
| CE11       | Generator-side radius accounting closes numerically and remains excluded from supervision              | PASS     | radius_bookkeeping_audit      | maximum macro error 8.26e-13; fraction error 9.99e-16           | bookkeeping of the frozen target generator              |
| CE12       | The duplicate-index radius-export defect is repaired without changing macro targets or trained results | PASS     | radius_bookkeeping_audit      | 2,160 worlds and 25,920 rows repaired; closure restored         | bookkeeping provenance                                  |
| CE13       | The sole model output is a no-bypass integral over non-identifiable computational cells                | PASS     | five_seed_primary             | 12 fixed cells; observable path=integral; all factor losses=0   | one structured forward-emulation framework              |
| CE14       | The upstream frozen surrogate and its large near-zero-tail errors are disclosed                        | PASS     | global_reconciliation         | test mean MAE=1.184; R2=0.919; SL MAE=3.969                     | transparent upstream approximation boundary             |
| CE15       | The manuscript consistently limits inference to forward emulation within one simulation prior          | PASS     | global_reconciliation         | simulation-only; internal control; shared-additivity caveat     | protocol-qualified computational conclusion             |
| CE16       | The submission uses only the corrected evidence registry and satisfies the global claim boundary       | PASS     | global_reconciliation         | 13 required; 9 prohibited fragments                             | current dimensionless/state-free evidence chain         |

## Enforced boundaries

- The result is forward emulation within one population-additive simulation prior.
- The matched direct network is an internal architectural control, not an external benchmark.
- The 12 cells are computational integration coordinates, not an identified radius distribution.
- The virtual scores are dimensionless proxies, not chemical yields or reaction rates.
- The target generator and emulator still share population additivity.

Machine-readable details are in `claim_evidence_ledger.csv`, `protocol_registry.csv`, `baseline_registry.csv` and `integrity.json`.

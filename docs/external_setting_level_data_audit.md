# External Setting-Level Data Audit

Date: 2026-05-14

Purpose: determine whether the current downloaded/core literature corpus contains a strict external setting-level dataset suitable for point-by-point experimental validation of LABP.

## Audit Scope

Files checked:

- `data/literature/kanthale_2008.csv`
- `data/literature/juretic_2015.csv`
- `data/literature/rsc_2025.csv`
- `data/literature/extracted/rsc_2025_reported_correlations.csv`
- `data/literature/extracted/rsc_2025_data_closure_summary.csv`
- `results/literature/*`
- `docs/references/literature_manifest.csv`

The audit asks whether a source provides, at the same experimental setting level:

- frequency, power or pressure, reactor geometry and liquid volume;
- local or calibrated pressure amplitude, or enough information to derive it with low ambiguity;
- raw SL/SCL/OH/H2O2/KI or comparable dosimetry outputs;
- enough calibration metadata to support strict point-by-point external validation rather than normalized trend or ordering checks.

## Summary Table

The compact table is stored at:

`manuscript/supplementary_tables/setting_level_external_audit_v1.csv`

| Source | Available setting/point rows | Available raw observables | Main missing items | Usable role |
|---|---:|---|---|---|
| Kanthale et al. 2008 | 44 digitized points | SL: 22; H2O2: 22 | local pressure, nuclei distribution, optical/chemical calibration, digitization uncertainty | partial point-level normalized trend check |
| Juretic et al. 2015 | 45 digitized points | OH/TA: 45 | local pressure, detailed RTD, nuclei/gas history, reactor coupling | partial point-level ordering/residence check |
| Zhu et al. 2025 | 120 setting rows | SL: 120; SCL: 120 | setting-level KI/I3, ROS and H2O2 raw data; local pressure; nuclei distribution | SL/SCL setting-level table plus summary-statistic correlation check |

## Source-Level Conclusions

### Kanthale et al. 2008

The local table contains point-level digitized SL and H2O2 values across reported acoustic power and frequency. This supports point-level normalized trend checks and pressure-mapping sensitivity analysis. It does not support strict reactor validation because the reported acoustic power must be mapped to virtual pressure amplitude, and local pressure, nuclei distribution and calibration metadata are unavailable.

Current manuscript status:

- keep as normalized trend compatibility check;
- one-point calibration remains a raw-scale diagnostic;
- do not call it a strict setting-level validation.

### Juretic et al. 2015

The local table contains point-level OH/TA values for batch/flow and flow-rate/residence comparisons. This is the strongest external structure check because it tests whether residence-time weighting improves ordering behavior. It still does not constitute full reactor validation because detailed RTD, local pressure, nuclei/gas conditions and coupling calibration are missing.

Current manuscript status:

- keep as batch/flow and residence-time ordering check;
- emphasize that the RTD head is reduced-order and proxy-based;
- avoid calibrated OH yield claims.

### Zhu et al. 2025

The ESI-derived local table provides complete setting-level SL and SCL values for 120 settings. However, setting-level KI/I3, total ROS and H2O2 raw values are not available in the extracted ESI tables; those quantities are used only through reported Fig. 15 correlations. Therefore this source cannot support full multi-observable setting-level validation of LABP.

Current manuscript status:

- keep as summary-statistic correlation model check;
- describe SCL as a correlation-only diagnostic;
- avoid any wording implying all 114/120 settings are validated point-by-point for KI/ROS/H2O2.

## Overall Decision

No complete independent setting-level validation dataset is available in the current core corpus.

The manuscript should therefore remain positioned as:

> a simulation-trained mechanistic closure framework with qualitative external consistency checks,

not as:

> a calibrated predictive model validated point-by-point against real sonochemical reactor data.

## Follow-Up Options

1. Keep current external checks and explicitly state that strict setting-level validation is not claimed.
2. Search for an additional open dataset with setting-level SL/OH/H2O2/KI outputs and enough reactor/acoustic metadata.
3. If no suitable dataset is found, add the need for targeted multi-dosimetry experiments to Limitations and Conclusions.

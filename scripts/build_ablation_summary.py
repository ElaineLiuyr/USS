"""Build the internal validation and ablation evidence summary."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
FIG6_DIR = ROOT / "results/figures/fig6_internal_validation_ablation_v3"
OUTDIR = ROOT / "results/ablations"
SI_DIR = ROOT / "manuscript/supplementary_tables"
OBS = ["SL", "OH", "H2O2", "KI"]


def main() -> None:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    SI_DIR.mkdir(parents=True, exist_ok=True)

    fig6 = pd.read_csv(FIG6_DIR / "internal_validation_summary_table.csv")
    mechanism = pd.read_csv(ROOT / "results/ablations/mechanism_v1/paired_macro_metrics.csv")
    no_shield = pd.read_csv(ROOT / "results/ablations/mechanism_v1/no_shielding_high_attenuation_metrics.csv")
    radius_response = pd.read_csv(ROOT / "results/ablations/mechanism_v1/radius_frequency_response.csv")
    no_energy = pd.read_csv(ROOT / "results/ablations/no_energy/paired_macro_metrics.csv").iloc[0]
    threshold = pd.read_csv(ROOT / "results/ablations/threshold_constraint/paired_macro_metrics.csv").iloc[0]
    free_states = pd.read_csv(ROOT / "results/ablations/free_states/summary_metrics.csv").iloc[0]
    no_rtd = pd.read_csv(ROOT / "results/ablations/no_rtd/no_rtd_metrics.csv")
    no_hf = pd.read_csv(ROOT / "results/ablations/no_hf_correction/status.csv").iloc[0]
    no_hf_peak = pd.read_csv(ROOT / "results/ablations/no_hf_correction/phase_map_peak_shift_summary.csv")
    head_stability = pd.read_csv(ROOT / "results/observables/head_sensitivity/dominant_state_stability.csv")
    head_corr = pd.read_csv(ROOT / "results/observables/head_sensitivity/correlation_distance_summary.csv").iloc[0]
    head_shift = pd.read_csv(ROOT / "results/observables/head_sensitivity/observable_shift_summary.csv")

    claim_table = build_claim_table(
        fig6,
        mechanism,
        no_shield,
        radius_response,
        no_energy,
        threshold,
        free_states,
        no_rtd,
        no_hf,
        no_hf_peak,
        head_stability,
        head_corr,
    )
    claim_table.to_csv(OUTDIR / "summary.csv", index=False)

    summary_md = render_summary_markdown(claim_table, fig6, head_stability, head_corr, head_shift)
    (OUTDIR / "summary.md").write_text(summary_md, encoding="utf-8")

    si_md = render_si_tables(fig6, claim_table, head_stability, head_corr, head_shift)
    (SI_DIR / "internal_validation_sensitivity_v1.md").write_text(si_md, encoding="utf-8")
    fig6.to_csv(SI_DIR / "internal_validation_summary_table_v1.csv", index=False)
    claim_table.to_csv(SI_DIR / "claim_evidence_summary_v1.csv", index=False)
    head_stability.to_csv(SI_DIR / "head_weight_stability_v1.csv", index=False)
    head_shift.to_csv(SI_DIR / "head_weight_shift_summary_v1.csv", index=False)
    pd.DataFrame([head_corr.to_dict()]).to_csv(SI_DIR / "head_weight_correlation_sensitivity_v1.csv", index=False)

    print(f"Wrote {OUTDIR / 'summary.md'}")
    print(f"Wrote {SI_DIR / 'internal_validation_sensitivity_v1.md'}")


def build_claim_table(
    fig6: pd.DataFrame,
    mechanism: pd.DataFrame,
    no_shield: pd.DataFrame,
    radius_response: pd.DataFrame,
    no_energy: pd.Series,
    threshold: pd.Series,
    free_states: pd.Series,
    no_rtd: pd.DataFrame,
    no_hf: pd.Series,
    no_hf_peak: pd.DataFrame,
    head_stability: pd.DataFrame,
    head_corr: pd.Series,
) -> pd.DataFrame:
    lookup = fig6.set_index("entry")
    no_shield_row = mechanism[mechanism["ablation"] == "no_shielding"].iloc[0]
    fixed_row = mechanism[mechanism["ablation"] == "fixed_distribution"].iloc[0]
    high_att = no_shield.loc[(no_shield["attenuation_strength_min"] - 1.0).abs().idxmin()]
    slopes = (
        radius_response.groupby("model")["log_radius_vs_log_frequency_slope"]
        .median()
        .rename("median_radius_frequency_slope")
    )
    stability = head_stability.set_index("observable")["dominant_match_fraction"]
    no_rtd_lookup = no_rtd.set_index("metric")["value"].astype(float)
    no_hf_peak_lookup = no_hf_peak.set_index("observable")

    rows = [
        {
            "claim": "LABP predicts observables while retaining latent decomposition",
            "evidence": (
                f"LABP test log10 MAE {num(lookup.loc['LABP', 'primary_value']):.3f}; "
                f"radius-binned LABP test log10 MAE {num(lookup.loc['LABP + R bins', 'primary_value']):.3f}; "
                "radius-state MAE 0.00149."
            ),
            "interpretation": "The closure can reproduce simulated prior-world observables and latent radius-state targets.",
            "source": "results/figures/fig6_internal_validation_ablation_v3",
            "status": "supports manuscript claim",
        },
        {
            "claim": "Direct prediction alone is not a mechanism",
            "evidence": (
                f"Direct MLP test log10 MAE {num(lookup.loc['Direct MLP', 'primary_value']):.3f}; "
                f"Tree/Pi test log10 MAE {num(lookup.loc['Tree/Pi', 'primary_value']):.3f}; both lack latent decomposition."
            ),
            "interpretation": "Direct models can be competitive predictors, but they cannot attribute observables to hidden bubble states.",
            "source": "results/baselines/summary.md",
            "status": "supports framing against direct ML",
        },
        {
            "claim": "One universal activity scalar is insufficient",
            "evidence": (
                f"Single-scalar test log10 MAE {num(lookup.loc['Single scalar', 'primary_value']):.3f}; "
                f"correlation distance {num(lookup.loc['Single scalar', 'secondary_value']):.3f}."
            ),
            "interpretation": "Compressing response into one scalar loses multi-observable structure.",
            "source": "results/ablations/single_scalar_activity/labp_closure_v1",
            "status": "key support for central hypothesis",
        },
        {
            "claim": "A representative single bubble cannot replace population integration",
            "evidence": f"Representative single-bubble test log10 MAE {num(lookup.loc['Single bubble', 'primary_value']):.3f}.",
            "interpretation": "A single Minnaert-radius response is not sufficient for population-scale magnitude prediction.",
            "source": "results/baselines/single_bubble",
            "status": "supports population integration",
        },
        {
            "claim": "Shielding changes high-drive/high-density response",
            "evidence": (
                f"No-shielding mean paired log10 MAE {mean_obs_mae(no_shield_row):.3f}; "
                "high-attenuation/high-pressure median shifts "
                f"SL/OH/H2O2/KI = {high_att['Y_SL_median_log10_shift']:.3f}/"
                f"{high_att['Y_OH_median_log10_shift']:.3f}/"
                f"{high_att['Y_H2O2_median_log10_shift']:.3f}/"
                f"{high_att['Y_KI_median_log10_shift']:.3f}."
            ),
            "interpretation": "Shielding is a limiting mechanism in strongly driven virtual worlds.",
            "source": "results/ablations/mechanism_v1",
            "status": "supports shielding mechanism",
        },
        {
            "claim": "Dynamic radius redistribution is mechanism-bearing",
            "evidence": (
                f"Fixed-distribution mean paired log10 MAE {mean_obs_mae(fixed_row):.3f}; "
                f"median radius-frequency slope changes from {slopes.loc['full']:.3f} to "
                f"{slopes.loc['fixed_distribution']:.3f}; radius-state MAE 0.0177."
            ),
            "interpretation": "Fixing the radius prior removes the frequency-dependent population response.",
            "source": "results/ablations/mechanism_v1",
            "status": "supports dynamic population prior",
        },
        {
            "claim": "Energy budget primarily controls magnitude in v1",
            "evidence": (
                f"Budget-active fraction {no_energy['budget_active_fraction']:.3f}; no-energy active median shifts "
                f"SL/OH/H2O2/KI = {no_energy['Y_SL_active_median_log10_shift']:.3f}/"
                f"{no_energy['Y_OH_active_median_log10_shift']:.3f}/"
                f"{no_energy['Y_H2O2_active_median_log10_shift']:.3f}/"
                f"{no_energy['Y_KI_active_median_log10_shift']:.3f}; state-fraction MAE ~0."
            ),
            "interpretation": "The current energy cap constrains absolute magnitude without changing state composition.",
            "source": "results/ablations/no_energy",
            "status": "supports energy-budget caveat",
        },
        {
            "claim": "Threshold gate controls latent strong-state composition",
            "evidence": (
                f"Threshold-active fraction {threshold['threshold_active_fraction']:.3f}; active median shifts "
                f"SL/OH/H2O2/KI = {threshold['Y_SL_active_median_log10_shift']:.3f}/"
                f"{threshold['Y_OH_active_median_log10_shift']:.3f}/"
                f"{threshold['Y_H2O2_active_median_log10_shift']:.3f}/"
                f"{threshold['Y_KI_active_median_log10_shift']:.3f}; state-fraction MAE 0.049."
            ),
            "interpretation": "Unlike the energy cap, threshold gating selectively changes latent state composition.",
            "source": "results/ablations/threshold_constraint",
            "status": "supports threshold constraint",
        },
        {
            "claim": "Observable-state interpretation is stable to head-weight perturbations",
            "evidence": (
                "Dominant-state match fractions "
                f"SL/OH/H2O2/KI = {stability.loc['SL']:.3f}/{stability.loc['OH']:.3f}/"
                f"{stability.loc['H2O2']:.3f}/{stability.loc['KI']:.3f}; "
                f"median correlation distance {head_corr['median_corr_frobenius_distance']:.3f}."
            ),
            "interpretation": "The qualitative observable decomposition does not depend on one exact head-weight setting.",
            "source": "results/observables/head_sensitivity",
            "status": "supports sensitivity claim",
        },
        {
            "claim": "Freely learned state labels are not automatically interpretable",
            "evidence": (
                "Free five-component NMF reconstructs scaled log observables with median RMSE "
                f"{free_states['median_reconstruction_rmse_scaled_log_observables']:.4f}, but median "
                f"component-physics cosine is {free_states['median_mean_component_to_physics_cosine']:.3f}, "
                f"state-weight MAE after matching is {free_states['median_state_weight_mae_after_matching']:.3f}, "
                f"ARI vs physics-dominant states is {free_states['median_ari_vs_physics_dominant_state']:.3f}, "
                f"and pairwise free-label ARI is {free_states['median_pairwise_free_label_ari']:.3f}."
            ),
            "interpretation": "Observable reconstruction alone does not identify state-resolved bubble mechanisms without a physics-defined state prior.",
            "source": "results/ablations/free_states",
            "status": "supports physics-defined state prior",
        },
        {
            "claim": "Residence/RTD information is required for Juretic flow OH ordering",
            "evidence": (
                f"Same-amplitude Juretic Fig. 6 pairs: {int(no_rtd_lookup['same_amplitude_pair_count'])}; "
                f"RTD strict ordering accuracy {no_rtd_lookup['rtd_same_amplitude_strict_accuracy']:.3f}; "
                f"no-RTD strict accuracy {no_rtd_lookup['no_rtd_same_amplitude_strict_accuracy']:.3f} "
                f"(tie-aware {no_rtd_lookup['no_rtd_same_amplitude_tie_aware_score']:.3f}); "
                f"Spearman amplitude-only vs OH {no_rtd_lookup['spearman_no_rtd_amplitude_only_vs_OH']:.3f} "
                f"versus residence proxy {no_rtd_lookup['spearman_rtd_residence_only_vs_OH']:.3f}."
            ),
            "interpretation": "An amplitude-only flow head cannot distinguish lower-flow/higher-residence OH enhancement.",
            "source": "results/ablations/no_rtd",
            "status": "supports RTD/proxy flow head",
        },
        {
            "claim": "Reduced-chemistry residual correction can shift single-bubble optima",
            "evidence": (
                f"Residual-correction artifact count {int(no_hf['high_fidelity_artifact_count'])}; status {no_hf['status']}. "
                f"Low-vs-corrected phase-map peaks changed in "
                f"{no_hf_peak_lookup.loc['OH', 'changed_peak_location_fraction']:.3f} of frequency groups for OH "
                f"and {no_hf_peak_lookup.loc['H2O2', 'changed_peak_location_fraction']:.3f} for H2O2; "
                f"median absolute pressure shift is "
                f"{no_hf_peak_lookup.loc['OH', 'median_abs_peak_pressure_shift_MPa']:.3f}/"
                f"{no_hf_peak_lookup.loc['H2O2', 'median_abs_peak_pressure_shift_MPa']:.3f} MPa."
            ),
            "interpretation": "Reduced air-chemistry v0 corrections affect optimum regions, but this remains mechanism sensitivity rather than calibrated yield prediction.",
            "source": "results/ablations/no_hf_correction",
            "status": "supports reduced-chemistry sensitivity work package",
        },
        {
            "claim": "Current evidence is simulation-trained and literature-checked, not a true-population recovery",
            "evidence": "Virtual-world ablations are controlled paired diagnostics; literature data are held out for external model checks.",
            "interpretation": "Claims should remain about an interpretable reduced-order closure, not uniquely recovered real bubble populations.",
            "source": "manuscript/labp_manuscript_draft_v0.md",
            "status": "required limitation",
        },
    ]
    return pd.DataFrame(rows)


def render_summary_markdown(
    claim_table: pd.DataFrame,
    fig6: pd.DataFrame,
    head_stability: pd.DataFrame,
    head_corr: pd.Series,
    head_shift: pd.DataFrame,
) -> str:
    return "\n".join(
        [
            "# Internal Validation and Ablation Evidence Summary",
            "",
            "This file consolidates the internal validation evidence used to support the LABP mechanism claims. It is generated from the existing Figure 6 v3 summary table, paired mechanism ablations, energy/threshold diagnostics, and observable-head sensitivity outputs.",
            "It also includes P1 interpretability/applicability diagnostics for freely learned states, no-RTD flow OH, and reduced-chemistry correction status.",
            "",
            "## Claim-Evidence Table",
            "",
            claim_table.to_markdown(index=False),
            "",
            "## Figure 6 v3 Summary Table",
            "",
            fig6.to_markdown(index=False),
            "",
            "## Observable-Head Weight Sensitivity",
            "",
            "Dominant-state stability under 512 log-uniform head-weight perturbations:",
            "",
            head_stability.to_markdown(index=False),
            "",
            "Correlation-matrix sensitivity:",
            "",
            pd.DataFrame([head_corr.to_dict()]).to_markdown(index=False),
            "",
            "Observable shift sensitivity:",
            "",
            head_shift.to_markdown(index=False),
            "",
            "## Use in Manuscript",
            "",
            "- Use the claim-evidence table to audit whether each major mechanism claim has a numeric support line.",
            "- Do not describe direct ML baselines as failures in observable prediction; their limitation is lack of latent decomposition.",
            "- Describe energy budget and threshold gate separately: the current energy cap is a magnitude constraint, while the threshold gate changes state composition.",
            "- Keep the limitation that virtual-world latent populations are interpretable closures, not unique recovery of true experimental bubble distributions.",
            "",
        ]
    )


def render_si_tables(
    fig6: pd.DataFrame,
    claim_table: pd.DataFrame,
    head_stability: pd.DataFrame,
    head_corr: pd.Series,
    head_shift: pd.DataFrame,
) -> str:
    compact_claims = claim_table[["claim", "evidence", "status"]].copy()
    compact_fig6 = fig6[
        [
            "category",
            "entry",
            "primary_metric",
            "primary_value",
            "secondary_metric",
            "secondary_value",
            "source",
        ]
    ].copy()
    return "\n".join(
        [
            "# Supplementary Internal Validation and Sensitivity Tables v1",
            "",
            "These tables collect the internal validation, ablation and sensitivity evidence supporting Figure 6. They are intended for Supplementary Information rather than main-text placement.",
            "",
            "## Table S1. Claim-Evidence Summary",
            "",
            compact_claims.to_markdown(index=False),
            "",
            "## Table S2. Internal Validation Summary",
            "",
            compact_fig6.to_markdown(index=False),
            "",
            "## Table S3. Observable-Head Dominant-State Stability",
            "",
            head_stability.to_markdown(index=False),
            "",
            "## Table S4. Observable-Head Correlation Sensitivity",
            "",
            pd.DataFrame([head_corr.to_dict()]).to_markdown(index=False),
            "",
            "## Table S5. Observable-Head Magnitude Sensitivity",
            "",
            head_shift.to_markdown(index=False),
            "",
            "Notes: all sensitivity values are from simulated prior worlds. They are used to test qualitative robustness of the mechanism interpretation, not to fit observable-head weights.",
            "",
        ]
    )


def mean_obs_mae(row: pd.Series) -> float:
    return float(sum(row[f"Y_{obs}_paired_log10_mae"] for obs in OBS) / len(OBS))


def num(value: object) -> float:
    return float(pd.to_numeric(value, errors="coerce"))


if __name__ == "__main__":
    main()

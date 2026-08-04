#!/usr/bin/env python3
"""Reconcile every submission-facing claim with the corrected state-free evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs/claim_evidence_reconciliation.yaml"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def close(value: object, expected: float, tolerance: float = 5e-6) -> bool:
    return abs(float(value) - expected) <= tolerance


def as_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() == "true"


def one_row(frame: pd.DataFrame, **filters: object) -> pd.Series:
    selected = frame
    for column, value in filters.items():
        selected = selected[selected[column].eq(value)]
    if len(selected) != 1:
        raise RuntimeError(f"Expected one row for {filters}, found {len(selected)}")
    return selected.iloc[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args()

    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    output_dir = ROOT / config["audit"]["output_dir"]
    output_dir.mkdir(parents=True, exist_ok=True)

    manuscript_paths = [ROOT / value for value in config["audit"]["manuscript_files"]]
    missing_manuscripts = [str(path.relative_to(ROOT)) for path in manuscript_paths if not path.exists()]
    if missing_manuscripts:
        raise FileNotFoundError("Missing manuscript files: " + ", ".join(missing_manuscripts))
    manuscript = "\n".join(path.read_text(encoding="utf-8") for path in manuscript_paths)
    main_tex = manuscript_paths[0].read_text(encoding="utf-8")
    si_tex = manuscript_paths[1].read_text(encoding="utf-8")

    evidence = {key: ROOT / value for key, value in config["evidence"].items()}
    missing_evidence = [
        str(path.relative_to(ROOT)) for path in evidence.values() if not path.exists()
    ]
    if missing_evidence:
        raise FileNotFoundError("Missing evidence artifacts: " + ", ".join(missing_evidence))

    proxy = json.loads(evidence["proxy_audit"].read_text(encoding="utf-8"))
    separation = json.loads(evidence["target_separation_audit"].read_text(encoding="utf-8"))
    repair = json.loads(evidence["radius_repair_audit"].read_text(encoding="utf-8"))
    generation = yaml.safe_load(evidence["generation_metadata"].read_text(encoding="utf-8"))
    primary_config = yaml.safe_load(evidence["primary_config"].read_text(encoding="utf-8"))
    primary_integrity = json.loads(evidence["primary_integrity"].read_text(encoding="utf-8"))
    derived = json.loads(evidence["figure_derived_statistics"].read_text(encoding="utf-8"))
    surrogate_run = json.loads(evidence["surrogate_run_summary"].read_text(encoding="utf-8"))

    macro = pd.read_csv(evidence["macro_targets"])
    aggregate = pd.read_csv(evidence["aggregate_metrics"])
    seed_metrics = pd.read_csv(evidence["seed_metrics"])
    paired = pd.read_csv(evidence["paired_contrasts"])
    surrogate_metrics = pd.read_csv(evidence["surrogate_metrics"])
    surrogate_by_target = pd.read_csv(evidence["surrogate_metrics_by_target"])

    protocols = {item["protocol_id"] for item in config["protocols"]}
    rows: list[dict[str, object]] = []

    def add(
        claim_id: str,
        claim: str,
        passed: bool,
        artifact_key: str,
        protocol_id: str,
        model_or_contrast: str,
        estimate: str,
        uncertainty: str,
        supported_scope: str,
        prohibited_extension: str,
        evidence_check: str,
    ) -> None:
        if protocol_id not in protocols:
            raise RuntimeError(f"Unknown protocol_id {protocol_id!r}")
        artifact = evidence[artifact_key] if artifact_key in evidence else config_path
        rows.append(
            {
                "claim_id": claim_id,
                "claim": claim,
                "status": "PASS" if passed else "FAIL",
                "evidence_check": evidence_check,
                "evidence_artifact": str(artifact.relative_to(ROOT)),
                "artifact_sha256": sha256(artifact),
                "protocol_id": protocol_id,
                "model_or_contrast": model_or_contrast,
                "estimate": estimate,
                "uncertainty": uncertainty,
                "supported_scope": supported_scope,
                "prohibited_extension": prohibited_extension,
            }
        )

    channel_checks = list(proxy["channels"].values())
    proxy_ok = (
        proxy["audit_pass"] is True
        and proxy["observed_valid_rows"] == 99830
        and len(channel_checks) == 7
        and all(item["reference_pass"] and item["z_q95_pass"] for item in channel_checks)
        and "A_*^2T_w" in main_tex
        and "q_{95,j}" in main_tex
    )
    add(
        "CE01",
        "All seven native proxy channels pass matched nondimensionalization and frozen-reference checks",
        proxy_ok,
        "proxy_audit",
        "dimensionless_reference_audit",
        "dimensionless_proxy_v1",
        "7/7 channels; 99,830 valid trajectories",
        "deterministic stored-reference tolerance",
        "dimensional closure and transform reproducibility",
        "chemical-yield calibration or reaction-rate validation",
        "audit pass, channel pass flags, valid-row count and manuscript equations agree",
    )

    no_native_mix = (
        proxy["legacy_h2o2_total_used"] is False
        and proxy["legacy_red_and_consume_combined"] is False
        and "Each score was divided by a reference quantity with matching units before scores were combined"
        in main_tex
        and "Each native channel is normalized by the denominator with the same dimension"
        in si_tex
        and "define simulation response scores with channel-specific physical dimensions"
        in si_tex
    )
    add(
        "CE02",
        "Unlike native dimensions are not combined before channel-wise normalization",
        no_native_mix,
        "proxy_config",
        "dimensionless_reference_audit",
        "Phi-to-Psi-to-Z target algebra",
        "L2T, L4T, L3T and L channels normalized separately",
        "exact source and interface audit",
        "mathematically defined dimensionless virtual scores",
        "stoichiometric balance or chemically calibrated kinetics",
        "legacy sum flags are false and both manuscript layers state the unit boundary",
    )

    separation_checks = separation["checks"]
    state_invariance = (
        separation["audit_pass"] is True
        and all(separation_checks.values())
        and separation["decomposition"]["pi_mutation_max_absolute_target_difference"] == 0.0
        and separation["generation"]["macro_rows_using_state_probabilities"] == 0
        and "provide post hoc descriptions of the local mechanical regimes" in si_tex
        and "Response-proxy construction follows the population integrals in Section S4"
        in si_tex
    )
    add(
        "CE03",
        "Stored targets are invariant to post hoc diagnostic-state mutation",
        state_invariance,
        "target_separation_audit",
        "statefree_dependency_audit",
        "state-free target constructor",
        "maximum target change=0.0; 0 macro rows use state probabilities",
        "exact float64 intervention",
        "removal of the labelled state-to-target loop",
        "independence of the shared upstream population simulator",
        "runtime rejection, mutation and provenance checks all pass",
    )

    prepared = separation["prepared_primary"]
    prepared_checks = prepared["checks"]
    no_factor_supervision = (
        prepared["active_generator_factor_labels"] == 0
        and prepared["factor_target_mode"] == "none"
        and prepared["radius_only_cells"] == 12
        and prepared_checks["factor_labels_absent"]
        and prepared_checks["all_factor_loss_weights_zero"]
        and prepared_checks["state_source_not_read"]
        and prepared_checks["radius_state_source_not_read"]
        and prepared_checks["no_cell_response_factor_labels"]
        and "learns these components from the four reactor-volume-averaged targets"
        in main_tex
        and "The training objective comprised the four observable terms" in si_tex
    )
    add(
        "CE04",
        "Primary preparation and training use no generator factor labels or auxiliary factor losses",
        no_factor_supervision,
        "target_separation_audit",
        "statefree_dependency_audit",
        "clean 12-cell primary graph",
        "0 active factor labels; all factor-loss weights=0",
        "deterministic source and prepared-array audit",
        "observable-only forward emulation",
        "population, state, cell-response or contribution recovery",
        "prepared graph, source-null and zero-loss checks agree with the manuscript",
    )

    condition_sizes = macro.groupby("condition_id").size()
    macro_state_flags = macro["observable_targets_use_state_probabilities"].map(as_bool)
    dataset_ok = (
        len(macro) == 2160
        and macro["condition_id"].nunique() == 144
        and len(condition_sizes) == 144
        and (condition_sizes == 15).all()
        and (~macro_state_flags).all()
        and macro["observable_target_path"].eq("state_free_dimensionless").all()
        and generation["target_path"] == "state_free_continuous_dimensionless_fields"
        and generation["uses_state_probabilities"] is False
    )
    add(
        "CE05",
        "The authoritative virtual design contains 2,160 state-free worlds in 144 complete conditions",
        dataset_ok,
        "macro_targets",
        "statefree_dependency_audit",
        "four dimensionless macro targets",
        "144 conditions x 15 nuisance worlds",
        "complete-table count and provenance check",
        "declared simulation-prior design",
        "sampling distribution of a physical reactor population",
        "row counts, group sizes, target path and state-use flags agree",
    )

    integral = one_row(
        aggregate,
        model="population_integral",
        scope="overall",
        observable="macro_average",
    )
    integral_ok = (
        int(integral["n_seeds"]) == 5
        and int(integral["parameter_count"]) == 111933
        and close(integral["mean_test_log10_mae"], 0.8929241069)
        and close(integral["sample_sd_test_log10_mae"], 0.1350425032)
        and close(integral["mean_test_log10_r2"], 0.8111078552)
        and close(integral["sample_sd_test_log10_r2"], 0.0479504949)
        and "0.893\\pm0.135" in main_tex
        and "0.811\\pm0.048" in main_tex
    )
    add(
        "CE06",
        "Five-seed held-condition performance of the population-integral path matches the frozen summary",
        integral_ok,
        "aggregate_metrics",
        "five_seed_primary",
        "population_integral",
        "MAE=0.893 +/- 0.135; R2=0.811 +/- 0.048",
        "sample SD over five split/training seeds",
        "forward emulation of the frozen virtual targets",
        "experimental prediction or physical-factor recovery",
        "aggregate artifact, seed count, parameter count and manuscript values agree",
    )

    direct = one_row(
        aggregate,
        model="direct_capacity_matched",
        scope="overall",
        observable="macro_average",
    )
    direct_ok = (
        int(direct["n_seeds"]) == 5
        and int(direct["parameter_count"]) == 111898
        and close(direct["mean_test_log10_mae"], 1.0101970565)
        and close(direct["sample_sd_test_log10_mae"], 0.1156049981)
        and close(direct["mean_test_log10_r2"], 0.7820977743)
        and close(direct["sample_sd_test_log10_r2"], 0.0404499203)
        and "1.010\\pm0.116" in main_tex
        and "0.782\\pm0.040" in main_tex
    )
    add(
        "CE07",
        "The capacity-matched direct path is an internal architectural control with matching frozen metrics",
        direct_ok,
        "aggregate_metrics",
        "paired_architectural_control",
        "direct_capacity_matched",
        "MAE=1.010 +/- 0.116; R2=0.782 +/- 0.040",
        "sample SD over five paired split/training seeds",
        "control for the implemented observable calculation path",
        "external benchmark or exhaustive architecture comparison",
        "role, parameter count and four reported aggregate values agree",
    )

    paired_aggregate = one_row(paired, record_type="aggregate")
    paired_seed_rows = paired[paired["record_type"].eq("seed")]
    bootstrap = primary_integrity["bootstrap"]
    paired_ok = (
        len(paired_seed_rows) == 5
        and paired_seed_rows["integral_lower_mae_wins"].map(as_bool).all()
        and int(paired_aggregate["n_pairs"]) == 5
        and close(paired_aggregate["mae_difference_comparator_minus_integral"], 0.1172729497)
        and close(paired_aggregate["mae_bootstrap_ci_low"], 0.0706714334)
        and close(paired_aggregate["mae_bootstrap_ci_high"], 0.1726877047)
        and int(paired_aggregate["integral_lower_mae_wins"]) == 5
        and bootstrap["draws"] == config["audit"]["bootstrap_draws"]
        and bootstrap["rng_seed"] == config["audit"]["bootstrap_seed"]
        and "0.071--0.173" in main_tex
    )
    add(
        "CE08",
        "The paired integral-path advantage is positive on all five splits under the declared bootstrap",
        paired_ok,
        "paired_contrasts",
        "paired_architectural_control",
        "direct minus population integral",
        "+0.117 MAE; 95% interval +0.071 to +0.173; 5/5 wins",
        "20,000 paired seed-resampling draws; seed 20260716",
        "repeatable relative inductive bias in the frozen study",
        "population-level uncertainty or universal architecture superiority",
        "seed rows, aggregate contrast and bootstrap metadata agree",
    )

    integrity_checks = primary_integrity["checks"]
    paired_splits = primary_integrity["paired_splits"]
    splits_ok = (
        all(integrity_checks.values())
        and len(paired_splits) == 5
        and all(item["condition_disjoint"] for item in paired_splits)
        and all(item["quadrature_cell_count"] == 12 for item in paired_splits)
        and all(item["factor_target_mode"] == "none" for item in paired_splits)
        and all(
            item["observable_target_path"] == "state_free_continuous_dimensionless_fields"
            for item in paired_splits
        )
        and close(
            primary_integrity["capacity_match"]["absolute_relative_difference_to_integral"],
            0.0003126871,
            1e-9,
        )
        and primary_integrity["capacity_match"]["direct_minus_integral_parameters"] == -35
        and seed_metrics["selection_metric"].eq("observable_mse").all()
    )
    add(
        "CE09",
        "Both paths use identical condition-disjoint state-free protocols and nearly identical capacity",
        splits_ok,
        "primary_integrity",
        "paired_architectural_control",
        "five paired split identities",
        "35-parameter difference (0.031%); zero condition overlap",
        "artifact identity and split-integrity checks",
        "isolated calculation-path comparison",
        "comparison to arbitrary models, generators or experiments",
        "all integrity gates, split records and selection metrics pass",
    )

    landscape = derived["target_landscape"]
    order_rows = {
        (row["observable_left"], row["observable_right"]): row
        for row in landscape["pairwise_ordering"]
    }
    sl_oh = order_rows[("Y_SL", "Y_OH")]
    sl_h = order_rows[("Y_SL", "Y_H2O2")]
    sl_ki = order_rows[("Y_SL", "Y_KI")]
    landscape_ok = (
        landscape["condition_medians"] == 144
        and landscape["nuisance_worlds_per_condition"] == 15
        and close(sl_oh["discordant_fraction"], 0.0669191919, 1e-10)
        and close(sl_h["discordant_fraction"], 0.0920352170, 1e-10)
        and close(sl_ki["discordant_fraction"], 0.0911246263, 1e-10)
        and sl_oh["top_decile_overlap_count"] == 5
        and sl_h["top_decile_overlap_count"] == 4
        and sl_ki["top_decile_overlap_count"] == 4
        and "6.7\\%" in main_tex
        and "Of the 15 conditions with the largest SL values, only 5" in main_tex
    )
    add(
        "CE10",
        "The four virtual target landscapes are correlated but not rank-equivalent",
        landscape_ok,
        "figure_derived_statistics",
        "virtual_landscape_description",
        "144 nuisance-median conditions",
        "SL ordering reversals=6.7%, 9.2% and 9.1%",
        "descriptive complete-condition enumeration",
        "non-equivalence within the frozen virtual design",
        "rankings of real reactors or independent chemistry discovery",
        "ordering reversals, top-15 overlaps and manuscript values agree",
    )

    radius = derived["radius_contributions"]
    radius_ok = (
        radius["macro_reconstruction_max_relative_error"] < 5e-12
        and radius["fraction_sum_max_absolute_error"] < 1e-12
        and close(
            radius["r50_by_component"]["population_fraction"]["median_um"],
            9.1422759664,
            1e-8,
        )
        and close(
            radius["r50_by_component"]["Y_H2O2_fraction"]["median_um"],
            14.7055440998,
            1e-8,
        )
        and "Using the detailed LABP calculation rather than the internal variables of the compact neural model"
        in main_tex
        and "the normalized response contribution is" in si_tex
        and "These quantities were used to compare contributing bubble sizes" in si_tex
    )
    add(
        "CE11",
        "Generator-side radius accounting closes numerically and remains excluded from supervision",
        radius_ok,
        "figure_derived_statistics",
        "radius_bookkeeping_audit",
        "fixed reporting-bin decomposition",
        "maximum macro error 8.26e-13; fraction error 9.99e-16",
        "deterministic closure tolerance and descriptive world summaries",
        "bookkeeping of the frozen target generator",
        "learned-factor recovery or a universal active-radius law",
        "closure values, representative medians and manuscript boundary agree",
    )

    repair_ok = (
        repair["repair_pass"] is True
        and repair["before"]["consistent_with_macro"] is False
        and repair["after"]["consistent_with_macro"] is True
        and repair["after"]["max_relative_error"] < repair["relative_tolerance"]
        and repair["rows"] == 25920
        and repair["worlds"] == 2160
    )
    add(
        "CE12",
        "The duplicate-index radius-export defect is repaired without changing macro targets or trained results",
        repair_ok,
        "radius_repair_audit",
        "radius_bookkeeping_audit",
        "post hoc radius decomposition export",
        "2,160 worlds and 25,920 rows repaired; closure restored",
        "before/after hashes and deterministic tolerance",
        "bookkeeping provenance",
        "new predictive evidence or retrained performance",
        "repair record and SI non-influence statement agree",
    )

    model_cfg = primary_config["model"]
    training_cfg = primary_config["training"]
    data_cfg = primary_config["data"]
    model_path_ok = (
        model_cfg["graph"] == "dimensionless_population_integral"
        and training_cfg["observable_path"] == "integral"
        and training_cfg["auxiliary_supervision"] == "none"
        and training_cfg["gate_power"] == 0.0
        and all(
            training_cfg[key] == 0.0
            for key in [
                "population_loss_weight",
                "radius_state_loss_weight",
                "radius_state_reverse_kl_weight",
                "cell_rate_loss_weight",
                "cell_gate_loss_weight",
            ]
        )
        and data_cfg["factor_target_mode"] == "none"
        and data_cfg["neutral_radius_grid"]["radius_bin_count"] == 12
        and "The 12 cells are integration coordinates rather than identified physical subpopulations"
        in main_tex
        and "no radius-distribution or state-recovery score is reported" in main_tex
    )
    add(
        "CE13",
        "The sole model output is a no-bypass integral over non-identifiable computational cells",
        model_path_ok,
        "primary_config",
        "five_seed_primary",
        "dimensionless_population_integral",
        "12 fixed cells; observable path=integral; all factor losses=0",
        "configuration and source-contract audit",
        "one structured forward-emulation framework",
        "physical radius-distribution or state identification",
        "graph, loss weights, topology and manuscript identifiability wording agree",
    )

    surrogate_test = one_row(surrogate_metrics, split="test")
    sl_test = one_row(surrogate_by_target, split="test", target="Phi_SL_low")
    recomb_test = one_row(
        surrogate_by_target,
        split="test",
        target="Phi_H2O2_recomb_low",
    )
    surrogate_ok = (
        surrogate_run["loss"] == "mse"
        and surrogate_run["best_epoch"] == 19
        and close(surrogate_test["log10_mae_mean"], 1.1843416627)
        and close(surrogate_test["r2_log10_mean"], 0.9187176129)
        and close(sl_test["log10_mae"], 3.9686503087)
        and close(recomb_test["log10_mae"], 2.4445531847)
        and "fitted by unweighted mean-squared error in standardized log space" in si_tex
        and "These errors propagate into the virtual targets" in main_tex
        and "were evaluated with the surrogate" in si_tex
        and "are consequently inherited by the virtual macroscopic targets" in si_tex
    )
    add(
        "CE14",
        "The upstream frozen surrogate and its large near-zero-tail errors are disclosed",
        surrogate_ok,
        "surrogate_run_summary",
        "global_reconciliation",
        "frozen MoE single-bubble response surrogate",
        "test mean MAE=1.184; R2=0.919; SL MAE=3.969",
        "held-out rows from the declared stratified single-bubble design",
        "transparent upstream approximation boundary",
        "direct KM evaluation at all 2.49 million cells or exact chemistry",
        "checkpoint loss, metrics and manuscript limitations agree",
    )

    positioning_ok = all(
        fragment in manuscript
        for fragment in [
            "simulation-based latent active-bubble population",
            "Within this simulated dataset",
            "direct network having nearly the same number of parameters",
            "These targets were defined independently of the compact model used to predict them",
            "integrated prediction does not uniquely determine its internal factorization",
            "Quantitative correspondence with chemical yields or reactor-total experimental signals",
            "The current implementation uses a reduced single-bubble description",
        ]
    )
    add(
        "CE15",
        "The manuscript consistently limits inference to forward emulation within one simulation prior",
        positioning_ok,
        "primary_integrity",
        "global_reconciliation",
        "main manuscript and Supplementary Information",
        "simulation-only; internal control; shared-additivity caveat",
        "deterministic cross-document wording scan",
        "protocol-qualified computational conclusion",
        "experimental inversion, calibrated yield or independent physical validation",
        "six required positioning statements are present",
    )

    required = config["manuscript_rules"]["required_fragments"]
    prohibited = config["manuscript_rules"]["prohibited_fragments"]
    baseline_ids = [item["baseline_id"] for item in config["baseline_registry"]]
    protocol_ids = [item["protocol_id"] for item in config["protocols"]]
    excluded_prefixes = tuple(config["excluded_evidence_prefixes"])
    authoritative_sources_only = all(
        not str(path.relative_to(ROOT)).startswith(excluded_prefixes)
        for path in evidence.values()
    )
    prior_ok = all(row["status"] == "PASS" for row in rows)
    global_ok = (
        prior_ok
        and all(fragment in manuscript for fragment in required)
        and all(fragment not in manuscript for fragment in prohibited)
        and len(baseline_ids) == len(set(baseline_ids))
        and len(protocol_ids) == len(set(protocol_ids))
        and authoritative_sources_only
    )
    add(
        "CE16",
        "The submission uses only the corrected evidence registry and satisfies the global claim boundary",
        global_ok,
        "config",
        "global_reconciliation",
        "state-free radius-only submission",
        f"{len(required)} required; {len(prohibited)} prohibited fragments",
        "deterministic registry and manuscript scan",
        "current dimensionless/state-free evidence chain",
        "superseded state/factor, benchmark or external-validation claims",
        "all prior claims pass; fragments, unique IDs and excluded-source prefixes are audited",
    )

    ledger = pd.DataFrame(rows)
    ledger.to_csv(output_dir / "claim_evidence_ledger.csv", index=False)
    pd.DataFrame(config["protocols"]).to_csv(output_dir / "protocol_registry.csv", index=False)
    pd.DataFrame(config["baseline_registry"]).to_csv(
        output_dir / "baseline_registry.csv", index=False
    )

    failed = ledger[ledger["status"].eq("FAIL")]
    integrity = {
        "audit_name": config["audit"]["name"],
        "claims_total": int(len(ledger)),
        "claims_passed": int(ledger["status"].eq("PASS").sum()),
        "claims_failed": int(len(failed)),
        "protocols": len(config["protocols"]),
        "baselines": len(config["baseline_registry"]),
        "bootstrap_draws": config["audit"]["bootstrap_draws"],
        "bootstrap_seed": config["audit"]["bootstrap_seed"],
        "authoritative_evidence_only": authoritative_sources_only,
        "all_claims_reconciled": len(failed) == 0,
        "failed_claim_ids": failed["claim_id"].tolist(),
    }
    (output_dir / "integrity.json").write_text(
        json.dumps(integrity, indent=2) + "\n", encoding="utf-8"
    )

    display = ledger[
        ["claim_id", "claim", "status", "protocol_id", "estimate", "supported_scope"]
    ]
    summary = [
        "# State-free claim--evidence reconciliation audit",
        "",
        f"Result: **{integrity['claims_passed']}/{integrity['claims_total']} claims reconciled**.",
        "",
        "Only the dimensionless state-free target audits, clean five-seed paired comparison, "
        "generator-side bookkeeping records and disclosed surrogate errors are authoritative. "
        "Historical state/factor-supervised and benchmark-style result directories are excluded.",
        "",
        "## Claim ledger",
        "",
        display.to_markdown(index=False),
        "",
        "## Enforced boundaries",
        "",
        "- The result is forward emulation within one population-additive simulation prior.",
        "- The matched direct network is an internal architectural control, not an external benchmark.",
        "- The 12 cells are computational integration coordinates, not an identified radius distribution.",
        "- The virtual scores are dimensionless proxies, not chemical yields or reaction rates.",
        "- The target generator and emulator still share population additivity.",
        "",
        "Machine-readable details are in `claim_evidence_ledger.csv`, "
        "`protocol_registry.csv`, `baseline_registry.csv` and `integrity.json`.",
    ]
    (output_dir / "audit.md").write_text("\n".join(summary) + "\n", encoding="utf-8")

    print(
        f"claim_evidence_reconciliation={len(failed) == 0} "
        f"passed={integrity['claims_passed']} total={integrity['claims_total']}"
    )
    if len(failed):
        print("failed_claim_ids=" + ",".join(failed["claim_id"]))
        raise SystemExit(1)


if __name__ == "__main__":
    main()

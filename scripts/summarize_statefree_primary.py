"""Audit and summarize paired state-free architectural-control runs.

The comparison is the observable-only, radius-only population-integral model
against the parameter-count-matched direct model on the same five seed-specific,
condition-disjoint splits. Historical same-scaffold runs trained with the old
60-cell radius-state topology are explicitly excluded.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SEEDS = (20260715, 20260716, 20260717, 20260718, 20260719)
OBSERVABLES = ("Y_SL", "Y_OH", "Y_H2O2", "Y_KI")


@dataclass(frozen=True)
class ModelSpec:
    key: str
    label: str
    role: str
    graph: str


MODEL_SPECS = (
    ModelSpec(
        key="population_integral",
        label="P0 radius-only population integral",
        role="proposed_architecture",
        graph=(
            "descriptors -> learned dimensionless population, radius mass, and "
            "radius-cell response factors -> nonnegative population integral -> observables"
        ),
    ),
    ModelSpec(
        key="direct_capacity_matched",
        label="capacity-matched direct",
        role="primary_architectural_control",
        graph="descriptors -> capacity-matched nonlinear direct observable head",
    ),
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output-dir",
        default="results/labp/statefree_primary_comparison",
    )
    parser.add_argument("--bootstrap-draws", type=int, default=20_000)
    parser.add_argument("--bootstrap-seed", type=int, default=20260716)
    args = parser.parse_args()
    if args.bootstrap_draws <= 0:
        raise ValueError("--bootstrap-draws must be positive")

    seed_rows: list[dict[str, Any]] = []
    observable_rows: list[dict[str, Any]] = []
    run_audits: list[dict[str, Any]] = []
    split_audits: list[dict[str, Any]] = []

    for seed in SEEDS:
        data_dir = dataset_directory(seed)
        transform_path = data_dir / "transforms.json"
        transforms = read_json(transform_path)
        dataset_identity = dataset_split_identity(data_dir)
        split_audit = audit_dataset_split(seed, data_dir, transforms, dataset_identity)
        split_audits.append(split_audit)

        reference_truth: pd.DataFrame | None = None
        for spec in MODEL_SPECS:
            result_dir = result_directory(seed, spec.key)
            metrics = pd.read_csv(require_file(result_dir / "metrics.csv"))
            by_observable = pd.read_csv(
                require_file(result_dir / "metrics_by_observable.csv")
            )
            run_path = require_file(result_dir / "run_summary.json")
            run = read_json(run_path)
            predictions = pd.read_csv(
                require_file(result_dir / "predictions_all_splits.csv")
            )

            test = exactly_one(metrics.loc[metrics["split"].eq("test")], result_dir)
            run_seed = int(run["seed"])
            if run_seed != seed:
                raise AssertionError(
                    f"{run_path}: run seed {run_seed} does not match expected {seed}"
                )
            if spec.key == "direct_capacity_matched":
                declared_data_dir = normalize_relative_path(run["data_dir"])
                expected_data_dir = normalize_relative_path(data_dir.relative_to(ROOT))
                if declared_data_dir != expected_data_dir:
                    raise AssertionError(
                        f"{run_path}: data_dir {declared_data_dir!r} != {expected_data_dir!r}"
                    )

            prediction_identity = prediction_split_identity(predictions)
            predictions_match_dataset = prediction_identity == dataset_identity
            if not predictions_match_dataset:
                raise AssertionError(
                    f"{result_dir}: prediction row/split identity does not match dataset"
                )

            truth = observable_truth_frame(predictions)
            if reference_truth is None:
                reference_truth = truth
                truth_max_abs_difference = 0.0
            else:
                truth_max_abs_difference = compare_truth(reference_truth, truth)
                if truth_max_abs_difference != 0.0:
                    raise AssertionError(
                        f"{result_dir}: paired observable truths differ by "
                        f"{truth_max_abs_difference:.17g} log10 units"
                    )

            parameter_count = int(run["parameter_count"])
            seed_rows.append(
                {
                    "seed": seed,
                    "model": spec.key,
                    "label": spec.label,
                    "role": spec.role,
                    "data_dir": relative(data_dir),
                    "result_dir": relative(result_dir),
                    "parameter_count": parameter_count,
                    "best_epoch": int(run["best_epoch"]),
                    "selection_metric": str(run["selection_metric"]),
                    "test_rows": int(test["rows"]),
                    "test_conditions": int(test["conditions"]),
                    "test_log10_mae": float(test["obs_log10_mae_mean"]),
                    "test_log10_rmse": float(test["obs_log10_rmse_mean"]),
                    "test_log10_r2": float(test["obs_r2_mean"]),
                }
            )

            test_observables = by_observable.loc[
                by_observable["split"].eq("test")
            ].copy()
            observed = tuple(test_observables["observable"].astype(str))
            if set(observed) != set(OBSERVABLES) or len(observed) != len(OBSERVABLES):
                raise AssertionError(
                    f"{result_dir}: expected one test row for each {OBSERVABLES}, got {observed}"
                )
            for observable in OBSERVABLES:
                row = exactly_one(
                    test_observables.loc[test_observables["observable"].eq(observable)],
                    result_dir,
                )
                observable_rows.append(
                    {
                        "seed": seed,
                        "model": spec.key,
                        "label": spec.label,
                        "role": spec.role,
                        "observable": observable,
                        "test_log10_mae": float(row["log10_mae"]),
                        "test_log10_rmse": float(row["log10_rmse"]),
                        "test_log10_r2": float(row["r2_log10"]),
                    }
                )

            run_audits.append(
                {
                    "seed": seed,
                    "model": spec.key,
                    "role": spec.role,
                    "data_dir": relative(data_dir),
                    "result_dir": relative(result_dir),
                    "run_summary": relative(run_path),
                    "parameter_count": parameter_count,
                    "declared_graph": run.get(
                        "training_graph", run.get("graph", spec.graph)
                    ),
                    "selection_metric": run["selection_metric"],
                    "run_seed_matches_split_seed": run_seed == seed,
                    "prediction_split_identity_sha256": prediction_identity,
                    "predictions_match_dataset_split": predictions_match_dataset,
                    "paired_truth_max_abs_difference_log10": truth_max_abs_difference,
                    "factor_target_mode_from_dataset": transforms["factor_target_mode"],
                    "observable_target_path_from_dataset": transforms[
                        "observable_target_path"
                    ],
                    "observable_targets_use_state_probabilities_from_dataset": transforms[
                        "observable_targets_use_state_probabilities"
                    ],
                    "source_integral_reconstruction_from_dataset": transforms[
                        "source_integral_max_relative_error"
                    ],
                    "auxiliary_supervision_from_run": run.get(
                        "auxiliary_supervision", "not_present_direct_only_model"
                    ),
                }
            )

    seed_metrics = pd.DataFrame(seed_rows).sort_values(["seed", "model"])
    observable_seed_metrics = pd.DataFrame(observable_rows).sort_values(
        ["seed", "model", "observable"]
    )
    aggregate_metrics = make_aggregate_metrics(seed_metrics, observable_seed_metrics)
    paired_contrasts = make_paired_contrasts(
        seed_metrics,
        draws=args.bootstrap_draws,
        bootstrap_seed=args.bootstrap_seed,
    )
    integrity = make_integrity_report(
        seed_metrics=seed_metrics,
        run_audits=run_audits,
        split_audits=split_audits,
        bootstrap_draws=args.bootstrap_draws,
        bootstrap_seed=args.bootstrap_seed,
    )

    output = ROOT / args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    # Remove filenames emitted by the superseded 60-cell aggregation so that a
    # reader cannot accidentally mix them with the radius-only audit.
    for stale_name in ("observable_metrics.csv", "paired_summary.csv"):
        (output / stale_name).unlink(missing_ok=True)
    seed_metrics.to_csv(output / "seed_metrics.csv", index=False)
    aggregate_metrics.to_csv(output / "aggregate_metrics.csv", index=False)
    paired_contrasts.to_csv(output / "paired_contrasts.csv", index=False)
    observable_seed_metrics.to_csv(output / "observable_seed_metrics.csv", index=False)
    (output / "integrity.json").write_text(
        json.dumps(integrity, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    summary = render_summary(
        seed_metrics=seed_metrics,
        aggregate_metrics=aggregate_metrics,
        paired_contrasts=paired_contrasts,
        integrity=integrity,
        bootstrap_draws=args.bootstrap_draws,
        bootstrap_seed=args.bootstrap_seed,
    )
    (output / "summary.md").write_text(summary, encoding="utf-8")
    print(summary, end="")


def result_directory(seed: int, model: str) -> Path:
    if model == "population_integral":
        suffix = "" if seed == 20260716 else f"_seed{seed}"
        return ROOT / f"results/labp/labp_v3_statefree_condition{suffix}"
    if model == "direct_capacity_matched":
        return ROOT / f"results/labp/labp_v3_statefree_direct_matched_seed{seed}"
    raise KeyError(model)


def dataset_directory(seed: int) -> Path:
    suffix = "" if seed == 20260716 else f"_seed{seed}"
    return ROOT / f"data/virtual_worlds/labp_v3_statefree_condition{suffix}"


def historical_same_scaffold_directory(seed: int) -> Path:
    suffix = "" if seed == 20260716 else f"_seed{seed}"
    return ROOT / f"results/labp/labp_v3_statefree_condition_direct{suffix}"


def make_aggregate_metrics(
    seed_metrics: pd.DataFrame, observable_seed_metrics: pd.DataFrame
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for spec in MODEL_SPECS:
        overall = seed_metrics.loc[seed_metrics["model"].eq(spec.key)]
        rows.append(aggregate_row(spec, "overall", "macro_average", overall))
        for observable in OBSERVABLES:
            group = observable_seed_metrics.loc[
                observable_seed_metrics["model"].eq(spec.key)
                & observable_seed_metrics["observable"].eq(observable)
            ]
            rows.append(aggregate_row(spec, "observable", observable, group))
    return pd.DataFrame(rows)


def aggregate_row(
    spec: ModelSpec, scope: str, observable: str, frame: pd.DataFrame
) -> dict[str, Any]:
    if len(frame) != len(SEEDS):
        raise AssertionError(
            f"{spec.key}/{observable}: expected {len(SEEDS)} seeds, got {len(frame)}"
        )
    parameter_count: int | None
    if "parameter_count" in frame:
        unique_counts = frame["parameter_count"].unique()
        parameter_count = int(unique_counts[0]) if len(unique_counts) == 1 else None
    else:
        parameter_count = None
    return {
        "model": spec.key,
        "label": spec.label,
        "role": spec.role,
        "scope": scope,
        "observable": observable,
        "n_seeds": len(frame),
        "parameter_count": parameter_count,
        "mean_test_log10_mae": float(frame["test_log10_mae"].mean()),
        "sample_sd_test_log10_mae": float(frame["test_log10_mae"].std(ddof=1)),
        "mean_test_log10_rmse": float(frame["test_log10_rmse"].mean()),
        "sample_sd_test_log10_rmse": float(frame["test_log10_rmse"].std(ddof=1)),
        "mean_test_log10_r2": float(frame["test_log10_r2"].mean()),
        "sample_sd_test_log10_r2": float(frame["test_log10_r2"].std(ddof=1)),
    }


def make_paired_contrasts(
    seed_metrics: pd.DataFrame, *, draws: int, bootstrap_seed: int
) -> pd.DataFrame:
    pivot = seed_metrics.pivot(index="seed", columns="model")
    rng = np.random.default_rng(bootstrap_seed)
    sampled_indices = rng.integers(0, len(SEEDS), size=(draws, len(SEEDS)))
    rows: list[dict[str, Any]] = []
    for comparator, role in (
        ("direct_capacity_matched", "primary_architectural_control"),
    ):
        mae_p0 = pivot["test_log10_mae"]["population_integral"].to_numpy(float)
        mae_direct = pivot["test_log10_mae"][comparator].to_numpy(float)
        r2_p0 = pivot["test_log10_r2"]["population_integral"].to_numpy(float)
        r2_direct = pivot["test_log10_r2"][comparator].to_numpy(float)
        mae_diff = mae_direct - mae_p0
        r2_diff = r2_direct - r2_p0
        mae_bootstrap = mae_diff[sampled_indices].mean(axis=1)
        r2_bootstrap = r2_diff[sampled_indices].mean(axis=1)
        mae_ci = np.quantile(mae_bootstrap, [0.025, 0.975])
        r2_ci = np.quantile(r2_bootstrap, [0.025, 0.975])
        for index, seed in enumerate(pivot.index.to_numpy(int)):
            rows.append(
                {
                    "record_type": "seed",
                    "contrast": f"{comparator}_minus_population_integral",
                    "role": role,
                    "seed": seed,
                    "n_pairs": 1,
                    "population_integral_test_log10_mae": mae_p0[index],
                    "comparator_test_log10_mae": mae_direct[index],
                    "mae_difference_comparator_minus_integral": mae_diff[index],
                    "sample_sd_mae_difference": np.nan,
                    "mae_bootstrap_ci_low": np.nan,
                    "mae_bootstrap_ci_high": np.nan,
                    "integral_lower_mae_wins": bool(mae_diff[index] > 0.0),
                    "population_integral_test_log10_r2": r2_p0[index],
                    "comparator_test_log10_r2": r2_direct[index],
                    "r2_difference_comparator_minus_integral": r2_diff[index],
                    "sample_sd_r2_difference": np.nan,
                    "r2_bootstrap_ci_low": np.nan,
                    "r2_bootstrap_ci_high": np.nan,
                }
            )
        rows.append(
            {
                "record_type": "aggregate",
                "contrast": f"{comparator}_minus_population_integral",
                "role": role,
                "seed": np.nan,
                "n_pairs": len(SEEDS),
                "population_integral_test_log10_mae": float(mae_p0.mean()),
                "comparator_test_log10_mae": float(mae_direct.mean()),
                "mae_difference_comparator_minus_integral": float(mae_diff.mean()),
                "sample_sd_mae_difference": float(mae_diff.std(ddof=1)),
                "mae_bootstrap_ci_low": float(mae_ci[0]),
                "mae_bootstrap_ci_high": float(mae_ci[1]),
                "integral_lower_mae_wins": int(np.sum(mae_diff > 0.0)),
                "population_integral_test_log10_r2": float(r2_p0.mean()),
                "comparator_test_log10_r2": float(r2_direct.mean()),
                "r2_difference_comparator_minus_integral": float(r2_diff.mean()),
                "sample_sd_r2_difference": float(r2_diff.std(ddof=1)),
                "r2_bootstrap_ci_low": float(r2_ci[0]),
                "r2_bootstrap_ci_high": float(r2_ci[1]),
            }
        )
    return pd.DataFrame(rows)


def make_integrity_report(
    *,
    seed_metrics: pd.DataFrame,
    run_audits: list[dict[str, Any]],
    split_audits: list[dict[str, Any]],
    bootstrap_draws: int,
    bootstrap_seed: int,
) -> dict[str, Any]:
    parameters = {
        model: sorted(
            seed_metrics.loc[seed_metrics["model"].eq(model), "parameter_count"]
            .astype(int)
            .unique()
            .tolist()
        )
        for model in (spec.key for spec in MODEL_SPECS)
    }
    p0_parameters = parameters["population_integral"]
    matched_parameters = parameters["direct_capacity_matched"]
    if len(p0_parameters) != 1 or len(matched_parameters) != 1:
        raise AssertionError(f"non-constant primary parameter counts: {parameters}")
    difference = matched_parameters[0] - p0_parameters[0]
    relative_difference = abs(difference) / p0_parameters[0]
    all_split_disjoint = all(audit["condition_disjoint"] for audit in split_audits)
    all_predictions_paired = all(
        audit["predictions_match_dataset_split"] for audit in run_audits
    ) and all(audit["paired_truth_max_abs_difference_log10"] == 0.0 for audit in run_audits)
    all_state_free = all(
        audit["factor_target_mode"] == "none"
        and audit["observable_target_path"]
        == "state_free_continuous_dimensionless_fields"
        and audit["observable_targets_use_state_probabilities"] is False
        and audit["source_integral_max_relative_error"] is None
        and audit["cell_topology"] == "radius_only"
        and audit["state_targets"] == ["radius_mass"]
        and audit["quadrature_cell_count"] == audit["radius_bin_count"] == 12
        for audit in split_audits
    )
    all_primary_no_aux = all(
        audit["auxiliary_supervision_from_run"] in (
            "none",
            "not_present_direct_only_model",
        )
        for audit in run_audits
    )
    report = {
        "schema_version": 1,
        "generated_by": "scripts/summarize_statefree_primary.py",
        "seeds": list(SEEDS),
        "bootstrap": {
            "method": "paired nonparametric seed/split resampling with replacement",
            "draws": int(bootstrap_draws),
            "rng_seed": int(bootstrap_seed),
            "interval_quantiles": [0.025, 0.975],
        },
        "comparison_scope": {
            "primary": "population_integral vs direct_capacity_matched",
            "interpretation": "architectural control within one simulation study; not an external benchmark",
            "excluded_historical_control": (
                "old same-scaffold direct runs used the superseded 12 x 5 "
                "radius-state topology and are excluded from every numeric summary"
            ),
        },
        "excluded_runs": [
            {
                "seed": seed,
                "model": "direct_same_scaffold_old_60_cell",
                "result_dir": relative(historical_same_scaffold_directory(seed)),
                "reason": "trained with superseded 12 x 5 radius-state topology",
                "excluded_from_all_numeric_tables": True,
            }
            for seed in SEEDS
        ],
        "parameter_counts": parameters,
        "capacity_match": {
            "direct_minus_integral_parameters": difference,
            "absolute_relative_difference_to_integral": relative_difference,
            "within_one_percent": relative_difference <= 0.01,
        },
        "checks": {
            "five_paired_seed_specific_splits": len(split_audits) == len(SEEDS),
            "all_condition_sets_disjoint_within_seed": all_split_disjoint,
            "all_model_predictions_match_seed_specific_dataset_splits": all_predictions_paired,
            "all_datasets_use_state_free_targets_radius_only_cells_and_no_generator_factor_labels": all_state_free,
            "all_primary_paths_have_no_auxiliary_supervision": all_primary_no_aux,
            "capacity_match_within_one_percent": relative_difference <= 0.01,
        },
        "paired_splits": split_audits,
        "runs": run_audits,
    }
    if not all(report["checks"].values()):
        raise AssertionError(f"integrity audit failed: {report['checks']}")
    return report


def render_summary(
    *,
    seed_metrics: pd.DataFrame,
    aggregate_metrics: pd.DataFrame,
    paired_contrasts: pd.DataFrame,
    integrity: dict[str, Any],
    bootstrap_draws: int,
    bootstrap_seed: int,
) -> str:
    overall = aggregate_metrics.loc[aggregate_metrics["scope"].eq("overall")].set_index(
        "model"
    )
    primary = exactly_one(
        paired_contrasts.loc[
            paired_contrasts["record_type"].eq("aggregate")
            & paired_contrasts["contrast"].eq(
                "direct_capacity_matched_minus_population_integral"
            )
        ],
        Path("paired_contrasts"),
    )
    p0 = overall.loc["population_integral"]
    matched = overall.loc["direct_capacity_matched"]
    parameters = integrity["parameter_counts"]

    lines = [
        "# State-free population-integral architectural control",
        "",
        (
            "This is an internal architectural control within one simulation study, "
            "not an external benchmark. All paths use the same state-free dimensionless "
            "targets and the same five seed-specific, condition-disjoint splits; no "
            "generator factor labels, mechanical-state axis, or auxiliary state/rate "
            "supervision enter either primary observable path. P0 uses 12 radius-only "
            "quadrature cells."
        ),
        "",
        "## Primary paired result",
        "",
        (
            f"P0 population integral ({parameters['population_integral'][0]:,} parameters) "
            f"had test macro log10 MAE {p0.mean_test_log10_mae:.6f} ± "
            f"{p0.sample_sd_test_log10_mae:.6f} and mean log10-scale R² "
            f"{p0.mean_test_log10_r2:.6f} ± {p0.sample_sd_test_log10_r2:.6f}."
        ),
        (
            f"The capacity-matched direct control "
            f"({parameters['direct_capacity_matched'][0]:,} parameters) had MAE "
            f"{matched.mean_test_log10_mae:.6f} ± "
            f"{matched.sample_sd_test_log10_mae:.6f} and R² "
            f"{matched.mean_test_log10_r2:.6f} ± "
            f"{matched.sample_sd_test_log10_r2:.6f}."
        ),
        (
            f"The paired direct-minus-integral MAE difference was "
            f"{primary.mae_difference_comparator_minus_integral:+.6f} "
            f"(95% paired seed-resampling bootstrap interval "
            f"{primary.mae_bootstrap_ci_low:+.6f} to "
            f"{primary.mae_bootstrap_ci_high:+.6f}); P0 had lower MAE on "
            f"{int(primary.integral_lower_mae_wins)}/{len(SEEDS)} splits."
        ),
        (
            f"The two primary models differ by "
            f"{abs(integrity['capacity_match']['direct_minus_integral_parameters']):,} "
            f"parameters ({100.0 * integrity['capacity_match']['absolute_relative_difference_to_integral']:.3f}% "
            "of P0)."
        ),
        "",
        "| seed | P0 MAE | matched-direct MAE | direct − P0 | P0 R² | matched-direct R² |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    primary_seed = paired_contrasts.loc[
        paired_contrasts["record_type"].eq("seed")
        & paired_contrasts["contrast"].eq(
            "direct_capacity_matched_minus_population_integral"
        )
    ].sort_values("seed")
    for row in primary_seed.itertuples(index=False):
        lines.append(
            f"| {int(row.seed)} | {row.population_integral_test_log10_mae:.6f} | "
            f"{row.comparator_test_log10_mae:.6f} | "
            f"{row.mae_difference_comparator_minus_integral:+.6f} | "
            f"{row.population_integral_test_log10_r2:.6f} | "
            f"{row.comparator_test_log10_r2:.6f} |"
        )

    lines.extend(
        [
            "",
            "## Observable-level five-seed aggregates",
            "",
            "| observable | P0 MAE ± SD | matched-direct MAE ± SD |",
            "|:--|--:|--:|",
        ]
    )
    for observable in OBSERVABLES:
        p0_obs = exactly_one(
            aggregate_metrics.loc[
                aggregate_metrics["model"].eq("population_integral")
                & aggregate_metrics["observable"].eq(observable)
            ],
            Path(observable),
        )
        direct_obs = exactly_one(
            aggregate_metrics.loc[
                aggregate_metrics["model"].eq("direct_capacity_matched")
                & aggregate_metrics["observable"].eq(observable)
            ],
            Path(observable),
        )
        lines.append(
            f"| {observable} | {p0_obs.mean_test_log10_mae:.6f} ± "
            f"{p0_obs.sample_sd_test_log10_mae:.6f} | "
            f"{direct_obs.mean_test_log10_mae:.6f} ± "
            f"{direct_obs.sample_sd_test_log10_mae:.6f} |"
        )

    lines.extend(
        [
            "",
            "## Excluded historical control",
            "",
            (
                "The five older same-scaffold direct runs are not summarized because "
                "they were trained before the mechanical-state axis was collapsed and "
                "therefore retain the superseded 12 × 5 topology. Their paths and the "
                "exclusion reason are recorded in `integrity.json`."
            ),
            "",
            "## Audit",
            "",
            (
                f"All {len(SEEDS)} paired split identities, target truths, run seeds, "
                "condition-disjointness checks, parameter counts, radius-only topology, "
                "and state-free target contracts passed. See `integrity.json` for paths "
                "and SHA-256 identities."
            ),
            (
                f"Intervals use {bootstrap_draws:,} paired nonparametric bootstrap draws "
                f"over the five seed/split pairs with fixed RNG seed {bootstrap_seed}. "
                "With only five simulation splits, they are descriptive stability "
                "summaries rather than evidence of experimental validity."
            ),
            "",
        ]
    )
    return "\n".join(lines)


def audit_dataset_split(
    seed: int,
    data_dir: Path,
    transforms: dict[str, Any],
    dataset_identity: str,
) -> dict[str, Any]:
    if int(transforms["run_seed"]) != seed:
        raise AssertionError(
            f"{data_dir}: transform seed {transforms['run_seed']} != {seed}"
        )
    condition_sets: dict[str, set[int]] = {}
    split_details: dict[str, dict[str, Any]] = {}
    for split in ("train", "val", "test"):
        metadata_path = require_file(data_dir / f"{split}_metadata.csv")
        metadata = pd.read_csv(metadata_path)
        conditions = set(metadata["condition_id"].astype(int))
        condition_sets[split] = conditions
        split_details[split] = {
            "rows": int(len(metadata)),
            "conditions": int(len(conditions)),
            "condition_ids_sha256": string_hash(
                "\n".join(str(value) for value in sorted(conditions))
            ),
        }
    overlaps = {
        "train_val": len(condition_sets["train"] & condition_sets["val"]),
        "train_test": len(condition_sets["train"] & condition_sets["test"]),
        "val_test": len(condition_sets["val"] & condition_sets["test"]),
    }
    state_targets = list(transforms["state_targets"])
    radius_cells = list(transforms["radius_state_targets"])
    radius_bins = list(transforms["radius_bins"])
    cell_topology = str(transforms.get("cell_topology", "radius_state"))
    if cell_topology != "radius_only":
        raise AssertionError(f"{data_dir}: forbidden cell topology {cell_topology!r}")
    if state_targets != ["radius_mass"]:
        raise AssertionError(
            f"{data_dir}: radius-only topology must expose only radius_mass, got {state_targets}"
        )
    if len(radius_cells) != len(radius_bins) or len(radius_cells) != 12:
        raise AssertionError(
            f"{data_dir}: expected 12 radius-only cells, got {len(radius_cells)} "
            f"cells for {len(radius_bins)} bins"
        )
    if any(not name.endswith("_radius_mass") for name in radius_cells):
        raise AssertionError(f"{data_dir}: state-shaped quadrature cell name detected")
    return {
        "seed": seed,
        "data_dir": relative(data_dir),
        "dataset_split_identity_sha256": dataset_identity,
        "splits": split_details,
        "condition_overlap_counts": overlaps,
        "condition_disjoint": all(value == 0 for value in overlaps.values()),
        "factor_target_mode": transforms["factor_target_mode"],
        "observable_target_path": transforms["observable_target_path"],
        "observable_targets_use_state_probabilities": transforms[
            "observable_targets_use_state_probabilities"
        ],
        "source_integral_max_relative_error": transforms[
            "source_integral_max_relative_error"
        ],
        "cell_topology": cell_topology,
        "state_targets": state_targets,
        "quadrature_cell_count": len(radius_cells),
        "radius_bin_count": len(radius_bins),
        "quadrature_cells": radius_cells,
        "split_strategy": transforms["split_strategy"],
        "transforms_json": relative(data_dir / "transforms.json"),
    }


def dataset_split_identity(data_dir: Path) -> str:
    rows: list[str] = []
    for split in ("train", "val", "test"):
        metadata = pd.read_csv(require_file(data_dir / f"{split}_metadata.csv"))
        for row in metadata[["world_id", "condition_id"]].itertuples(index=False):
            rows.append(f"{split}|{int(row.world_id)}|{int(row.condition_id)}")
    return string_hash("\n".join(sorted(rows)))


def prediction_split_identity(predictions: pd.DataFrame) -> str:
    required = {"split", "world_id", "condition_id"}
    missing = required - set(predictions.columns)
    if missing:
        raise KeyError(f"predictions missing identity columns: {sorted(missing)}")
    rows = [
        f"{row.split}|{int(row.world_id)}|{int(row.condition_id)}"
        for row in predictions[["split", "world_id", "condition_id"]].itertuples(
            index=False
        )
    ]
    return string_hash("\n".join(sorted(rows)))


def observable_truth_frame(predictions: pd.DataFrame) -> pd.DataFrame:
    identity = ["split", "world_id", "condition_id"]
    truth_columns = [f"{observable}_true_log10" for observable in OBSERVABLES]
    required = set(identity + truth_columns)
    missing = required - set(predictions.columns)
    if missing:
        raise KeyError(f"predictions missing truth columns: {sorted(missing)}")
    frame = predictions[identity + truth_columns].copy()
    frame["world_id"] = frame["world_id"].astype(int)
    frame["condition_id"] = frame["condition_id"].astype(int)
    return frame.sort_values(identity).reset_index(drop=True)


def compare_truth(reference: pd.DataFrame, candidate: pd.DataFrame) -> float:
    identity = ["split", "world_id", "condition_id"]
    if not reference[identity].equals(candidate[identity]):
        raise AssertionError("paired prediction tables have different row identities")
    truth_columns = [f"{observable}_true_log10" for observable in OBSERVABLES]
    differences = np.abs(
        reference[truth_columns].to_numpy(float)
        - candidate[truth_columns].to_numpy(float)
    )
    return float(differences.max(initial=0.0))


def exactly_one(frame: pd.DataFrame, source: Path) -> pd.Series:
    if len(frame) != 1:
        raise AssertionError(f"{source}: expected exactly one row, got {len(frame)}")
    return frame.iloc[0]


def require_file(path: Path) -> Path:
    if not path.is_file():
        raise FileNotFoundError(path)
    return path


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(require_file(path).read_text(encoding="utf-8"))


def relative(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def normalize_relative_path(value: str | Path) -> str:
    path = Path(value)
    if path.is_absolute():
        return relative(path)
    return path.as_posix().lstrip("./")


def string_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


if __name__ == "__main__":
    main()

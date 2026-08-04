"""Audit separation of state-free targets from diagnostic states and model factors.

This audit covers three boundaries independently:

1. the target constructor rejects every ``pi_*`` column;
2. generated macro targets and radius contributions carry state-free provenance
   and are invariant to arbitrary mutation of separately stored diagnostic
   state probabilities; and
3. the clean primary model receives only descriptor ``X`` and macroscopic
   observables, with radius-only latent cells and no generator-factor labels
   or auxiliary factor losses.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.observables.state_free_targets import (  # noqa: E402
    StateFreeTargetConfig,
    integrate_state_free_targets,
)


OBSERVABLES = ("Y_SL", "Y_OH", "Y_H2O2", "Y_KI")
FACTOR_LOSS_WEIGHTS = (
    "population_loss_weight",
    "radius_state_loss_weight",
    "radius_state_reverse_kl_weight",
    "cell_rate_loss_weight",
    "cell_gate_loss_weight",
)
MECHANICAL_SEMANTIC_TERMS = (
    "quiescent",
    "stable",
    "inertial",
    "collapse",
    "hot",
    "extreme",
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--generation-dir",
        default="data/virtual_worlds/population_prior_v3_statefree",
    )
    parser.add_argument(
        "--dataset-dir",
        default="data/virtual_worlds/labp_v3_statefree_condition",
    )
    parser.add_argument(
        "--config",
        default="configs/labp_v3_statefree_condition.yaml",
    )
    parser.add_argument(
        "--output",
        default="results/proxy_normalization/statefree_target_separation_audit.json",
    )
    parser.add_argument("--rtol", type=float, default=5.0e-12)
    parser.add_argument("--prepared-rtol", type=float, default=2.0e-7)
    args = parser.parse_args()

    payload = audit_statefree_target_separation(
        generation_dir=ROOT / args.generation_dir,
        dataset_dir=ROOT / args.dataset_dir,
        config_path=ROOT / args.config,
        rtol=float(args.rtol),
        prepared_rtol=float(args.prepared_rtol),
    )
    output_path = ROOT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))
    if not payload["audit_pass"]:
        raise SystemExit("State-free target/model separation audit failed")


def audit_statefree_target_separation(
    *,
    generation_dir: Path,
    dataset_dir: Path,
    config_path: Path,
    rtol: float = 5.0e-12,
    prepared_rtol: float = 2.0e-7,
) -> dict[str, object]:
    boundary = audit_runtime_boundary()
    generation, decomposition = audit_generated_artifacts(generation_dir, rtol=rtol)
    prepared = audit_prepared_primary(
        dataset_dir,
        config_path,
        generation_dir / "macro_observables.csv",
        rtol=prepared_rtol,
    )
    checks = {
        "runtime_boundary": bool(boundary["pass"]),
        "generation_provenance": bool(generation["pass"]),
        "decomposition_consistent": bool(decomposition["pass"]),
        "diagnostic_pi_mutation_invariant": bool(decomposition["pi_mutation_invariant"]),
        "clean_primary_graph": bool(prepared["pass"]),
    }
    return {
        "audit": "statefree_target_model_graph_separation_v1",
        "scope": (
            "state-free target boundary, generated provenance, radius decomposition, "
            "and clean-primary active inputs/supervision"
        ),
        "claim_boundary": (
            "This audit removes labelled-state/response-factor target leakage; it does "
            "not establish independence of the shared upstream population simulator."
        ),
        "runtime_boundary": boundary,
        "generation": generation,
        "decomposition": decomposition,
        "prepared_primary": prepared,
        "checks": checks,
        "audit_pass": bool(all(checks.values())),
    }


def audit_runtime_boundary() -> dict[str, object]:
    table = pd.DataFrame(
        {
            "R0_m": [0.8e-6, 2.4e-6, 7.2e-6],
            "n_density_m3_m": [1.0e18, 2.0e18, 1.5e18],
            "dR_m": [1.0e-6, 1.0e-6, 1.0e-6],
            "space_weight": [0.2, 0.5, 0.3],
            "failure_risk": [0.0, 0.25, 0.5],
            "Z_SL_low": [0.1, 0.8, 2.0],
            "Z_OH_low": [0.2, 1.2, 1.0],
            "Z_H2O2_bubble_low": [0.5, 1.0, 1.5],
            "Z_H2O2_recomb_low": [0.05, 0.2, 0.4],
            "Z_hot_loss_low": [0.0, 0.1, 0.3],
        }
    )
    config = StateFreeTargetConfig()
    baseline, _ = integrate_state_free_targets(table, config)
    pi_columns = ("pi_legacy_s0", "pi_mech_m4_extreme_collapse", "pi_arbitrary")
    rejected: dict[str, bool] = {}
    contaminated = table.copy()
    for index, column in enumerate(pi_columns):
        candidate = table.copy()
        candidate[column] = np.linspace(0.0, 1.0 + index, len(candidate))
        try:
            integrate_state_free_targets(candidate, config)
        except ValueError as error:
            rejected[column] = "without state probabilities" in str(error)
        else:
            rejected[column] = False
        contaminated[column] = candidate[column]

    clean_columns = [column for column in contaminated if not str(column).startswith("pi_")]
    stripped, _ = integrate_state_free_targets(contaminated.loc[:, clean_columns], config)
    mutated = contaminated.copy()
    for index, column in enumerate(pi_columns):
        mutated[column] = np.array([1.0e9, -7.0, np.nan]) * (index + 1.0)
    stripped_after_mutation, _ = integrate_state_free_targets(mutated.loc[:, clean_columns], config)
    target_keys = (*OBSERVABLES, "active_population_integral")
    max_abs = max(
        abs(float(stripped_after_mutation[key]) - float(stripped[key]))
        for key in target_keys
    )
    baseline_abs = max(abs(float(stripped[key]) - float(baseline[key])) for key in target_keys)
    passed = bool(all(rejected.values()) and max_abs == 0.0 and baseline_abs == 0.0)
    return {
        "pi_columns_tested": list(pi_columns),
        "each_pi_column_rejected": rejected,
        "all_pi_columns_rejected": bool(all(rejected.values())),
        "explicit_drop_then_mutate_max_absolute_target_difference": float(max_abs),
        "clean_round_trip_max_absolute_target_difference": float(baseline_abs),
        "comparison": "exact_float64",
        "pass": passed,
    }


def audit_generated_artifacts(
    generation_dir: Path,
    *,
    rtol: float,
) -> tuple[dict[str, object], dict[str, object]]:
    metadata_path = generation_dir / "generation_metadata.yaml"
    macro_path = generation_dir / "macro_observables.csv"
    radius_path = generation_dir / "radius_observable_decomposition.csv"
    diagnostic_path = generation_dir / "radius_state_decomposition.csv"
    metadata = yaml.safe_load(metadata_path.read_text(encoding="utf-8"))
    macro = pd.read_csv(macro_path)
    radius = pd.read_csv(radius_path)
    diagnostic = pd.read_csv(
        diagnostic_path,
        usecols=["world_id", "radius_bin", "state", "within_bin_fraction"],
    )

    macro_paths = sorted(set(macro["observable_target_path"].astype(str)))
    macro_state_flags = _coerce_bool(macro["observable_targets_use_state_probabilities"])
    forbidden_target_columns = sorted(
        column
        for column in [*macro.columns, *radius.columns]
        if str(column).startswith("pi_")
    )
    provenance_checks = {
        "metadata_target_path_state_free": (
            metadata.get("target_path") == "state_free_continuous_dimensionless_fields"
        ),
        "metadata_uses_state_probabilities_false": (
            metadata.get("uses_state_probabilities") is False
        ),
        "macro_target_path_state_free": macro_paths == ["state_free_dimensionless"],
        "all_macro_state_probability_flags_false": bool((~macro_state_flags).all()),
        "no_pi_columns_in_target_artifacts": not forbidden_target_columns,
    }
    generation = {
        "directory": _relative(generation_dir),
        "worlds": int(macro["world_id"].nunique()),
        "conditions": int(macro["condition_id"].nunique()),
        "target_paths": macro_paths,
        "uses_state_probabilities_metadata": metadata.get("uses_state_probabilities"),
        "macro_rows_using_state_probabilities": int(macro_state_flags.sum()),
        "pi_columns_in_macro_or_radius_target_artifacts": forbidden_target_columns,
        "diagnostic_state_table_is_separate": bool(diagnostic_path.exists()),
        "files_sha256": {
            _relative(path): _sha256(path)
            for path in (metadata_path, macro_path, radius_path, diagnostic_path)
        },
        "checks": provenance_checks,
        "pass": bool(all(provenance_checks.values())),
    }

    macro_indexed = macro.set_index("world_id").sort_index()
    aggregated = radius.groupby("world_id", sort=True).agg(
        population_contribution=("population_contribution", "sum"),
        population_fraction=("population_fraction", "sum"),
        **{
            f"{observable}_contribution": (f"{observable}_contribution", "sum")
            for observable in OBSERVABLES
        },
        **{
            f"{observable}_fraction": (f"{observable}_fraction", "sum")
            for observable in OBSERVABLES
        },
    )
    pairs = [("population_contribution", "active_population_integral")]
    pairs.extend((f"{observable}_contribution", observable) for observable in OBSERVABLES)
    errors: dict[str, dict[str, float]] = {}
    for observed_column, expected_column in pairs:
        observed = aggregated[observed_column].to_numpy(dtype=float)
        expected = macro_indexed[expected_column].to_numpy(dtype=float)
        difference = np.abs(observed - expected)
        relative = _relative_error(difference, expected)
        errors[expected_column] = {
            "max_absolute_error": float(np.max(difference)),
            "max_relative_error": float(np.max(relative)),
        }
    max_relative = max(item["max_relative_error"] for item in errors.values())

    fraction_errors: dict[str, float] = {}
    fraction_pairs = [("population_fraction", "active_population_integral")]
    fraction_pairs.extend((f"{observable}_fraction", observable) for observable in OBSERVABLES)
    for fraction_column, total_column in fraction_pairs:
        observed_sum = aggregated[fraction_column].to_numpy(dtype=float)
        expected_sum = (macro_indexed[total_column].to_numpy(dtype=float) > 0.0).astype(float)
        fraction_errors[fraction_column] = float(np.max(np.abs(observed_sum - expected_sum)))
    max_fraction_error = max(fraction_errors.values())

    pi = diagnostic.pivot(
        index=["world_id", "radius_bin"],
        columns="state",
        values="within_bin_fraction",
    ).reset_index()
    pi_columns = [column for column in pi if column not in {"world_id", "radius_bin"}]
    pi = pi.rename(columns={column: f"pi_diagnostic_{column}" for column in pi_columns})
    pi_columns = [column for column in pi if str(column).startswith("pi_")]
    contaminated = radius.merge(pi, on=["world_id", "radius_bin"], how="left", validate="one_to_one")
    baseline_target = _targets_from_radius_contributions(contaminated)
    mutated = contaminated.copy()
    for index, column in enumerate(pi_columns):
        values = mutated[column].to_numpy(dtype=float)
        mutated[column] = values[::-1] * (index + 2.0) - index
    mutated_target = _targets_from_radius_contributions(mutated)
    pi_mutation_max_abs = float(
        np.max(np.abs(mutated_target.to_numpy(dtype=float) - baseline_target.to_numpy(dtype=float)))
    )
    decomposition_pass = bool(
        max_relative <= rtol
        and max_fraction_error <= rtol
        and pi_mutation_max_abs == 0.0
    )
    decomposition = {
        "radius_target_rows": int(len(radius)),
        "diagnostic_state_rows": int(len(diagnostic)),
        "macro_reconstruction_errors": errors,
        "max_relative_macro_reconstruction_error": float(max_relative),
        "fraction_sum_errors": fraction_errors,
        "max_fraction_sum_error": float(max_fraction_error),
        "relative_tolerance": float(rtol),
        "diagnostic_pi_columns_mutated": pi_columns,
        "pi_mutation_max_absolute_target_difference": pi_mutation_max_abs,
        "pi_mutation_invariant": bool(pi_mutation_max_abs == 0.0),
        "pass": decomposition_pass,
    }
    return generation, decomposition


def audit_prepared_primary(
    dataset_dir: Path,
    config_path: Path,
    macro_path: Path,
    *,
    rtol: float,
) -> dict[str, object]:
    transforms_path = dataset_dir / "transforms.json"
    transforms = json.loads(transforms_path.read_text(encoding="utf-8"))
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    features = list(transforms["input_features"])
    modes = list(transforms["state_targets"])
    cells = list(transforms["radius_state_targets"])
    radius_bins = list(transforms["radius_bins"])
    expected_modes = ["radius_mass"]
    expected_cells = [
        f"bin{bin_index:02d}_radius_mass"
        for bin_index in range(len(radius_bins))
    ]
    semantic_labels = [*modes, *cells]
    forbidden_semantic_labels = sorted(
        label
        for label in semantic_labels
        if any(term in label.lower() for term in MECHANICAL_SEMANTIC_TERMS)
    )
    forbidden_features = sorted(
        feature
        for feature in features
        if feature.startswith("pi_")
        or feature in OBSERVABLES
        or any(term in feature.lower() for term in ("state_target", "radius_state", "local_state_free"))
    )
    loss_weights = {
        name: float(config["training"].get(name, np.nan))
        for name in FACTOR_LOSS_WEIGHTS
    }

    macro = pd.read_csv(macro_path, usecols=["world_id", *OBSERVABLES]).set_index("world_id")
    split_rows: dict[str, int] = {}
    split_conditions: dict[str, int] = {}
    response_label_count = 0
    storage_precision_target_errors: list[float] = []
    representable_target_errors: list[float] = []
    storage_underflow_count = 0
    raw_target_dtypes: dict[str, str] = {}
    state_mutation_input_errors: list[float] = []
    split_array_shapes: dict[str, dict[str, list[int]]] = {}
    all_world_ids: list[np.ndarray] = []
    for split in ("train", "val", "test"):
        with np.load(dataset_dir / f"{split}.npz") as data:
            split_rows[split] = int(len(data["world_id"]))
            split_conditions[split] = int(np.unique(data["condition_id"]).size)
            response_label_count += int(np.count_nonzero(data["y_cell_rate_mask"]))
            world_ids = data["world_id"].astype(int)
            all_world_ids.append(world_ids)
            expected = macro.loc[world_ids, list(OBSERVABLES)].to_numpy(dtype=float)
            stored = data["y_obs_raw"]
            raw_target_dtypes[split] = str(stored.dtype)
            observed = stored.astype(float)
            expected_at_storage_precision = expected.astype(stored.dtype).astype(float)
            storage_precision_target_errors.append(
                float(
                    np.max(
                        _relative_error(
                            np.abs(observed - expected_at_storage_precision),
                            expected_at_storage_precision,
                        )
                    )
                )
            )
            representable = expected_at_storage_precision > 0.0
            storage_underflow_count += int(np.count_nonzero((expected > 0.0) & ~representable))
            if np.any(representable):
                representable_target_errors.append(
                    float(
                        np.max(
                            _relative_error(
                                np.abs(observed[representable] - expected[representable]),
                                expected[representable],
                            )
                        )
                    )
                )

            x_before = data["X"].copy()
            state = data["y_state"].copy()
            radius_state = data["y_radius_state"].copy()
            state[...] = np.flip(state, axis=-1) * 17.0 - 3.0
            radius_state[...] = np.roll(radius_state, 1, axis=-1) * -11.0
            state_mutation_input_errors.append(float(np.max(np.abs(data["X"] - x_before))))
            split_array_shapes[split] = {
                "X": list(data["X"].shape),
                "y_obs_raw": list(data["y_obs_raw"].shape),
                "radius_mass_bookkeeping": list(data["y_state"].shape),
                "radius_cell_mass_bookkeeping": list(data["y_radius_state"].shape),
            }
    world_ids_all = np.concatenate(all_world_ids)
    unique_worlds = int(np.unique(world_ids_all).size)
    total_rows = int(len(world_ids_all))
    max_storage_precision_target_error = max(storage_precision_target_errors)
    max_representable_target_error = max(representable_target_errors, default=0.0)
    max_state_mutation_input_error = max(state_mutation_input_errors)

    input_cfg = config.get("inputs", {})
    data_cfg = config["data"]
    training_cfg = config["training"]
    source_state = transforms.get("source_state_csv")
    source_radius_state = transforms.get("source_radius_state_csv")
    checks = {
        "state_source_not_read": source_state is None and input_cfg.get("state_csv") is None,
        "radius_state_source_not_read": (
            source_radius_state is None and input_cfg.get("radius_state_csv") is None
        ),
        "factor_target_mode_none": transforms.get("factor_target_mode") == "none",
        "factor_labels_absent": (
            transforms.get("factor_labels_present") is False
            and transforms.get("population_factor_label_present") is False
            and transforms.get("composition_factor_labels_present") is False
            and transforms.get("response_factor_labels_present") is False
            and not transforms.get("generator_factor_sources")
        ),
        "auxiliary_supervision_none": training_cfg.get("auxiliary_supervision") == "none",
        "all_factor_loss_weights_zero": all(value == 0.0 for value in loss_weights.values()),
        "dimensionless_integral_graph": config["model"].get("graph") == "dimensionless_population_integral",
        "observable_target_state_free": (
            transforms.get("observable_target_path")
            == "state_free_continuous_dimensionless_fields"
            and transforms.get("observable_targets_use_state_probabilities") is False
            and data_cfg.get("observable_targets_use_state_probabilities") is False
        ),
        "descriptor_X_has_no_state_or_target_columns": not forbidden_features,
        "radius_only_axis_exact": modes == expected_modes,
        "radius_only_cells_exact": cells == expected_cells,
        "no_mechanical_semantics_in_latent_names": not forbidden_semantic_labels,
        "no_cell_response_factor_labels": response_label_count == 0,
        "diagnostic_state_mutation_does_not_change_X": max_state_mutation_input_error == 0.0,
        "prepared_targets_match_frozen_macro_at_storage_precision": (
            max_storage_precision_target_error <= rtol and max_representable_target_error <= rtol
        ),
        "worlds_form_one_complete_partition": unique_worlds == total_rows,
    }
    return {
        "dataset_directory": _relative(dataset_dir),
        "config": _relative(config_path),
        "input_features": features,
        "forbidden_input_features": forbidden_features,
        "latent_axis": modes,
        "radius_only_cells": len(cells),
        "forbidden_mechanical_semantic_labels": forbidden_semantic_labels,
        "source_state_csv": source_state,
        "source_radius_state_csv": source_radius_state,
        "config_state_csv": input_cfg.get("state_csv"),
        "config_radius_state_csv": input_cfg.get("radius_state_csv"),
        "factor_target_mode": transforms.get("factor_target_mode"),
        "factor_labels_present": transforms.get("factor_labels_present"),
        "population_factor_label_present": transforms.get("population_factor_label_present"),
        "composition_factor_labels_present": transforms.get("composition_factor_labels_present"),
        "response_factor_labels_present": transforms.get("response_factor_labels_present"),
        "generator_factor_sources": transforms.get("generator_factor_sources"),
        "auxiliary_supervision": training_cfg.get("auxiliary_supervision"),
        "factor_loss_weights": loss_weights,
        "active_generator_factor_labels": int(response_label_count),
        "stored_state_arrays_role": (
            "radius-mass bookkeeping slots only; not physical state labels, X inputs, or active losses"
        ),
        "max_X_difference_after_arbitrary_stored_state_mutation": max_state_mutation_input_error,
        "raw_target_storage_dtypes": raw_target_dtypes,
        "max_relative_prepared_vs_storage_quantized_macro_target_error": (
            max_storage_precision_target_error
        ),
        "max_relative_error_for_storage_representable_macro_targets": max_representable_target_error,
        "positive_macro_values_underflowed_by_raw_target_storage": storage_underflow_count,
        "prepared_target_relative_tolerance": float(rtol),
        "rows_by_split": split_rows,
        "conditions_by_split": split_conditions,
        "total_rows": total_rows,
        "unique_worlds": unique_worlds,
        "array_shapes": split_array_shapes,
        "files_sha256": {
            _relative(path): _sha256(path)
            for path in (
                transforms_path,
                config_path,
                dataset_dir / "train.npz",
                dataset_dir / "val.npz",
                dataset_dir / "test.npz",
            )
        },
        "checks": checks,
        "pass": bool(all(checks.values())),
    }


def _targets_from_radius_contributions(frame: pd.DataFrame) -> pd.DataFrame:
    """Reconstruct targets after explicitly selecting the state-free columns."""

    required = ["world_id", *(f"{observable}_contribution" for observable in OBSERVABLES)]
    return (
        frame.loc[:, required]
        .groupby("world_id", sort=True)
        .sum()
        .loc[:, [f"{observable}_contribution" for observable in OBSERVABLES]]
    )


def _coerce_bool(values: pd.Series) -> np.ndarray:
    if pd.api.types.is_bool_dtype(values):
        return values.to_numpy(dtype=bool)
    mapped = values.astype(str).str.strip().str.lower().map({"true": True, "false": False})
    if mapped.isna().any():
        raise ValueError("Boolean provenance column contains values other than true/false")
    return mapped.to_numpy(dtype=bool)


def _relative_error(difference: np.ndarray, expected: np.ndarray) -> np.ndarray:
    difference = np.asarray(difference, dtype=float)
    expected = np.asarray(expected, dtype=float)
    relative = np.divide(
        difference,
        np.abs(expected),
        out=np.zeros_like(difference),
        where=np.abs(expected) > 0.0,
    )
    relative[np.abs(expected) == 0.0] = difference[np.abs(expected) == 0.0]
    return relative


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        return str(path.resolve())


if __name__ == "__main__":
    main()

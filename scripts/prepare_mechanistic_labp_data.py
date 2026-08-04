"""Prepare leakage-safe data for the population-integral closure.

The legacy modes prepare generator-resolved factor targets.  In contrast,
``factor_target_mode=none`` never opens a generator factor table: it creates a
fixed log-radius quadrature and constant arrays that exist only to preserve the
trainer's tensor interface.  Those arrays are not labels.
The train split alone defines observable standardization statistics.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.prepare_labp_closure_smoke_data import (
    _add_engineered_features,
    _build_feature_frame,
    _merge_state_prior_targets,
    _merge_state_targets,
    _observable_log_floors,
    _radius_state_targets,
    _split_worlds,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/labp_mechanistic_integrated_v2_condition.yaml")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--output-suffix", default="")
    args = parser.parse_args()

    cfg = _load_yaml(ROOT / args.config)
    seed = int(args.seed if args.seed is not None else cfg["run"]["seed"])
    random.seed(seed)
    rng = np.random.default_rng(seed)

    macro = pd.read_csv(ROOT / cfg["inputs"]["macro_csv"])
    observable_targets = list(cfg["data"]["observable_targets"])
    factor_target_mode = str(cfg["data"].get("factor_target_mode", "full"))
    cell_topology = str(cfg["data"].get("cell_topology", "radius_state"))
    if factor_target_mode not in {"full", "population_only", "none"}:
        raise ValueError(
            "data.factor_target_mode must be one of full, population_only, or none; "
            f"got {factor_target_mode!r}"
        )
    state_merge = dict(cfg["data"].get("state_merge", {}))
    if factor_target_mode == "none":
        if state_merge:
            raise ValueError("factor_target_mode=none forbids generator state_merge mappings")
        if cell_topology != "radius_only":
            raise ValueError(
                "factor_target_mode=none requires cell_topology=radius_only"
            )
        (
            state_target,
            radius_state_target,
            radius_target_names,
            radius_bins,
            state_order,
        ) = neutral_radius_placeholders(len(macro), cfg)
        data = macro.copy().sort_values("world_id").reset_index(drop=True)
        components = None
        generator_factor_sources = None
        factor_labels_present = False
    else:
        state_order = list(cfg["data"]["state_order"])
        states = pd.read_csv(ROOT / cfg["inputs"]["state_csv"])
        radius_states = pd.read_csv(ROOT / cfg["inputs"]["radius_state_csv"])
        components = (
            pd.read_csv(ROOT / cfg["inputs"]["radius_state_observable_csv"])
            if factor_target_mode == "full"
            else None
        )
        states, radius_states, components = apply_state_merge(
            states,
            radius_states,
            components,
            state_merge,
            observable_targets,
        )
        data = _merge_state_targets(macro, states, state_order)
        data = _merge_state_prior_targets(data, None, state_order)
        radius_target, radius_target_names, radius_bins = _radius_state_targets(
            data,
            radius_states,
            state_order,
        )
        if radius_target is None or not radius_target_names:
            raise RuntimeError("Strict integrated LABP requires radius-state targets")
        if cell_topology != "radius_state":
            raise ValueError(
                f"Generator factor modes require data.cell_topology=radius_state, got {cell_topology!r}"
            )
        state_target = data[state_order].to_numpy(dtype=np.float64)
        state_target = state_target / np.clip(
            state_target.sum(axis=1, keepdims=True), 1.0e-30, None
        )
        radius_state_target = radius_target.to_numpy(dtype=np.float64)
        generator_factor_sources = {
            "population": {
                "csv": cfg["inputs"]["macro_csv"],
                "column": "active_population_integral",
            },
            "state": cfg["inputs"]["state_csv"],
            "radius_state": cfg["inputs"]["radius_state_csv"],
            "radius_state_observable": (
                cfg["inputs"].get("radius_state_observable_csv")
                if factor_target_mode == "full"
                else None
            ),
        }
        factor_labels_present = True
    data = _add_engineered_features(data)
    feature_frame, input_features = _build_feature_frame(data, cfg)
    splits = _split_worlds(data, cfg, rng)

    outdir = output_path(ROOT / cfg["outputs"]["dataset_dir"], args.output_suffix)
    outdir.mkdir(parents=True, exist_ok=True)
    train_idx = splits["train"]

    x_mean = feature_frame.iloc[train_idx].mean(axis=0).to_numpy(dtype=np.float64)
    x_std = feature_frame.iloc[train_idx].std(axis=0, ddof=0).replace(0.0, 1.0).to_numpy(dtype=np.float64)

    eps = float(cfg["data"]["log_epsilon"])
    y_raw = data[observable_targets].to_numpy(dtype=np.float64)
    # Floors are fitted on the training partition only.  Computing them from
    # the full table leaks validation/test target magnitudes into preprocessing.
    floors = _observable_log_floors(data.iloc[train_idx], observable_targets, cfg, eps)
    y_log = np.log10(np.maximum(y_raw, floors.reshape(1, -1)))
    y_mean = y_log[train_idx].mean(axis=0)
    y_std = y_log[train_idx].std(axis=0, ddof=0)
    y_std[y_std == 0.0] = 1.0

    fixed_response_reference_m3 = (
        float(cfg["data"].get("fixed_response_reference_m3", 1.0e12))
        if factor_target_mode in {"population_only", "none"}
        else None
    )
    if factor_target_mode == "none":
        if fixed_response_reference_m3 is None:
            raise RuntimeError("The clean graph requires a fixed density reference")
        # Interface-only constant.  In particular, do not read the macro
        # generator's active_population_integral column as a factor label.
        population_log10 = np.full(
            len(data), np.log10(fixed_response_reference_m3), dtype=np.float64
        )
    else:
        population_log10 = np.log10(
            np.clip(data["active_population_integral"].to_numpy(dtype=float), eps, None)
        )
    if fixed_response_reference_m3 is None:
        population_mean = float(population_log10[train_idx].mean())
        population_std = float(population_log10[train_idx].std())
        if population_std == 0.0:
            population_std = 1.0
        population_transform_mode = "training_factor_statistics"
    else:
        # Neutral modes must not let a generator-derived N distribution set the
        # observable graph's origin or scale.
        population_mean = float(np.log10(fixed_response_reference_m3))
        population_std = 1.0
        population_transform_mode = "fixed_dimension_reference"

    if factor_target_mode == "full":
        if components is None:
            raise RuntimeError("Full factor targets require radius-state observable components")
        cell_rate_log10, cell_rate_mask = component_rate_targets(
            components,
            data["world_id"].to_numpy(dtype=int),
            radius_target_names,
            observable_targets,
        )
        rate_mean, rate_std, supported_channels = rate_transforms(
            cell_rate_log10,
            cell_rate_mask,
            train_idx,
        )
        source_integral_error: float | None = verify_source_integral(
            population_log10,
            radius_state_target,
            cell_rate_log10,
            cell_rate_mask,
            y_raw,
        )
        cell_rate_std = np.zeros_like(cell_rate_log10, dtype=np.float64)
        standardized = (cell_rate_log10 - rate_mean.reshape(1, *rate_mean.shape)) / rate_std.reshape(
            1, *rate_std.shape
        )
        cell_rate_std[cell_rate_mask] = standardized[cell_rate_mask]
        cell_gate = cell_rate_mask.astype(np.float64)
        response_target_mode = "generator_resolved"
    else:
        if fixed_response_reference_m3 is None:
            raise RuntimeError("Neutral factor modes require a fixed response reference")
        (
            cell_rate_std,
            cell_rate_mask,
            cell_gate,
            rate_mean,
            rate_std,
            supported_channels,
        ) = neutral_response_factors(
            rows=len(data),
            cells=len(radius_target_names),
            observables=len(observable_targets),
            population_reference_m3=fixed_response_reference_m3,
        )
        source_integral_error = None
        response_target_mode = "neutral_dimension_driven_not_generator_supervised"

    split_rows = []
    for split_name, indices in splits.items():
        x = (feature_frame.iloc[indices].to_numpy(dtype=np.float64) - x_mean) / x_std
        np.savez_compressed(
            outdir / f"{split_name}.npz",
            X=x.astype(np.float32),
            y_obs=((y_log[indices] - y_mean) / y_std).astype(np.float32),
            y_obs_log10=y_log[indices].astype(np.float32),
            # Preserve extremely small positive dimensionless proxies (for
            # example, state-free SL values below the float32 subnormal
            # range).  Training uses y_obs/y_obs_log10, but y_obs_raw is the
            # audit source for positivity masks and must not silently turn
            # positive targets into zeros.
            y_obs_raw=y_raw[indices].astype(np.float64),
            y_state=state_target[indices].astype(np.float32),
            y_radius_state=radius_state_target[indices].astype(np.float32),
            y_population_log10=population_log10[indices].astype(np.float32),
            y_population_log10_std=(
                (population_log10[indices] - population_mean) / population_std
            ).astype(np.float32),
            y_cell_rate_log10_std=cell_rate_std[indices].astype(np.float32),
            y_cell_rate_mask=cell_rate_mask[indices].astype(np.bool_),
            y_cell_gate=cell_gate[indices].astype(np.float32),
            world_id=data.iloc[indices]["world_id"].to_numpy(dtype=np.int64),
            condition_id=data.iloc[indices]["condition_id"].to_numpy(dtype=np.int64),
        )
        metadata_columns = [
            "world_id",
            "condition_id",
            "reactor_type",
            "frequency_Hz",
            "pressure_Pa",
            "nuclei_mode",
            *observable_targets,
        ]
        if factor_labels_present:
            metadata_columns.extend(["active_population_integral", *state_order])
        metadata = data.iloc[indices][metadata_columns].copy()
        metadata["observable_target_path"] = str(
            cfg["data"].get("observable_target_path", "legacy_state_gated")
        )
        metadata["observable_targets_use_state_probabilities"] = bool(
            cfg["data"].get("observable_targets_use_state_probabilities", True)
        )
        metadata["factor_target_mode"] = factor_target_mode
        metadata["cell_response_target_mode"] = response_target_mode
        metadata["factor_labels_present"] = factor_labels_present
        metadata["generator_factor_sources"] = json.dumps(generator_factor_sources)
        metadata["factor_arrays_role"] = (
            "generator_labels"
            if factor_labels_present
            else "constant_shape_placeholders_not_training_labels"
        )
        metadata.to_csv(outdir / f"{split_name}_metadata.csv", index=False)
        split_rows.append(
            {
                "split": split_name,
                "rows": int(len(indices)),
                "conditions": int(data.iloc[indices]["condition_id"].nunique()),
            }
        )

    transforms = {
        "run_seed": seed,
        "input_features": input_features,
        "observable_targets": observable_targets,
        "state_targets": state_order,
        "radius_state_targets": radius_target_names,
        "radius_bins": radius_bins,
        "state_merge": state_merge,
        "cell_topology": cell_topology,
        "input_mean": x_mean.tolist(),
        "input_std": x_std.tolist(),
        "observable_log10_mean": y_mean.tolist(),
        "observable_log10_std": y_std.tolist(),
        "observable_log10_floor": floors.tolist(),
        "population_log10_mean": population_mean,
        "population_log10_std": population_std,
        "population_transform_mode": population_transform_mode,
        "cell_rate_log10_mean": rate_mean.tolist(),
        "cell_rate_log10_std": rate_std.tolist(),
        "cell_observable_supported": supported_channels.tolist(),
        "source_integral_max_relative_error": source_integral_error,
        "source_integral_verification": (
            "verified_against_generator_factor_targets"
            if source_integral_error is not None
            else "not_applicable_neutral_response_factors"
        ),
        "factor_target_mode": factor_target_mode,
        "factor_labels_present": factor_labels_present,
        "population_factor_label_present": factor_target_mode != "none",
        "composition_factor_labels_present": factor_target_mode != "none",
        "response_factor_labels_present": factor_target_mode == "full",
        "generator_factor_sources": generator_factor_sources,
        "factor_arrays_role": (
            "generator_labels"
            if factor_labels_present
            else "constant_shape_placeholders_not_training_labels"
        ),
        "cell_response_target_mode": response_target_mode,
        "fixed_response_reference_m3": fixed_response_reference_m3,
        "population_reference_m3": fixed_response_reference_m3,
        "observable_target_path": str(
            cfg["data"].get("observable_target_path", "legacy_state_gated")
        ),
        "observable_targets_use_state_probabilities": bool(
            cfg["data"].get("observable_targets_use_state_probabilities", True)
        ),
        "split_strategy": cfg["data"].get("split_strategy", {"type": "random"}),
        "source_macro_csv": cfg["inputs"]["macro_csv"],
        "source_state_csv": (
            cfg["inputs"].get("state_csv") if factor_target_mode != "none" else None
        ),
        "source_radius_state_csv": (
            cfg["inputs"].get("radius_state_csv") if factor_target_mode != "none" else None
        ),
        "source_radius_state_observable_csv": (
            cfg["inputs"].get("radius_state_observable_csv")
            if factor_target_mode == "full"
            else None
        ),
    }
    (outdir / "transforms.json").write_text(json.dumps(transforms, indent=2), encoding="utf-8")
    pd.DataFrame(split_rows).to_csv(outdir / "summary.csv", index=False)
    data[["world_id", "condition_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]].to_csv(
        outdir / "world_index.csv",
        index=False,
    )

    split_type = str(cfg["data"].get("split_strategy", {}).get("type", "random"))
    if split_type in {"group_random", "stratified_group_random"}:
        verify_disjoint_conditions(outdir)
    elif split_type == "holdout_column":
        verify_disjoint_worlds(outdir)
        split_cfg = cfg["data"].get("split_strategy", {})
        if split_cfg.get("validation_group_column") == "condition_id":
            verify_train_val_conditions(outdir)
    print(f"Wrote {outdir}")
    print(pd.DataFrame(split_rows).to_string(index=False))
    print(
        f"features={len(input_features)} cells={len(radius_target_names)} "
        f"supported_cell_observable_channels={int(supported_channels.sum())}"
    )


def neutral_radius_placeholders(
    rows: int,
    cfg: dict,
) -> tuple[np.ndarray, np.ndarray, list[str], list[dict], list[str]]:
    """Build a fixed radius quadrature without generator factor data.

    The returned population composition is uniform only to provide stable
    shapes to the legacy trainer.  All associated losses are disabled in the
    clean graph, so these constants carry no supervision or interpretation.
    """

    if rows <= 0:
        raise ValueError("rows must be positive")
    spec = dict(cfg["data"].get("neutral_radius_grid", {}))
    n_bins = int(spec.get("radius_bin_count", 12))
    radius_min_m = float(spec.get("radius_min_m", 1.0e-7))
    radius_max_m = float(spec.get("radius_max_m", 3.0e-5))
    if n_bins <= 0:
        raise ValueError("Neutral radius-bin count must be positive")
    if not (np.isfinite(radius_min_m) and np.isfinite(radius_max_m)):
        raise ValueError("Anonymous radius limits must be finite")
    if radius_min_m <= 0.0 or radius_max_m <= radius_min_m:
        raise ValueError("Anonymous radius limits must satisfy 0 < min < max")

    state_names = ["radius_mass"]
    configured_names = list(cfg["data"].get("state_order", state_names))
    if configured_names != state_names:
        raise ValueError(
            "The neutral radius-only interface must expose only radius_mass; "
            f"got {configured_names}"
        )
    edges = np.logspace(np.log10(radius_min_m), np.log10(radius_max_m), n_bins + 1)
    radius_bins = [
        {
            "radius_bin": index,
            "radius_min_m": float(edges[index]),
            "radius_max_m": float(edges[index + 1]),
            "radius_center_m": float(np.sqrt(edges[index] * edges[index + 1])),
        }
        for index in range(n_bins)
    ]
    target_names = [
        f"bin{bin_index:02d}_radius_mass"
        for bin_index in range(n_bins)
    ]
    state_placeholder = np.ones((rows, 1), dtype=np.float64)
    cell_placeholder = np.full((rows, n_bins), 1.0 / n_bins, dtype=np.float64)
    return state_placeholder, cell_placeholder, target_names, radius_bins, state_names


def apply_state_merge(
    states: pd.DataFrame,
    radius_states: pd.DataFrame,
    components: pd.DataFrame | None,
    state_merge: dict[str, str],
    observable_targets: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame | None]:
    if not state_merge:
        return states, radius_states, components

    states = states.copy()
    states["state"] = states["state"].replace(state_merge)
    states = (
        states.groupby(["world_id", "state"], as_index=False, sort=False)["population_contribution"]
        .sum()
    )

    radius_states = radius_states.copy()
    radius_states["state"] = radius_states["state"].replace(state_merge)
    radius_group = [
        "world_id",
        "radius_bin",
        "radius_min_m",
        "radius_max_m",
        "radius_center_m",
        "state",
    ]
    radius_states = (
        radius_states.groupby(radius_group, as_index=False, sort=False)
        .agg(
            population_contribution=("population_contribution", "sum"),
            population_fraction=("population_fraction", "sum"),
        )
    )

    if components is None:
        return states, radius_states, None

    components = components.copy()
    components["state"] = components["state"].replace(state_merge)
    component_group = [
        "world_id",
        "radius_bin",
        "radius_min_m",
        "radius_max_m",
        "radius_center_m",
        "state",
    ]
    aggregate = {"population_contribution": "sum", "population_fraction": "sum"}
    aggregate.update({f"{observable}_contribution_proxy": "sum" for observable in observable_targets})
    components = components.groupby(component_group, as_index=False, sort=False).agg(aggregate)
    return states, radius_states, components


def neutral_response_factors(
    rows: int,
    cells: int,
    observables: int,
    population_reference_m3: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return dimension-driven response placeholders with no generator labels.

    The integral uses ``N [m^-3] * g * r``.  Fixing the response reference at
    ``1 / n_star [m^3]`` makes its log10 mean ``-log10(n_star)`` so the product
    is dimensionless.  All channels are supported and the standardized neutral
    target is zero; response and gate losses must remain disabled for these
    modes.
    """

    if rows <= 0 or cells <= 0 or observables <= 0:
        raise ValueError("rows, cells, and observables must be positive")
    if not np.isfinite(population_reference_m3) or population_reference_m3 <= 0.0:
        raise ValueError("population_reference_m3 must be finite and positive")
    shape = (rows, cells, observables)
    rate_target_std = np.zeros(shape, dtype=np.float64)
    # No cell-response labels exist.  This mask is deliberately distinct from
    # ``supported`` below, which keeps the observable graph fully connected.
    rate_mask = np.zeros(shape, dtype=bool)
    gate_target = np.ones(shape, dtype=np.float64)
    rate_mean = np.full((cells, observables), -np.log10(population_reference_m3), dtype=np.float64)
    rate_std = np.ones((cells, observables), dtype=np.float64)
    supported = np.ones((cells, observables), dtype=bool)
    return rate_target_std, rate_mask, gate_target, rate_mean, rate_std, supported


def component_rate_targets(
    components: pd.DataFrame,
    world_ids: np.ndarray,
    radius_state_targets: list[str],
    observable_targets: list[str],
) -> tuple[np.ndarray, np.ndarray]:
    world_index = {int(world_id): idx for idx, world_id in enumerate(world_ids)}
    target_index = {key: idx for idx, key in enumerate(parse_radius_state_targets(radius_state_targets))}
    shape = (len(world_ids), len(radius_state_targets), len(observable_targets))
    rate_log10 = np.zeros(shape, dtype=np.float64)
    rate_mask = np.zeros(shape, dtype=bool)

    contribution_columns = [f"{observable}_contribution_proxy" for observable in observable_targets]
    for row in components[["world_id", "radius_bin", "state", "population_contribution", *contribution_columns]].itertuples(
        index=False,
        name=None,
    ):
        world_id, radius_bin, state, population, *contributions = row
        world_pos = world_index.get(int(world_id))
        target_pos = target_index.get((int(radius_bin), str(state)))
        if world_pos is None or target_pos is None or float(population) <= 1.0e-300:
            continue
        values = np.asarray(contributions, dtype=np.float64) / float(population)
        positive = np.isfinite(values) & (values > 0.0)
        rate_mask[world_pos, target_pos, positive] = True
        rate_log10[world_pos, target_pos, positive] = np.log10(values[positive])
    return rate_log10, rate_mask


def rate_transforms(
    rate_log10: np.ndarray,
    rate_mask: np.ndarray,
    train_idx: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    cells, observables = rate_log10.shape[1:]
    mean = np.zeros((cells, observables), dtype=np.float64)
    std = np.ones((cells, observables), dtype=np.float64)
    supported = np.zeros((cells, observables), dtype=bool)
    for cell in range(cells):
        for observable in range(observables):
            mask = rate_mask[train_idx, cell, observable]
            if not np.any(mask):
                continue
            values = rate_log10[train_idx, cell, observable][mask]
            mean[cell, observable] = float(values.mean())
            scale = float(values.std())
            std[cell, observable] = scale if scale > 1.0e-8 else 1.0
            supported[cell, observable] = True
    return mean, std, supported


def verify_source_integral(
    population_log10: np.ndarray,
    radius_state_fraction: np.ndarray,
    cell_rate_log10: np.ndarray,
    cell_rate_mask: np.ndarray,
    observable_raw: np.ndarray,
) -> float:
    """Verify that the prepared latent factors exactly recover the source outputs."""

    rates = np.zeros_like(cell_rate_log10, dtype=np.float64)
    rates[cell_rate_mask] = np.power(10.0, cell_rate_log10[cell_rate_mask])
    reconstructed = (
        np.power(10.0, population_log10)[:, None, None]
        * radius_state_fraction[:, :, None]
        * rates
    ).sum(axis=1)
    positive = observable_raw > 0.0
    if not np.any(positive):
        return 0.0
    relative = np.abs(reconstructed[positive] - observable_raw[positive]) / np.maximum(
        np.abs(observable_raw[positive]),
        1.0e-300,
    )
    max_error = float(relative.max())
    if not np.isfinite(max_error) or max_error > 5.0e-10:
        raise RuntimeError(f"Latent factors do not close the source integral; max relative error={max_error:.3e}")
    return max_error


def parse_radius_state_targets(targets: list[str]) -> list[tuple[int, str]]:
    parsed = []
    for target in targets:
        if not target.startswith("bin") or "_" not in target:
            raise ValueError(f"Unexpected radius-state target {target!r}")
        parsed.append((int(target[3:5]), target[6:]))
    return parsed


def verify_disjoint_conditions(outdir: Path) -> None:
    condition_sets = {}
    for split in ["train", "val", "test"]:
        frame = pd.read_csv(outdir / f"{split}_metadata.csv", usecols=["condition_id"])
        condition_sets[split] = set(frame["condition_id"].astype(int))
    overlaps = {
        "train_val": condition_sets["train"] & condition_sets["val"],
        "train_test": condition_sets["train"] & condition_sets["test"],
        "val_test": condition_sets["val"] & condition_sets["test"],
    }
    if any(overlaps.values()):
        raise RuntimeError(f"Condition leakage detected: {overlaps}")


def verify_train_val_conditions(outdir: Path) -> None:
    train = set(
        pd.read_csv(outdir / "train_metadata.csv", usecols=["condition_id"])["condition_id"].astype(int)
    )
    val = set(
        pd.read_csv(outdir / "val_metadata.csv", usecols=["condition_id"])["condition_id"].astype(int)
    )
    overlap = train & val
    if overlap:
        raise RuntimeError(f"Train/validation condition leakage detected: {overlap}")


def verify_disjoint_worlds(outdir: Path) -> None:
    world_sets = {
        split: set(
            pd.read_csv(outdir / f"{split}_metadata.csv", usecols=["world_id"])["world_id"].astype(int)
        )
        for split in ["train", "val", "test"]
    }
    overlaps = {
        "train_val": world_sets["train"] & world_sets["val"],
        "train_test": world_sets["train"] & world_sets["test"],
        "val_test": world_sets["val"] & world_sets["test"],
    }
    if any(overlaps.values()):
        raise RuntimeError(f"World leakage detected: {overlaps}")


def output_path(path: Path, suffix: str) -> Path:
    return path if not suffix else path.parent / f"{path.name}_{suffix}"


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


if __name__ == "__main__":
    main()

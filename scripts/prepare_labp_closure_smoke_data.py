"""Prepare virtual-world data for the LABP closure smoke test."""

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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/labp_closure_smoke.yaml")
    args = parser.parse_args()

    cfg = _load_yaml(ROOT / args.config)
    seed = int(cfg["run"]["seed"])
    random.seed(seed)
    rng = np.random.default_rng(seed)

    macro = pd.read_csv(ROOT / cfg["inputs"]["macro_csv"])
    states = pd.read_csv(ROOT / cfg["inputs"]["state_csv"])
    state_priors = None
    if cfg["inputs"].get("state_prior_csv"):
        state_priors = pd.read_csv(ROOT / cfg["inputs"]["state_prior_csv"])
    radius_states = None
    if cfg["inputs"].get("radius_state_csv"):
        radius_states = pd.read_csv(ROOT / cfg["inputs"]["radius_state_csv"])
    state_order = list(cfg["data"]["state_order"])
    observable_targets = list(cfg["data"]["observable_targets"])

    data = _merge_state_targets(macro, states, state_order)
    data = _merge_state_prior_targets(data, state_priors, state_order)
    radius_target, radius_target_names, radius_bins = _radius_state_targets(
        data,
        radius_states,
        state_order,
    )
    data = _add_engineered_features(data)
    feature_frame, input_features = _build_feature_frame(data, cfg)

    splits = _split_worlds(data, cfg, rng)
    outdir = ROOT / cfg["outputs"]["dataset_dir"]
    outdir.mkdir(parents=True, exist_ok=True)

    train_idx = splits["train"]
    x_mean = feature_frame.iloc[train_idx].mean(axis=0).to_numpy(dtype=np.float64)
    x_std = feature_frame.iloc[train_idx].std(axis=0, ddof=0).replace(0.0, 1.0).to_numpy(dtype=np.float64)

    eps = float(cfg["data"]["log_epsilon"])
    y_raw = data[observable_targets].to_numpy(dtype=np.float64)
    floors = _observable_log_floors(data, observable_targets, cfg, eps)
    y_for_log = np.maximum(y_raw, floors.reshape(1, -1))
    y_log = np.log10(y_for_log)
    y_mean = y_log[train_idx].mean(axis=0)
    y_std = y_log[train_idx].std(axis=0, ddof=0)
    y_std[y_std == 0.0] = 1.0

    state_target = data[state_order].to_numpy(dtype=np.float64)
    state_target = state_target / np.clip(state_target.sum(axis=1, keepdims=True), 1.0e-30, None)
    state_prior_cols = [f"prior_{state}" for state in state_order]
    state_prior_target = data[state_prior_cols].to_numpy(dtype=np.float64)
    state_prior_target = state_prior_target / np.clip(state_prior_target.sum(axis=1, keepdims=True), 1.0e-30, None)
    radius_state_target = radius_target.to_numpy(dtype=np.float64) if radius_target is not None else None

    split_rows = []
    for split_name, indices in splits.items():
        x = (feature_frame.iloc[indices].to_numpy(dtype=np.float64) - x_mean) / x_std
        y_std_values = (y_log[indices] - y_mean) / y_std
        np.savez_compressed(
            outdir / f"{split_name}.npz",
            X=x.astype(np.float32),
            y_obs=y_std_values.astype(np.float32),
            y_obs_log10=y_log[indices].astype(np.float32),
            y_obs_raw=y_raw[indices].astype(np.float32),
            y_obs_log10_floor=floors.astype(np.float32),
            y_state=state_target[indices].astype(np.float32),
            y_state_prior=state_prior_target[indices].astype(np.float32),
            y_radius_state=(
                radius_state_target[indices].astype(np.float32)
                if radius_state_target is not None
                else np.empty((len(indices), 0), dtype=np.float32)
            ),
            world_id=data.iloc[indices]["world_id"].to_numpy(dtype=np.int64),
        )
        metadata_cols = [
            "world_id",
            "condition_id",
            "reactor_type",
            "frequency_Hz",
            "pressure_Pa",
            "nuclei_mode",
            "number_density_m3",
            "eta_ac",
            "attenuation_strength",
            "spatial_focus",
            "fragmentation_strength",
            "Pa_eff_mean",
            "Pa_eff_max",
            "failure_risk_weighted_mean",
            "active_population_integral",
        ]
        data.iloc[indices][metadata_cols + observable_targets + state_order + state_prior_cols].to_csv(
            outdir / f"{split_name}_metadata.csv",
            index=False,
        )
        split_rows.append({"split": split_name, "rows": int(len(indices))})

    transforms = {
        "input_features": input_features,
        "observable_targets": observable_targets,
        "state_targets": state_order,
        "state_prior_targets": state_prior_cols,
        "radius_state_targets": radius_target_names,
        "radius_bins": radius_bins,
        "input_mean": x_mean.tolist(),
        "input_std": x_std.tolist(),
        "observable_log10_mean": y_mean.tolist(),
        "observable_log10_std": y_std.tolist(),
        "observable_log10_floor": floors.tolist(),
        "observable_log_floor_mode": cfg["data"].get("log_floor_mode", "epsilon"),
        "positive_floor_fraction": float(cfg["data"].get("positive_floor_fraction", 0.0)),
        "log_epsilon": eps,
        "source_macro_csv": cfg["inputs"]["macro_csv"],
        "source_state_csv": cfg["inputs"]["state_csv"],
        "source_state_prior_csv": cfg["inputs"].get("state_prior_csv", cfg["inputs"]["state_csv"]),
    }
    (outdir / "transforms.json").write_text(json.dumps(transforms, indent=2), encoding="utf-8")

    summary = pd.DataFrame(split_rows)
    summary["total_worlds"] = len(data)
    summary.to_csv(outdir / "summary.csv", index=False)
    feature_frame.to_csv(outdir / "feature_matrix_unstandardized.csv", index=False)
    data[["world_id", "condition_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]].to_csv(
        outdir / "world_index.csv",
        index=False,
    )

    print(f"Wrote {outdir}")
    print(summary.to_string(index=False))
    print(
        f"features={len(input_features)} observables={len(observable_targets)} "
        f"states={len(state_order)} radius_state_targets={len(radius_target_names)}"
    )


def _merge_state_targets(macro: pd.DataFrame, states: pd.DataFrame, state_order: list[str]) -> pd.DataFrame:
    fractions = _state_fraction_table(states, state_order)
    merged = macro.merge(fractions, left_on="world_id", right_index=True, how="inner")
    if len(merged) != len(macro):
        raise RuntimeError(f"State merge dropped rows: macro={len(macro)} merged={len(merged)}")
    return merged.sort_values("world_id").reset_index(drop=True)


def _merge_state_prior_targets(
    data: pd.DataFrame,
    state_priors: pd.DataFrame | None,
    state_order: list[str],
) -> pd.DataFrame:
    output = data.copy()
    if state_priors is None:
        for state in state_order:
            output[f"prior_{state}"] = output[state]
        return output
    prior = _state_fraction_table(state_priors, state_order)
    prior.columns = [f"prior_{state}" for state in state_order]
    merged = output.merge(prior, left_on="world_id", right_index=True, how="inner")
    if len(merged) != len(output):
        raise RuntimeError(f"State-prior merge dropped rows: data={len(output)} merged={len(merged)}")
    return merged.sort_values("world_id").reset_index(drop=True)


def _state_fraction_table(states: pd.DataFrame, state_order: list[str]) -> pd.DataFrame:
    pop = states.pivot_table(
        index="world_id",
        columns="state",
        values="population_contribution",
        aggfunc="sum",
        fill_value=0.0,
    )
    for state in state_order:
        if state not in pop.columns:
            pop[state] = 0.0
    pop = pop[state_order]
    fractions = pop.div(pop.sum(axis=1).replace(0.0, np.nan), axis=0).fillna(0.0)
    fractions.columns = state_order
    return fractions


def _radius_state_targets(
    data: pd.DataFrame,
    radius_states: pd.DataFrame | None,
    state_order: list[str],
) -> tuple[pd.DataFrame | None, list[str], list[dict]]:
    if radius_states is None:
        return None, [], []
    bins = (
        radius_states[["radius_bin", "radius_min_m", "radius_max_m", "radius_center_m"]]
        .drop_duplicates()
        .sort_values("radius_bin")
    )
    target_names = []
    pieces = []
    for _, bin_row in bins.iterrows():
        bin_id = int(bin_row["radius_bin"])
        for state in state_order:
            name = f"bin{bin_id:02d}_{state}"
            target_names.append(name)
            subset = radius_states[
                (radius_states["radius_bin"].astype(int) == bin_id)
                & (radius_states["state"].astype(str) == state)
            ][["world_id", "population_fraction"]].rename(columns={"population_fraction": name})
            pieces.append(subset.set_index("world_id"))
    target = pd.concat(pieces, axis=1).fillna(0.0)
    target = data[["world_id"]].merge(target, left_on="world_id", right_index=True, how="left")[target_names]
    target = target.fillna(0.0)
    row_sum = target.sum(axis=1).replace(0.0, np.nan)
    target = target.div(row_sum, axis=0).fillna(0.0)
    bin_records = [
        {
            "radius_bin": int(row["radius_bin"]),
            "radius_min_m": float(row["radius_min_m"]),
            "radius_max_m": float(row["radius_max_m"]),
            "radius_center_m": float(row["radius_center_m"]),
        }
        for _, row in bins.iterrows()
    ]
    return target, target_names, bin_records


def _add_engineered_features(data: pd.DataFrame) -> pd.DataFrame:
    data = data.copy()
    data["log10_frequency_Hz"] = np.log10(data["frequency_Hz"].to_numpy(dtype=float))
    data["pressure_MPa"] = data["pressure_Pa"].to_numpy(dtype=float) / 1.0e6
    data["log10_number_density_m3"] = np.log10(data["number_density_m3"].to_numpy(dtype=float))
    pressure = np.clip(data["pressure_Pa"].to_numpy(dtype=float), 1.0, None)
    data["Pa_eff_mean_over_pressure"] = data["Pa_eff_mean"].to_numpy(dtype=float) / pressure
    data["Pa_eff_max_over_pressure"] = data["Pa_eff_max"].to_numpy(dtype=float) / pressure
    return data


def _build_feature_frame(data: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, list[str]]:
    numeric_features = list(cfg["data"]["numeric_features"])
    categorical_cfg = dict(cfg["data"]["categorical_features"])
    pieces = [data[numeric_features].astype(float).reset_index(drop=True)]
    input_features = list(numeric_features)
    for col, categories in categorical_cfg.items():
        for category in categories:
            feature_name = f"{col}={category}"
            pieces.append((data[col].astype(str) == category).astype(float).rename(feature_name).reset_index(drop=True))
            input_features.append(feature_name)
    feature_frame = pd.concat(pieces, axis=1)
    if not np.isfinite(feature_frame.to_numpy(dtype=float)).all():
        raise RuntimeError("Non-finite values found in feature matrix")
    return feature_frame, input_features


def _observable_log_floors(
    data: pd.DataFrame,
    observable_targets: list[str],
    cfg: dict,
    eps: float,
) -> np.ndarray:
    mode = str(cfg["data"].get("log_floor_mode", "epsilon"))
    if mode == "epsilon":
        return np.full(len(observable_targets), eps, dtype=np.float64)
    if mode != "positive_min_fraction":
        raise ValueError(f"Unsupported log_floor_mode: {mode}")
    fraction = float(cfg["data"].get("positive_floor_fraction", 0.1))
    floors = []
    for target in observable_targets:
        values = data[target].to_numpy(dtype=np.float64)
        positive = values[values > 0.0]
        if len(positive) == 0:
            floors.append(eps)
        else:
            floors.append(max(float(positive.min()) * fraction, eps))
    return np.asarray(floors, dtype=np.float64)


def _split_worlds(data: pd.DataFrame, cfg: dict, rng: np.random.Generator) -> dict[str, np.ndarray]:
    split_cfg = dict(cfg["data"].get("split_strategy", {"type": "random"}))
    strategy = str(split_cfg.get("type", "random"))
    if strategy == "holdout_column":
        return _split_holdout_column(data, cfg, split_cfg, rng)
    if strategy == "group_random":
        return _split_group_random(data, cfg, split_cfg, rng)
    if strategy == "stratified_group_random":
        return _split_stratified_group_random(data, cfg, split_cfg, rng)
    if strategy != "random":
        raise ValueError(f"Unsupported split_strategy type: {strategy}")
    rows = np.arange(len(data), dtype=int)
    rng.shuffle(rows)
    n = len(rows)
    n_train = int(round(n * float(cfg["data"]["train_fraction"])))
    n_val = int(round(n * float(cfg["data"]["val_fraction"])))
    n_train = min(max(n_train, 1), n - 2)
    n_val = min(max(n_val, 1), n - n_train - 1)
    splits = {
        "train": np.sort(rows[:n_train]),
        "val": np.sort(rows[n_train : n_train + n_val]),
        "test": np.sort(rows[n_train + n_val :]),
    }
    return splits


def _split_group_random(
    data: pd.DataFrame,
    cfg: dict,
    split_cfg: dict,
    rng: np.random.Generator,
) -> dict[str, np.ndarray]:
    """Split complete groups so no group can occur in more than one split."""

    group_column = str(split_cfg.get("group_column", "condition_id"))
    if group_column not in data.columns:
        raise ValueError(f"Cannot group on unknown column {group_column!r}")
    groups = data[group_column].drop_duplicates().to_numpy()
    if len(groups) < 3:
        raise ValueError(f"Need at least three {group_column!r} groups, got {len(groups)}")
    rng.shuffle(groups)
    n_train, n_val = _split_counts(len(groups), cfg)
    group_splits = {
        "train": groups[:n_train],
        "val": groups[n_train : n_train + n_val],
        "test": groups[n_train + n_val :],
    }
    return {
        split: np.flatnonzero(data[group_column].isin(values).to_numpy())
        for split, values in group_splits.items()
    }


def _split_stratified_group_random(
    data: pd.DataFrame,
    cfg: dict,
    split_cfg: dict,
    rng: np.random.Generator,
) -> dict[str, np.ndarray]:
    """Split whole groups within physical strata.

    The default LABP condition is a reactor/frequency/pressure combination.
    Stratifying by reactor and frequency keeps those axes represented in every
    split while withholding complete pressure conditions and all of their
    nuisance-variable worlds.
    """

    group_column = str(split_cfg.get("group_column", "condition_id"))
    strata_columns = list(split_cfg.get("strata_columns", ["reactor_type", "frequency_Hz"]))
    required = [group_column, *strata_columns]
    missing = [column for column in required if column not in data.columns]
    if missing:
        raise ValueError(f"Cannot build stratified group split; missing columns {missing}")

    group_table = data[required].drop_duplicates()
    if group_table[group_column].duplicated().any():
        raise ValueError(f"Each {group_column!r} must belong to exactly one physical stratum")

    split_groups: dict[str, list[object]] = {"train": [], "val": [], "test": []}
    grouper = strata_columns[0] if len(strata_columns) == 1 else strata_columns
    for _, stratum in group_table.groupby(grouper, sort=True, dropna=False):
        groups = stratum[group_column].to_numpy(copy=True)
        if len(groups) < 3:
            raise ValueError(
                f"Every physical stratum needs at least three groups; got {len(groups)} "
                f"for {stratum[strata_columns].iloc[0].to_dict()}"
            )
        rng.shuffle(groups)
        n_train, n_val = _split_counts(len(groups), cfg)
        split_groups["train"].extend(groups[:n_train].tolist())
        split_groups["val"].extend(groups[n_train : n_train + n_val].tolist())
        split_groups["test"].extend(groups[n_train + n_val :].tolist())

    splits = {
        split: np.flatnonzero(data[group_column].isin(values).to_numpy())
        for split, values in split_groups.items()
    }
    assigned = np.concatenate(list(splits.values()))
    if len(np.unique(assigned)) != len(data):
        raise RuntimeError("Stratified group split did not assign every row exactly once")
    return splits


def _split_counts(n: int, cfg: dict) -> tuple[int, int]:
    n_train = int(round(n * float(cfg["data"]["train_fraction"])))
    n_val = int(round(n * float(cfg["data"]["val_fraction"])))
    n_train = min(max(n_train, 1), n - 2)
    n_val = min(max(n_val, 1), n - n_train - 1)
    return n_train, n_val


def _split_holdout_column(
    data: pd.DataFrame,
    cfg: dict,
    split_cfg: dict,
    rng: np.random.Generator,
) -> dict[str, np.ndarray]:
    column = str(split_cfg["column"])
    if column not in data.columns:
        raise ValueError(f"Cannot hold out unknown column {column!r}")
    values = split_cfg.get("values", split_cfg.get("value"))
    if values is None:
        raise ValueError("holdout_column split requires `value` or `values`")
    if not isinstance(values, list):
        values = [values]
    mask = _isin_with_numeric_tolerance(data[column], values)
    test = np.flatnonzero(mask)
    pool = np.flatnonzero(~mask)
    if len(test) == 0:
        raise ValueError(f"Holdout split for {column}={values!r} produced empty test set")
    if len(pool) < 3:
        raise ValueError(f"Holdout split for {column}={values!r} left too few training rows")
    train_fraction = float(cfg["data"]["train_fraction"])
    val_fraction = float(cfg["data"]["val_fraction"])
    denom = max(train_fraction + val_fraction, 1.0e-12)
    val_fraction_pool = float(split_cfg.get("val_fraction_of_pool", val_fraction / denom))
    validation_group_column = split_cfg.get("validation_group_column")
    if validation_group_column is None:
        rng.shuffle(pool)
        n_val = int(round(len(pool) * val_fraction_pool))
        n_val = min(max(n_val, 1), len(pool) - 1)
        val = pool[:n_val]
        train = pool[n_val:]
    else:
        validation_group_column = str(validation_group_column)
        if validation_group_column not in data.columns:
            raise ValueError(
                f"Cannot group holdout validation on unknown column {validation_group_column!r}"
            )
        pool_groups = data.iloc[pool][validation_group_column].drop_duplicates().to_numpy()
        if len(pool_groups) < 2:
            raise ValueError(
                f"Grouped holdout validation needs at least two {validation_group_column!r} groups"
            )
        rng.shuffle(pool_groups)
        n_val_groups = int(round(len(pool_groups) * val_fraction_pool))
        n_val_groups = min(max(n_val_groups, 1), len(pool_groups) - 1)
        val_groups = pool_groups[:n_val_groups]
        pool_frame = data.iloc[pool]
        val_mask = pool_frame[validation_group_column].isin(val_groups).to_numpy()
        val = pool[val_mask]
        train = pool[~val_mask]
    return {
        "train": np.sort(train),
        "val": np.sort(val),
        "test": np.sort(test),
    }


def _isin_with_numeric_tolerance(series: pd.Series, values: list) -> np.ndarray:
    numeric_series = pd.to_numeric(series, errors="coerce")
    numeric_values = pd.to_numeric(pd.Series(values), errors="coerce")
    if numeric_series.notna().all() and numeric_values.notna().all():
        mask = np.zeros(len(series), dtype=bool)
        array = numeric_series.to_numpy(dtype=float)
        for value in numeric_values.to_numpy(dtype=float):
            mask |= np.isclose(array, value, rtol=1.0e-9, atol=1.0e-9)
        return mask
    text_values = {str(value) for value in values}
    return series.astype(str).isin(text_values).to_numpy(dtype=bool)


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


if __name__ == "__main__":
    main()

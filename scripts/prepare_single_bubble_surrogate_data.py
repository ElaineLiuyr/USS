"""Prepare train/val/test/OOD files for the single-bubble surrogate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


P_ATM = 101_325.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/single_bubble_surrogate_v1.yaml")
    args = parser.parse_args()

    cfg = _load_yaml(ROOT / args.config)
    source_path = ROOT / cfg["source"]["low_fidelity_csv"]
    output_dir = ROOT / cfg["dataset"]["output_dir"]
    output_dir.mkdir(parents=True, exist_ok=True)

    frame = pd.read_csv(source_path)
    frame = _add_input_features(frame)

    input_features = list(cfg["dataset"]["input_features"])
    target_features = list(cfg["dataset"]["target_features"])
    eps_map = _target_eps_map(target_features, cfg["dataset"].get("log10_target_eps", {}))

    train_mask = _regression_mask(frame, input_features, target_features) & (frame["split"] == "train")
    if int(train_mask.sum()) == 0:
        raise ValueError("No valid train rows for surrogate regression")

    x_train_raw = frame.loc[train_mask, input_features].to_numpy(dtype=float)
    y_train_log = _log_targets(frame.loc[train_mask, target_features], target_features, eps_map)
    x_mean, x_std = _mean_std(x_train_raw)
    y_mean, y_std = _mean_std(y_train_log)

    transforms = {
        "input_features": input_features,
        "target_features": target_features,
        "target_log10_eps": eps_map,
        "input_mean": x_mean.tolist(),
        "input_std": x_std.tolist(),
        "target_log10_mean": y_mean.tolist(),
        "target_log10_std": y_std.tolist(),
        "failure_handling": {
            "regression_rows": "failure_flag == false and all inputs/targets finite",
            "failure_rows": "retained in metadata and excluded from regression loss",
        },
    }
    (output_dir / "transforms.json").write_text(json.dumps(transforms, indent=2), encoding="utf-8")

    all_meta = _metadata_columns(frame)
    all_meta.to_csv(output_dir / "all_rows_metadata.csv", index=False)

    summary_rows = []
    for split in ["train", "val", "test", "ood_frequency", "ood_radius"]:
        split_mask = frame["split"] == split
        valid_mask = split_mask & _regression_mask(frame, input_features, target_features)
        split_frame = frame.loc[valid_mask].copy()
        x_raw = split_frame[input_features].to_numpy(dtype=float)
        y_raw = split_frame[target_features].to_numpy(dtype=float)
        y_log = _log_targets(split_frame[target_features], target_features, eps_map)
        x = (x_raw - x_mean) / x_std
        y = (y_log - y_mean) / y_std
        sample_weight = _sample_weights(split_frame, cfg["dataset"].get("sample_weighting", {}))

        np.savez_compressed(
            output_dir / f"{split}.npz",
            X=x.astype(np.float32),
            y=y.astype(np.float32),
            y_log10=y_log.astype(np.float32),
            y_raw=y_raw.astype(np.float64),
            sample_weight=sample_weight.astype(np.float32),
            sample_id=split_frame["sample_id"].to_numpy(dtype=np.int64),
            row_index=split_frame.index.to_numpy(dtype=np.int64),
        )
        split_metadata = _metadata_columns(split_frame)
        split_metadata["sample_weight"] = sample_weight
        split_metadata.to_csv(output_dir / f"metadata_{split}.csv", index=False)

        failure_frame = frame.loc[split_mask].copy()
        failure_x_raw = failure_frame[input_features].replace([np.inf, -np.inf], np.nan)
        finite_input = failure_x_raw.notna().all(axis=1)
        failure_frame = failure_frame.loc[finite_input].copy()
        failure_x_raw = failure_frame[input_features].to_numpy(dtype=float)
        failure_x = (failure_x_raw - x_mean) / x_std
        failure_y = failure_frame["failure_flag"].astype(bool).to_numpy(dtype=np.float32)
        np.savez_compressed(
            output_dir / f"failure_{split}.npz",
            X=failure_x.astype(np.float32),
            y=failure_y.astype(np.float32),
            sample_id=failure_frame["sample_id"].to_numpy(dtype=np.int64),
            row_index=failure_frame.index.to_numpy(dtype=np.int64),
        )
        _metadata_columns(failure_frame).to_csv(output_dir / f"failure_metadata_{split}.csv", index=False)

        total = int(split_mask.sum())
        failures = int(frame.loc[split_mask, "failure_flag"].astype(bool).sum())
        valid = int(valid_mask.sum())
        summary_rows.append(
            {
                "split": split,
                "total_rows": total,
                "valid_regression_rows": valid,
                "excluded_rows": total - valid,
                "failure_rows": failures,
                "failure_fraction": failures / total if total else 0.0,
                "sample_weight_min": float(sample_weight.min()) if len(sample_weight) else 0.0,
                "sample_weight_mean": float(sample_weight.mean()) if len(sample_weight) else 0.0,
                "sample_weight_max": float(sample_weight.max()) if len(sample_weight) else 0.0,
                "failure_classifier_rows": int(len(failure_frame)),
                "failure_classifier_positive_rows": int(failure_y.sum()),
            }
        )

    summary = pd.DataFrame(summary_rows)
    summary.to_csv(output_dir / "summary.csv", index=False)
    print(f"Wrote {output_dir}")
    print(summary.to_string(index=False))


def _add_input_features(frame: pd.DataFrame) -> pd.DataFrame:
    output = frame.copy()
    frequency = np.maximum(output["frequency_Hz"].to_numpy(dtype=float), 1.0e-30)
    pressure = np.maximum(output["pressure_amplitude_Pa"].to_numpy(dtype=float), 0.0)
    r0 = np.maximum(output["R0_m"].to_numpy(dtype=float), 1.0e-30)
    viscosity = np.maximum(output["viscosity_Pa_s"].to_numpy(dtype=float), 1.0e-30)
    r_res = _minnaert_radius(frequency)

    output["log10_frequency_Hz"] = np.log10(frequency)
    output["pressure_MPa"] = pressure / 1.0e6
    output["log10_R0_m"] = np.log10(r0)
    output["log10_viscosity_Pa_s"] = np.log10(viscosity)
    output["log10_R0_over_minnaert"] = np.log10(np.maximum(r0 / r_res, 1.0e-30))
    output["pressure_over_static"] = pressure / P_ATM
    output["mechanical_index_proxy"] = pressure / np.sqrt(frequency)
    return output


def _minnaert_radius(frequency_Hz: np.ndarray) -> np.ndarray:
    gamma = 1.4
    p0 = P_ATM
    rho = 997.0
    return (1.0 / (2.0 * np.pi * frequency_Hz)) * np.sqrt(3.0 * gamma * p0 / rho)


def _regression_mask(
    frame: pd.DataFrame,
    input_features: list[str],
    target_features: list[str],
) -> pd.Series:
    failure = frame["failure_flag"].astype(bool)
    numeric = frame[input_features + target_features].replace([np.inf, -np.inf], np.nan)
    finite = numeric.notna().all(axis=1)
    nonnegative_targets = (frame[target_features] >= 0.0).all(axis=1)
    return (~failure) & finite & nonnegative_targets


def _log_targets(
    target_frame: pd.DataFrame,
    target_features: list[str],
    eps_map: dict[str, float],
) -> np.ndarray:
    columns = []
    for name in target_features:
        values = target_frame[name].to_numpy(dtype=float)
        columns.append(np.log10(np.maximum(values, eps_map[name])))
    return np.column_stack(columns)


def _target_eps_map(target_features: list[str], cfg: dict) -> dict[str, float]:
    default = float(cfg.get("default", 1.0e-300))
    return {name: float(cfg.get(name, default)) for name in target_features}


def _sample_weights(frame: pd.DataFrame, cfg: dict) -> np.ndarray:
    weights = np.ones(len(frame), dtype=float)
    if not cfg or not bool(cfg.get("enabled", False)):
        return weights

    state_weights = cfg.get("state_weights", {})
    if "pi_phys_dominant_state" in frame and state_weights:
        weights *= frame["pi_phys_dominant_state"].map(lambda x: float(state_weights.get(x, 1.0))).to_numpy()

    if "Tmax_K" in frame:
        tmax = frame["Tmax_K"].to_numpy(dtype=float)
        for item in cfg.get("tmax_multipliers", []):
            weights *= np.where(tmax >= float(item["threshold_K"]), float(item["multiplier"]), 1.0)

    if "Phi_collapse_work_low" in frame:
        collapse_work = frame["Phi_collapse_work_low"].to_numpy(dtype=float)
        for item in cfg.get("collapse_work_multipliers", []):
            weights *= np.where(collapse_work >= float(item["threshold"]), float(item["multiplier"]), 1.0)

    weights = np.nan_to_num(weights, nan=1.0, posinf=1.0, neginf=1.0)
    weights = np.clip(weights, 0.05, 50.0)
    if bool(cfg.get("normalize_mean", True)) and len(weights):
        mean = weights.mean()
        if mean > 0:
            weights = weights / mean
    return weights


def _mean_std(values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mean = values.mean(axis=0)
    std = values.std(axis=0)
    std = np.where(std < 1.0e-12, 1.0, std)
    return mean, std


def _metadata_columns(frame: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "sample_id",
        "stratum",
        "split",
        "frequency_Hz",
        "pressure_amplitude_Pa",
        "R0_m",
        "failure_flag",
        "failure_reason",
        "pi_phys_dominant_state",
        "pi_phys_dominant_probability",
    ]
    available = [col for col in columns if col in frame.columns]
    return frame[available].copy()


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


if __name__ == "__main__":
    main()

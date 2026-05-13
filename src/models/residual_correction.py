"""Residual correction utilities for reduced-chemistry sensitivity targets."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


LOG_EPS = 1.0e-300
TARGETS = (
    "Delta_log10_OH_high_minus_low",
    "Delta_log10_H2O2_high_minus_low",
    "Delta_log10_red_high_minus_low",
    "Delta_log10_consume_high_minus_low",
)
PRIMARY_TARGETS = (
    "Delta_log10_OH_high_minus_low",
    "Delta_log10_H2O2_high_minus_low",
)
TARGET_TO_LOW_HIGH = {
    "Delta_log10_OH_high_minus_low": ("Phi_OH_low", "Phi_OH_high"),
    "Delta_log10_H2O2_high_minus_low": ("Phi_H2O2_low", "Phi_H2O2_high"),
    "Delta_log10_red_high_minus_low": ("Phi_red_low", "Phi_red_high"),
    "Delta_log10_consume_high_minus_low": ("Phi_consume_low", "Phi_consume_high"),
}

RAW_FEATURES = (
    "temperature_K",
    "viscosity_Pa_s",
    "surface_tension_N_m",
    "gas_saturation",
    "Rmax_over_R0",
    "Rmin_over_R0",
    "pi_phys_s0_low_activity",
    "pi_phys_s1_interfacial_ros",
    "pi_phys_s2_radical_producing",
    "pi_phys_s3_sl_active",
    "pi_phys_s4_over_hot_consuming",
    "pi_phys_dominant_probability",
)
LOG_FEATURES = (
    "frequency_Hz",
    "pressure_amplitude_Pa",
    "R0_m",
    "Tmax_K",
    "max_wall_velocity_m_s",
    "collapse_severity",
    "E_abs_proxy_J",
    "Phi_OH_low",
    "Phi_H2O2_low",
    "Phi_H2O2_bubble_low",
    "Phi_H2O2_recomb_low",
    "Phi_SL_low",
    "Phi_interface_low",
    "Phi_red_low",
    "Phi_consume_low",
    "Phi_collapse_work_low",
)
CATEGORICAL_FEATURES = ("pi_phys_dominant_state",)


@dataclass(frozen=True)
class ResidualCorrectionSpec:
    """Configuration for residual correction model training."""

    target_clip_min: float = -80.0
    target_clip_max: float = 25.0
    random_state: int = 20260512


def prepare_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Create model features from low-fidelity single-bubble outputs."""

    out = pd.DataFrame(index=frame.index)
    for column in RAW_FEATURES:
        out[column] = pd.to_numeric(frame[column], errors="coerce") if column in frame else np.nan
    for column in LOG_FEATURES:
        values = pd.to_numeric(frame[column], errors="coerce") if column in frame else np.nan
        out[f"log10_{column}"] = np.log10(np.clip(values, LOG_EPS, None))
    for column in CATEGORICAL_FEATURES:
        out[column] = frame[column].astype(str) if column in frame else "missing"
    return out


def target_frame(
    frame: pd.DataFrame,
    targets: Iterable[str] = TARGETS,
    spec: ResidualCorrectionSpec | None = None,
) -> pd.DataFrame:
    """Return clipped residual targets for training."""

    spec = spec or ResidualCorrectionSpec()
    out = pd.DataFrame(index=frame.index)
    for target in targets:
        values = pd.to_numeric(frame[target], errors="coerce")
        out[target] = np.clip(values, spec.target_clip_min, spec.target_clip_max)
    return out


def valid_training_rows(frame: pd.DataFrame, targets: Iterable[str] = TARGETS) -> pd.Series:
    """Rows with successful reduced-chemistry sensitivity targets."""

    mask = ~frame["hf_failure_flag"].astype(bool)
    for target in targets:
        mask &= pd.to_numeric(frame[target], errors="coerce").notna()
    return mask


def build_residual_model(random_state: int = 20260512) -> Pipeline:
    """Build a tree-based residual correction regressor."""

    numeric_features = list(RAW_FEATURES) + [f"log10_{column}" for column in LOG_FEATURES]
    categorical_features = list(CATEGORICAL_FEATURES)
    preprocess = ColumnTransformer(
        transformers=[
            (
                "numeric",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                numeric_features,
            ),
            (
                "categorical",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]
                ),
                categorical_features,
            ),
        ],
        remainder="drop",
    )
    regressor = HistGradientBoostingRegressor(
        loss="squared_error",
        learning_rate=0.05,
        max_iter=500,
        max_leaf_nodes=31,
        min_samples_leaf=12,
        l2_regularization=0.05,
        random_state=random_state,
    )
    return Pipeline([("preprocess", preprocess), ("regressor", regressor)])


def evaluate_predictions(
    split: str,
    target: str,
    y_true_delta: np.ndarray,
    y_pred_delta: np.ndarray,
    low_values: np.ndarray,
    high_values: np.ndarray,
) -> dict[str, float | str]:
    """Compute residual and corrected-log metrics."""

    low_log = np.log10(np.clip(low_values, LOG_EPS, None))
    del high_values
    pred_high_log = low_log + y_pred_delta
    target_high_log = low_log + y_true_delta
    return {
        "split": split,
        "target": target,
        "rows": int(len(y_true_delta)),
        "delta_mae": float(mean_absolute_error(y_true_delta, y_pred_delta)),
        "delta_rmse": float(mean_squared_error(y_true_delta, y_pred_delta) ** 0.5),
        "delta_r2": _safe_r2(y_true_delta, y_pred_delta),
        "corrected_log10_mae": float(mean_absolute_error(target_high_log, pred_high_log)),
        "corrected_log10_rmse": float(mean_squared_error(target_high_log, pred_high_log) ** 0.5),
    }


def _safe_r2(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    if len(y_true) < 2 or np.nanstd(y_true) == 0.0:
        return np.nan
    return float(r2_score(y_true, y_pred))

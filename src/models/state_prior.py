"""Physics-defined soft priors for LABP bubble activity states."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np
import pandas as pd


STATE_NAMES = (
    "s0_low_activity",
    "s1_interfacial_ros",
    "s2_radical_producing",
    "s3_sl_active",
    "s4_over_hot_consuming",
)


@dataclass(frozen=True)
class StatePriorParams:
    """Parameters controlling the soft state partition."""

    temperature_scale_K: float = 5_000.0
    expansion_scale: float = 8.0
    collapse_work_scale: float = 1.0e-5
    energy_scale_J: float = 1.0e-8
    log_eps: float = 1.0e-300
    softmax_temperature: float = 0.75
    over_hot_T_mid_K: float = 5_000.0
    over_hot_T_width_K: float = 500.0
    over_hot_gate_weight: float = 2.2
    over_hot_red_weight: float = 1.8
    over_hot_temp_weight: float = 0.8
    over_hot_collapse_weight: float = 0.4
    over_hot_inactive_penalty_weight: float = 1.3
    over_hot_score_boost: float = 2.0
    sl_over_hot_penalty_weight: float = 0.0
    radical_over_hot_penalty_weight: float = 0.0


def state_scores_from_features(
    features: Mapping[str, float] | pd.DataFrame,
    params: StatePriorParams | None = None,
) -> np.ndarray:
    """Return unnormalized state scores for one row or a feature table."""

    params = params or StatePriorParams()
    table = _as_dataframe(features)

    Rmax = _series(table, "Rmax_over_R0")
    Tmax = _series(table, "Tmax_K")
    Eabs = _series(table, "E_abs_proxy_J")
    Phi_OH = _series(table, "Phi_OH_low")
    Phi_H2O2 = _series(table, "Phi_H2O2_low")
    Phi_SL = _series(table, "Phi_SL_low")
    Phi_interface = _series(table, "Phi_interface_low")
    Phi_red = _series(table, "Phi_red_low")
    Phi_consume = _series(table, "Phi_consume_low", fallback=Phi_red)
    Phi_collapse_work = _series(table, "Phi_collapse_work_low")
    failure = _series(table, "failure")

    log_oh = _log_feature(Phi_OH, params.log_eps)
    log_h2o2 = _log_feature(Phi_H2O2, params.log_eps)
    log_sl = _log_feature(Phi_SL, params.log_eps)
    log_interface = _log_feature(Phi_interface, params.log_eps)
    log_red = _log_feature(Phi_red + Phi_consume, params.log_eps)

    radical_strength = 0.55 * log_oh + 0.45 * log_h2o2
    interface_strength = log_interface
    sl_strength = log_sl
    red_strength = log_red

    temp_norm = _bounded_positive(Tmax / params.temperature_scale_K)
    expansion_norm = _bounded_positive(np.log1p(np.maximum(Rmax - 1.0, 0.0)) / np.log1p(params.expansion_scale))
    energy_norm = _bounded_positive(np.log1p(np.maximum(Eabs, 0.0) / params.energy_scale_J))
    collapse_norm = _bounded_positive(
        np.log1p(np.maximum(Phi_collapse_work, 0.0) / params.collapse_work_scale)
    )
    over_hot_gate = _smooth_step(Tmax, params.over_hot_T_mid_K, params.over_hot_T_width_K)

    chemistry_activity = _rank01(
        np.maximum.reduce([radical_strength, interface_strength, sl_strength, red_strength])
    )
    radical_rank = _rank01(radical_strength)
    interface_rank = _rank01(interface_strength)
    sl_rank = _rank01(sl_strength)
    red_rank = _rank01(red_strength)

    stable_score = (
        2.0 * (1.0 - expansion_norm)
        + 1.4 * (1.0 - temp_norm)
        + 1.0 * (1.0 - energy_norm)
        + 1.0 * (1.0 - chemistry_activity)
        - 2.0 * failure
    )
    interface_score = (
        1.8 * interface_rank
        + 0.8 * expansion_norm
        + 0.4 * (1.0 - sl_rank)
        + 0.3 * (1.0 - over_hot_gate)
        - 1.5 * failure
    )
    radical_score = (
        2.0 * radical_rank
        + 0.6 * temp_norm
        + 0.4 * collapse_norm
        + 0.5 * (1.0 - red_rank)
        + 0.5 * (1.0 - over_hot_gate)
        - params.radical_over_hot_penalty_weight * over_hot_gate
        - 1.5 * failure
    )
    sl_score = (
        2.2 * sl_rank
        + 0.9 * temp_norm
        + 0.7 * collapse_norm
        + 0.2 * expansion_norm
        - params.sl_over_hot_penalty_weight * over_hot_gate
        - 1.2 * failure
    )
    over_hot_score = (
        params.over_hot_gate_weight * over_hot_gate
        + params.over_hot_red_weight * red_rank * over_hot_gate
        + params.over_hot_temp_weight * temp_norm * over_hot_gate
        + params.over_hot_collapse_weight * collapse_norm * over_hot_gate
        + params.over_hot_score_boost * over_hot_gate
        - params.over_hot_inactive_penalty_weight * (1.0 - over_hot_gate)
        - 1.2 * failure
    )

    return np.column_stack(
        [
            stable_score,
            interface_score,
            radical_score,
            sl_score,
            over_hot_score,
        ]
    )


def pi_phys_from_features(
    features: Mapping[str, float] | pd.DataFrame,
    params: StatePriorParams | None = None,
) -> np.ndarray:
    """Return soft state probabilities ordered according to `STATE_NAMES`."""

    params = params or StatePriorParams()
    scores = state_scores_from_features(features, params=params)
    return _softmax(scores / params.softmax_temperature, axis=1)


def append_state_priors(
    frame: pd.DataFrame,
    params: StatePriorParams | None = None,
    prefix: str = "pi_phys",
) -> pd.DataFrame:
    """Return a copy of `frame` with state prior probabilities and labels."""

    output = frame.copy()
    probabilities = pi_phys_from_features(output, params=params)
    for idx, name in enumerate(STATE_NAMES):
        output[f"{prefix}_{name}"] = probabilities[:, idx]
    dominant_idx = np.argmax(probabilities, axis=1)
    output[f"{prefix}_dominant_state"] = [STATE_NAMES[idx] for idx in dominant_idx]
    output[f"{prefix}_dominant_probability"] = probabilities[np.arange(len(output)), dominant_idx]
    return output


def _as_dataframe(features: Mapping[str, float] | pd.DataFrame) -> pd.DataFrame:
    if isinstance(features, pd.DataFrame):
        return features
    return pd.DataFrame([dict(features)])


def _series(
    table: pd.DataFrame,
    key: str,
    fallback: np.ndarray | None = None,
) -> np.ndarray:
    if key in table:
        values = table[key].to_numpy(dtype=float)
    elif fallback is not None:
        values = np.asarray(fallback, dtype=float)
    else:
        values = np.zeros(len(table), dtype=float)
    return np.nan_to_num(values, nan=0.0, posinf=0.0, neginf=0.0)


def _log_feature(values: np.ndarray, eps: float) -> np.ndarray:
    logged = np.log10(np.maximum(values, eps))
    return np.nan_to_num(logged, nan=np.log10(eps), posinf=0.0, neginf=np.log10(eps))


def _rank01(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    if values.size == 1:
        return np.array([1.0 if values[0] > -250 else 0.0])
    lo, hi = np.nanpercentile(values, [5.0, 95.0])
    if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        return np.zeros_like(values)
    return np.clip((values - lo) / (hi - lo), 0.0, 1.0)


def _bounded_positive(values: np.ndarray) -> np.ndarray:
    return np.clip(values, 0.0, 1.0)


def _smooth_step(x: np.ndarray, center: float, width: float) -> np.ndarray:
    z = np.clip((x - center) / max(width, 1.0e-12), -60.0, 60.0)
    return 1.0 / (1.0 + np.exp(-z))


def _softmax(scores: np.ndarray, axis: int) -> np.ndarray:
    centered = scores - np.max(scores, axis=axis, keepdims=True)
    exp_scores = np.exp(centered)
    return exp_scores / np.sum(exp_scores, axis=axis, keepdims=True)

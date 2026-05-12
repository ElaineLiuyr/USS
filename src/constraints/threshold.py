"""Cavitation-threshold constraint for physics-defined state priors."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


STATE_COLUMNS = [
    "pi_phys_s0_low_activity",
    "pi_phys_s1_interfacial_ros",
    "pi_phys_s2_radical_producing",
    "pi_phys_s3_sl_active",
    "pi_phys_s4_over_hot_consuming",
]
STRONG_STATE_COLUMNS = [
    "pi_phys_s2_radical_producing",
    "pi_phys_s3_sl_active",
    "pi_phys_s4_over_hot_consuming",
]


@dataclass(frozen=True)
class CavitationThresholdParams:
    """Parameters for an idealized soft cavitation-threshold gate."""

    base_pressure_Pa: float = 150_000.0
    mismatch_weight: float = 0.35
    gate_width_Pa: float = 45_000.0
    min_strong_gate: float = 0.02
    gamma: float = 1.4
    ambient_pressure_Pa: float = 101_325.0
    rho_kg_m3: float = 997.0


def apply_cavitation_threshold(
    table: pd.DataFrame,
    *,
    enabled: bool,
    disable_threshold: bool,
    params: CavitationThresholdParams | None = None,
) -> dict[str, float | bool]:
    """Apply a soft threshold penalty to s2-s4 state probabilities.

    `P_th(R0,f)` is an idealized resonance-aware threshold. Below it, the
    radical-producing, SL-active and over-hot states are multiplied by a smooth
    gate and all state probabilities are renormalized. The constraint is meant
    to prevent strong-collapse state mass below the plausible cavitation
    threshold; it is not a calibrated experimental threshold model.
    """

    params = params or CavitationThresholdParams()
    p_eff = _column(table, "pressure_eff_Pa", "pressure_amplitude_Pa")
    radius = _column(table, "R0_m")
    frequency = _column(table, "frequency_Hz")
    weight = _population_weight(table)

    p_threshold = cavitation_threshold_pressure(radius, frequency, params)
    raw_gate = threshold_gate(p_eff, p_threshold, params)
    applied_gate = raw_gate if enabled and not disable_threshold else np.ones(len(table), dtype=float)

    strong_before = _strong_probability(table)
    table["cavitation_threshold_Pa"] = p_threshold
    table["cavitation_threshold_ratio"] = p_eff / np.maximum(p_threshold, 1.0e-300)
    table["cavitation_threshold_gate"] = raw_gate
    table["cavitation_threshold_applied_gate"] = applied_gate
    table["cavitation_threshold_active"] = p_eff < p_threshold
    table["pi_phys_strong_mass_before_threshold"] = strong_before

    if enabled and not disable_threshold:
        for col in STRONG_STATE_COLUMNS:
            table[col] = table[col].to_numpy(dtype=float) * applied_gate
        _renormalize_state_columns(table)

    strong_after = _strong_probability(table)
    table["pi_phys_strong_mass_after_threshold"] = strong_after
    table["pi_phys_strong_mass_threshold_suppressed"] = np.maximum(strong_before - strong_after, 0.0)
    _update_dominant_state(table)

    total_weight = float(np.sum(weight))
    if total_weight <= 0.0:
        total_weight = 1.0
    strong_before_integral = float(np.sum(weight * strong_before))
    suppressed_integral = float(np.sum(weight * np.maximum(strong_before - strong_after, 0.0)))
    return {
        "cavitation_threshold_enabled": bool(enabled),
        "cavitation_threshold_applied": bool(enabled and not disable_threshold),
        "cavitation_threshold_below_fraction_weighted": float(np.sum(weight * (p_eff < p_threshold)) / total_weight),
        "cavitation_threshold_gate_weighted_mean": float(np.sum(weight * raw_gate) / total_weight),
        "cavitation_threshold_applied_gate_weighted_mean": float(np.sum(weight * applied_gate) / total_weight),
        "cavitation_threshold_pressure_weighted_mean_Pa": float(np.sum(weight * p_threshold) / total_weight),
        "cavitation_threshold_ratio_weighted_median": _weighted_quantile(
            p_eff / np.maximum(p_threshold, 1.0e-300), weight, 0.5
        ),
        "cavitation_threshold_strong_mass_before": strong_before_integral,
        "cavitation_threshold_strong_mass_after": float(np.sum(weight * strong_after)),
        "cavitation_threshold_strong_mass_suppressed": suppressed_integral,
        "cavitation_threshold_strong_suppressed_fraction": (
            suppressed_integral / strong_before_integral if strong_before_integral > 0.0 else 0.0
        ),
    }


def cavitation_threshold_pressure(
    radius_m: np.ndarray,
    frequency_Hz: np.ndarray,
    params: CavitationThresholdParams | None = None,
) -> np.ndarray:
    """Return an idealized resonance-aware threshold pressure."""

    params = params or CavitationThresholdParams()
    radius = np.maximum(np.asarray(radius_m, dtype=float), 1.0e-12)
    frequency = np.maximum(np.asarray(frequency_Hz, dtype=float), 1.0)
    r_res = minnaert_radius(
        frequency,
        gamma=params.gamma,
        ambient_pressure_Pa=params.ambient_pressure_Pa,
        rho_kg_m3=params.rho_kg_m3,
    )
    mismatch = np.abs(np.log(radius / np.maximum(r_res, 1.0e-12)))
    return params.base_pressure_Pa * (1.0 + params.mismatch_weight * mismatch**2)


def minnaert_radius(
    frequency_Hz: np.ndarray,
    *,
    gamma: float = 1.4,
    ambient_pressure_Pa: float = 101_325.0,
    rho_kg_m3: float = 997.0,
) -> np.ndarray:
    """Return the Minnaert resonance radius proxy for frequency."""

    frequency = np.maximum(np.asarray(frequency_Hz, dtype=float), 1.0)
    velocity_scale = np.sqrt(3.0 * float(gamma) * float(ambient_pressure_Pa) / float(rho_kg_m3))
    return velocity_scale / (2.0 * np.pi * frequency)


def threshold_gate(
    pressure_Pa: np.ndarray,
    threshold_Pa: np.ndarray,
    params: CavitationThresholdParams | None = None,
) -> np.ndarray:
    """Return the soft multiplicative gate for strong-collapse states."""

    params = params or CavitationThresholdParams()
    z = np.clip((np.asarray(pressure_Pa, dtype=float) - np.asarray(threshold_Pa, dtype=float)) / params.gate_width_Pa, -60.0, 60.0)
    sigmoid = 1.0 / (1.0 + np.exp(-z))
    min_gate = np.clip(float(params.min_strong_gate), 0.0, 1.0)
    return min_gate + (1.0 - min_gate) * sigmoid


def _population_weight(table: pd.DataFrame) -> np.ndarray:
    weight = (
        table["n_density_m3_m"].to_numpy(dtype=float)
        * table["dR_m"].to_numpy(dtype=float)
        * table["space_weight"].to_numpy(dtype=float)
    )
    if "failure_risk" in table:
        risk = np.clip(table["failure_risk"].to_numpy(dtype=float), 0.0, 1.0)
    else:
        risk = np.zeros(len(table), dtype=float)
    return weight * (1.0 - 0.5 * risk)


def _strong_probability(table: pd.DataFrame) -> np.ndarray:
    values = np.zeros(len(table), dtype=float)
    for col in STRONG_STATE_COLUMNS:
        values += table[col].to_numpy(dtype=float)
    return values


def _renormalize_state_columns(table: pd.DataFrame) -> None:
    total = np.zeros(len(table), dtype=float)
    for col in STATE_COLUMNS:
        values = np.nan_to_num(table[col].to_numpy(dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
        table[col] = np.maximum(values, 0.0)
        total += table[col].to_numpy(dtype=float)
    total = np.maximum(total, 1.0e-300)
    for col in STATE_COLUMNS:
        table[col] = table[col].to_numpy(dtype=float) / total


def _update_dominant_state(table: pd.DataFrame) -> None:
    state_names = [col.replace("pi_phys_", "") for col in STATE_COLUMNS]
    probs = table[STATE_COLUMNS].to_numpy(dtype=float)
    dominant = np.argmax(probs, axis=1)
    table["pi_phys_dominant_state"] = [state_names[idx] for idx in dominant]
    table["pi_phys_dominant_probability"] = probs[np.arange(len(table)), dominant]


def _column(table: pd.DataFrame, column: str, fallback: str | None = None) -> np.ndarray:
    if column in table:
        values = table[column]
    elif fallback is not None and fallback in table:
        values = table[fallback]
    else:
        raise KeyError(column)
    if isinstance(values, pd.DataFrame):
        values = values.iloc[:, 0]
    return values.to_numpy(dtype=float)


def _weighted_quantile(values: np.ndarray, weights: np.ndarray, quantile: float) -> float:
    values = np.asarray(values, dtype=float)
    weights = np.asarray(weights, dtype=float)
    mask = np.isfinite(values) & np.isfinite(weights) & (weights > 0.0)
    if not mask.any():
        return 0.0
    values = values[mask]
    weights = weights[mask]
    order = np.argsort(values)
    values = values[order]
    weights = weights[order]
    cdf = np.cumsum(weights) / np.sum(weights)
    return float(np.interp(float(quantile), cdf, values))

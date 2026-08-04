"""Chemistry-blind soft states derived only from bubble mechanics.

This module intentionally lives beside the legacy ``state_prior`` module so
that old artefacts remain reproducible.  The public functions below never read
OH, H2O2, SL, interfacial, reducing, or other observable-proxy columns.  They
therefore provide an auditable state path that cannot reuse the fields later
integrated into virtual observable targets.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np
import pandas as pd


MECHANICAL_STATE_NAMES = (
    "m0_quiescent",
    "m1_stable_expansion",
    "m2_inertial_collapse",
    "m3_hot_collapse",
    "m4_extreme_collapse",
)

# Keep this allow-list explicit.  It is also written to generated metadata so
# that the state/target separation can be checked without inspecting code.
MECHANICAL_STATE_FEATURES = (
    "R0_m",
    "Rmax_over_R0",
    "Rmin_over_R0",
    "Tmax_K",
    "max_wall_velocity_m_s",
    "collapse_severity",
    "E_abs_proxy_J",
)


@dataclass(frozen=True)
class MechanicalStatePriorParams:
    """Fixed reference scales for the chemistry-blind soft partition.

    All score inputs are nondimensionalized before they are combined.  The
    collapse-severity scale follows from ``R0 * a_c / c_l**2`` because the
    solver defines ``a_c = max((-Rdot)_+**2 / R0)``.
    """

    liquid_sound_speed_m_s: float = 1_480.0
    ambient_temperature_K: float = 298.15
    absorbed_energy_reference_J: float = 1.0e-9
    expansion_mid: float = 4.0
    expansion_log_width: float = 0.45
    compression_mid: float = 0.55
    compression_log_width: float = 0.40
    wall_mach_mid: float = 0.08
    wall_mach_width: float = 0.035
    thermal_ratio_mid: float = 3.0
    thermal_log_width: float = 0.35
    extreme_thermal_ratio_mid: float = 12.0
    extreme_thermal_log_width: float = 0.30
    energy_log10_mid: float = 0.0
    energy_log10_width: float = 0.8
    collapse_index_mid: float = 0.05
    collapse_index_width: float = 0.025
    softmax_temperature: float = 0.65
    eps: float = 1.0e-30

    def validate(self) -> None:
        positive = {
            "liquid_sound_speed_m_s": self.liquid_sound_speed_m_s,
            "ambient_temperature_K": self.ambient_temperature_K,
            "absorbed_energy_reference_J": self.absorbed_energy_reference_J,
            "expansion_log_width": self.expansion_log_width,
            "compression_log_width": self.compression_log_width,
            "wall_mach_width": self.wall_mach_width,
            "thermal_log_width": self.thermal_log_width,
            "extreme_thermal_log_width": self.extreme_thermal_log_width,
            "energy_log10_width": self.energy_log10_width,
            "collapse_index_width": self.collapse_index_width,
            "softmax_temperature": self.softmax_temperature,
            "eps": self.eps,
        }
        for name, value in positive.items():
            if not np.isfinite(value) or value <= 0.0:
                raise ValueError(f"{name} must be finite and positive; got {value!r}")


def mechanical_state_scores(
    features: Mapping[str, float] | pd.DataFrame,
    params: MechanicalStatePriorParams | None = None,
) -> np.ndarray:
    """Return five chemistry-blind state scores.

    Missing mechanical inputs are rejected rather than silently replaced.  A
    strict input contract makes accidental fallback to a chemistry proxy much
    easier to detect in generated-data audits.
    """

    cfg = params or MechanicalStatePriorParams()
    cfg.validate()
    table = _as_dataframe(features)
    missing = [column for column in MECHANICAL_STATE_FEATURES if column not in table]
    if missing:
        raise KeyError(f"Mechanical state prior is missing required columns: {missing}")

    radius = _finite_nonnegative(table, "R0_m")
    expansion_ratio = np.maximum(_finite_nonnegative(table, "Rmax_over_R0"), cfg.eps)
    minimum_ratio = np.maximum(_finite_nonnegative(table, "Rmin_over_R0"), cfg.eps)
    maximum_temperature = np.maximum(_finite_nonnegative(table, "Tmax_K"), cfg.eps)
    wall_speed = _finite_nonnegative(table, "max_wall_velocity_m_s")
    collapse_severity = _finite_nonnegative(table, "collapse_severity")
    absorbed_energy = _finite_nonnegative(table, "E_abs_proxy_J")

    expansion = _sigmoid(
        (np.log(expansion_ratio) - np.log(cfg.expansion_mid)) / cfg.expansion_log_width
    )
    compression = _sigmoid(
        (np.log(cfg.compression_mid) - np.log(minimum_ratio)) / cfg.compression_log_width
    )
    wall_mach = wall_speed / cfg.liquid_sound_speed_m_s
    fast_wall = _sigmoid((wall_mach - cfg.wall_mach_mid) / cfg.wall_mach_width)
    thermal_ratio = maximum_temperature / cfg.ambient_temperature_K
    hot = _sigmoid(
        (np.log(thermal_ratio) - np.log(cfg.thermal_ratio_mid)) / cfg.thermal_log_width
    )
    extreme_hot = _sigmoid(
        (np.log(thermal_ratio) - np.log(cfg.extreme_thermal_ratio_mid))
        / cfg.extreme_thermal_log_width
    )
    energy_ratio = absorbed_energy / cfg.absorbed_energy_reference_J
    energetic = _sigmoid(
        (np.log10(np.maximum(energy_ratio, cfg.eps)) - cfg.energy_log10_mid)
        / cfg.energy_log10_width
    )
    collapse_index = radius * collapse_severity / cfg.liquid_sound_speed_m_s**2
    strong_collapse = _sigmoid(
        (collapse_index - cfg.collapse_index_mid) / cfg.collapse_index_width
    )

    activity = np.maximum.reduce([expansion, fast_wall, energetic, strong_collapse])
    quiescent_score = 3.0 * (1.0 - activity) + 1.2 * (1.0 - hot)
    stable_expansion_score = (
        1.8 * expansion
        + 1.0 * (1.0 - compression)
        + 0.8 * (1.0 - fast_wall)
        + 0.5 * (1.0 - hot)
    )
    inertial_collapse_score = (
        1.5 * compression
        + 1.4 * fast_wall
        + 0.8 * expansion
        + 0.8 * strong_collapse
        + 0.4 * energetic
        + 0.4 * (1.0 - hot)
    )
    hot_collapse_score = (
        1.9 * hot
        + 1.2 * fast_wall
        + 0.8 * compression
        + 0.6 * strong_collapse
        + 0.5 * energetic
        - 0.8 * extreme_hot
    )
    extreme_collapse_score = (
        2.5 * extreme_hot
        + 1.2 * hot
        + 1.0 * fast_wall
        + 0.8 * compression
        + 0.7 * strong_collapse
        + 0.4 * energetic
        - 1.5 * (1.0 - extreme_hot)
    )
    return np.column_stack(
        [
            quiescent_score,
            stable_expansion_score,
            inertial_collapse_score,
            hot_collapse_score,
            extreme_collapse_score,
        ]
    )


def pi_mech_from_features(
    features: Mapping[str, float] | pd.DataFrame,
    params: MechanicalStatePriorParams | None = None,
) -> np.ndarray:
    """Return mechanical-state probabilities in ``MECHANICAL_STATE_NAMES`` order."""

    cfg = params or MechanicalStatePriorParams()
    scores = mechanical_state_scores(features, params=cfg)
    return _softmax(scores / cfg.softmax_temperature)


def append_mechanical_state_priors(
    frame: pd.DataFrame,
    params: MechanicalStatePriorParams | None = None,
    prefix: str = "pi_mech",
) -> pd.DataFrame:
    """Append mechanical-state probabilities and a dominant-state label."""

    output = frame.copy()
    probabilities = pi_mech_from_features(output, params=params)
    for index, name in enumerate(MECHANICAL_STATE_NAMES):
        output[f"{prefix}_{name}"] = probabilities[:, index]
    dominant = np.argmax(probabilities, axis=1)
    output[f"{prefix}_dominant_state"] = [MECHANICAL_STATE_NAMES[index] for index in dominant]
    output[f"{prefix}_dominant_probability"] = probabilities[np.arange(len(output)), dominant]
    return output


def _as_dataframe(features: Mapping[str, float] | pd.DataFrame) -> pd.DataFrame:
    if isinstance(features, pd.DataFrame):
        return features
    return pd.DataFrame([dict(features)])


def _finite_nonnegative(table: pd.DataFrame, column: str) -> np.ndarray:
    values = table[column]
    if isinstance(values, pd.DataFrame):
        values = values.iloc[:, 0]
    values = values.to_numpy(dtype=float)
    return np.maximum(np.nan_to_num(values, nan=0.0, posinf=0.0, neginf=0.0), 0.0)


def _sigmoid(values: np.ndarray) -> np.ndarray:
    clipped = np.clip(values, -60.0, 60.0)
    return 1.0 / (1.0 + np.exp(-clipped))


def _softmax(scores: np.ndarray) -> np.ndarray:
    centered = scores - np.max(scores, axis=1, keepdims=True)
    exponential = np.exp(centered)
    return exponential / exponential.sum(axis=1, keepdims=True)


__all__ = [
    "MECHANICAL_STATE_FEATURES",
    "MECHANICAL_STATE_NAMES",
    "MechanicalStatePriorParams",
    "append_mechanical_state_priors",
    "mechanical_state_scores",
    "pi_mech_from_features",
]

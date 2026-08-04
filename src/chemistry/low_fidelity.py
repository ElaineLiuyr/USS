"""Low-fidelity sonochemical proxy features.

These proxies are not mechanistic reaction-network yields. They provide smooth,
traceable features for large single-bubble maps and for defining preliminary
activity-state priors. High-fidelity chemistry should later be used as a
residual correction rather than replacing this module silently.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.chemistry.dimensionless_proxies import (
    DIMENSIONLESS_PROXY_COLUMNS,
    DimensionlessProxyConfig,
    compute_dimensionless_proxies,
)
from src.single_bubble.thermo import FluidProperties, GasProperties, gas_temperature


@dataclass(frozen=True)
class LowFidelityChemistryParams:
    """Tunable constants for first-pass chemistry proxies."""

    oh_activation_K: float = 12_000.0
    h2o2_activation_K: float = 9_000.0
    sl_activation_K: float = 22_000.0
    interface_activation_K: float = 6_000.0
    red_temperature_K: float = 9_000.0
    red_width_K: float = 1_200.0
    collapse_temperature_K: float = 1_200.0
    collapse_speed_threshold_m_s: float = 1.0


def compute_low_fidelity_proxies(
    t_s: np.ndarray,
    R_m: np.ndarray,
    Rdot_m_s: np.ndarray,
    R0_m: float,
    fluid: FluidProperties,
    gas: GasProperties,
    params: LowFidelityChemistryParams | None = None,
) -> dict[str, float]:
    """Return proxy yields from a simulated single-bubble trajectory."""

    params = params or LowFidelityChemistryParams()
    if t_s.size < 2 or R_m.size < 2 or Rdot_m_s.size < 2:
        return _nan_proxy_dict()

    Tg = np.asarray(gas_temperature(R_m, R0_m, fluid, gas), dtype=float)
    R_safe = np.maximum(R_m, 1.0e-12)
    area = 4.0 * np.pi * R_safe**2
    volume = (4.0 / 3.0) * np.pi * R_safe**3

    finite = np.isfinite(t_s) & np.isfinite(R_safe) & np.isfinite(Rdot_m_s) & np.isfinite(Tg)
    if finite.sum() < 2:
        return _nan_proxy_dict()

    t = t_s[finite]
    R = R_safe[finite]
    Rdot = Rdot_m_s[finite]
    T = np.maximum(Tg[finite], 1.0)
    A = area[finite]
    V = volume[finite]

    collapse_gate = _collapse_gate(T, Rdot, params)
    expansion_gate = np.maximum(R / R0_m - 1.0, 0.0)
    compression_gate = np.maximum(1.0 - R / R0_m, 0.0)
    speed_gate = np.maximum(np.abs(Rdot), 0.0)

    oh_rate = A * collapse_gate * _arrhenius_temperature_proxy(T, params.oh_activation_K)
    h2o2_rate = A * collapse_gate * _arrhenius_temperature_proxy(T, params.h2o2_activation_K)
    sl_rate = V * collapse_gate * compression_gate * _arrhenius_temperature_proxy(
        T, params.sl_activation_K
    )
    interface_rate = A * (1.0 + expansion_gate) * _arrhenius_temperature_proxy(
        T, params.interface_activation_K
    )
    red_rate = V * _smooth_step(T, params.red_temperature_K, params.red_width_K) * (
        1.0 + compression_gate
    )

    phi_oh = _trapz_nonnegative(oh_rate, t)
    phi_h2o2_bubble = _trapz_nonnegative(h2o2_rate, t)
    phi_h2o2_recomb = _trapz_nonnegative(oh_rate**2, t)
    phi_sl = _trapz_nonnegative(sl_rate, t)
    phi_interface = _trapz_nonnegative(interface_rate, t)
    phi_red = _trapz_nonnegative(red_rate, t)
    phi_collapse_work = _trapz_nonnegative(speed_gate * compression_gate, t)

    # Keep every native integral for traceability.  ``Phi_H2O2_low`` is now a
    # dimensionally valid compatibility alias for the bubble term; the legacy
    # heterogeneous sum (bubble + recombination) is intentionally not formed.
    raw_proxies = {
        "Phi_OH_low": phi_oh,
        "Phi_H2O2_low": phi_h2o2_bubble,
        "Phi_H2O2_bubble_low": phi_h2o2_bubble,
        "Phi_H2O2_recomb_low": phi_h2o2_recomb,
        "Phi_SL_low": phi_sl,
        "Phi_interface_low": phi_interface,
        "Phi_red_low": phi_red,
        "Phi_consume_low": phi_red,
        "Phi_collapse_work_low": phi_collapse_work,
    }
    analyzed_window_s = float(t[-1] - t[0])
    if not np.isfinite(analyzed_window_s) or analyzed_window_s <= 0.0:
        return _nan_proxy_dict()
    dimensionless = compute_dimensionless_proxies(
        raw_proxies,
        analyzed_window_s=analyzed_window_s,
    )
    reference = DimensionlessProxyConfig()
    return raw_proxies | dimensionless | {
        "proxy_analyzed_window_s": analyzed_window_s,
        "proxy_reference_radius_m": reference.reference_radius_m,
        "proxy_reference_speed_m_s": reference.reference_speed_m_s,
    }


def _arrhenius_temperature_proxy(T_K: np.ndarray, activation_K: float) -> np.ndarray:
    return np.exp(-activation_K / np.maximum(T_K, 1.0))


def _collapse_gate(
    T_K: np.ndarray,
    Rdot_m_s: np.ndarray,
    params: LowFidelityChemistryParams,
) -> np.ndarray:
    thermal = _smooth_step(T_K, params.collapse_temperature_K, params.collapse_temperature_K / 8.0)
    inertial = _smooth_step(
        np.maximum(-Rdot_m_s, 0.0),
        params.collapse_speed_threshold_m_s,
        params.collapse_speed_threshold_m_s,
    )
    return thermal * inertial


def _smooth_step(x: np.ndarray, center: float, width: float) -> np.ndarray:
    z = np.clip((x - center) / max(width, 1.0e-12), -60.0, 60.0)
    return 1.0 / (1.0 + np.exp(-z))


def _trapz_nonnegative(y: np.ndarray, x: np.ndarray) -> float:
    if x.size < 2:
        return 0.0
    value = float(np.trapz(np.maximum(y, 0.0), x))
    return value if np.isfinite(value) else np.nan


def _nan_proxy_dict() -> dict[str, float]:
    raw = {
        "Phi_OH_low": np.nan,
        "Phi_H2O2_low": np.nan,
        "Phi_H2O2_bubble_low": np.nan,
        "Phi_H2O2_recomb_low": np.nan,
        "Phi_SL_low": np.nan,
        "Phi_interface_low": np.nan,
        "Phi_red_low": np.nan,
        "Phi_consume_low": np.nan,
        "Phi_collapse_work_low": np.nan,
    }
    return raw | {name: np.nan for name in DIMENSIONLESS_PROXY_COLUMNS} | {
        "proxy_analyzed_window_s": np.nan,
        "proxy_reference_radius_m": DimensionlessProxyConfig().reference_radius_m,
        "proxy_reference_speed_m_s": DimensionlessProxyConfig().reference_speed_m_s,
    }

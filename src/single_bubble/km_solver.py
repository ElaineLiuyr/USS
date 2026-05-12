"""Keller-Miksis single-bubble solver.

This module provides a compact, traceable implementation for the first
project milestone. It is suitable for sanity checks and low-fidelity map
generation. High-fidelity heat and mass transfer should be added later as a
separate model rather than hidden inside this baseline solver.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.integrate import solve_ivp

from .thermo import (
    FluidProperties,
    GasProperties,
    bubble_pressure,
    bubble_pressure_derivative,
    gas_temperature,
)


@dataclass(frozen=True)
class KMState:
    """Input state for a single Keller-Miksis simulation."""

    R0_m: float
    pressure_amplitude_Pa: float
    frequency_Hz: float
    cycles: int = 20
    points_per_cycle: int = 300
    cycles_to_analyze: int = 5


@dataclass
class KMSimulationResult:
    """Container for time traces, features, and failure metadata."""

    t_s: np.ndarray
    R_m: np.ndarray
    Rdot_m_s: np.ndarray
    features: dict[str, float]
    failure_flag: bool
    failure_reason: str
    solver_message: str


def acoustic_pressure(t_s: float, state: KMState, fluid: FluidProperties) -> float:
    """Ambient driving pressure p_infinity(t)."""

    omega = 2.0 * np.pi * state.frequency_Hz
    return fluid.ambient_pressure_Pa - state.pressure_amplitude_Pa * np.sin(omega * t_s)


def acoustic_pressure_derivative(t_s: float, state: KMState) -> float:
    """Time derivative of p_infinity(t)."""

    omega = 2.0 * np.pi * state.frequency_Hz
    return -state.pressure_amplitude_Pa * omega * np.cos(omega * t_s)


def _km_rhs(
    t_s: float,
    y: np.ndarray,
    state: KMState,
    fluid: FluidProperties,
    gas: GasProperties,
) -> np.ndarray:
    R, Rdot = float(y[0]), float(y[1])
    R_safe = max(R, 1.0e-12)

    rho = fluid.density_kg_m3
    c = fluid.sound_speed_m_s
    mu = fluid.viscosity_Pa_s
    sigma = fluid.surface_tension_N_m

    p_b = bubble_pressure(R_safe, state.R0_m, fluid, gas)
    p_inf = acoustic_pressure(t_s, state, fluid)
    dp_b_dt = bubble_pressure_derivative(R_safe, Rdot, state.R0_m, fluid, gas)
    dp_inf_dt = acoustic_pressure_derivative(t_s, state)

    F = p_b - p_inf - 2.0 * sigma / R_safe - 4.0 * mu * Rdot / R_safe
    dF_no_acc = (
        dp_b_dt
        - dp_inf_dt
        + 2.0 * sigma * Rdot / (R_safe**2)
        + 4.0 * mu * (Rdot**2) / (R_safe**2)
    )

    lhs_inertial = (1.0 - Rdot / c) * R_safe
    lhs_velocity = 1.5 * (1.0 - Rdot / (3.0 * c)) * Rdot**2
    rhs_pressure = (1.0 / rho) * (1.0 + Rdot / c) * F
    rhs_derivative = R_safe * dF_no_acc / (rho * c)

    # dF/dt contains -4 mu Rddot/R. Moving that term to the left gives this
    # additional damping coefficient.
    acceleration_coeff = lhs_inertial + 4.0 * mu / (rho * c)
    Rddot = (rhs_pressure + rhs_derivative - lhs_velocity) / acceleration_coeff
    return np.array([Rdot, Rddot], dtype=float)


def _collapse_event(
    _t_s: float,
    y: np.ndarray,
    state: KMState,
    _fluid: FluidProperties,
    _gas: GasProperties,
) -> float:
    return y[0] - 0.02 * state.R0_m


_collapse_event.terminal = True
_collapse_event.direction = -1


def _wall_velocity_event(
    _t_s: float,
    y: np.ndarray,
    _state: KMState,
    fluid: FluidProperties,
    _gas: GasProperties,
) -> float:
    return 0.8 * fluid.sound_speed_m_s - abs(y[1])


_wall_velocity_event.terminal = True
_wall_velocity_event.direction = -1


def simulate_keller_miksis(
    state: KMState,
    fluid: FluidProperties | None = None,
    gas: GasProperties | None = None,
    solver_kwargs: dict[str, Any] | None = None,
) -> KMSimulationResult:
    """Simulate one driven bubble and return traces plus summary features."""

    fluid = fluid or FluidProperties()
    gas = gas or GasProperties()
    solver_kwargs = solver_kwargs or {}

    period_s = 1.0 / state.frequency_Hz
    t_end = state.cycles * period_s
    n_eval = max(2, int(state.cycles * state.points_per_cycle) + 1)
    t_eval = np.linspace(0.0, t_end, n_eval)
    y0 = np.array([state.R0_m, 0.0], dtype=float)

    event_functions = [
        lambda t, y: _collapse_event(t, y, state, fluid, gas),
        lambda t, y: _wall_velocity_event(t, y, state, fluid, gas),
    ]
    event_functions[0].terminal = True
    event_functions[0].direction = -1
    event_functions[1].terminal = True
    event_functions[1].direction = -1

    sol = solve_ivp(
        fun=lambda t, y: _km_rhs(t, y, state, fluid, gas),
        t_span=(0.0, t_end),
        y0=y0,
        method=solver_kwargs.get("method", "DOP853"),
        t_eval=t_eval,
        rtol=solver_kwargs.get("rtol", 1.0e-8),
        atol=solver_kwargs.get("atol", 1.0e-11),
        max_step=solver_kwargs.get("max_step", period_s / 80.0),
        events=event_functions,
    )

    t = sol.t
    R = sol.y[0] if sol.y.size else np.array([], dtype=float)
    Rdot = sol.y[1] if sol.y.size else np.array([], dtype=float)

    failure_flag, failure_reason = _classify_failure(sol, R, Rdot, state, fluid)
    features = _compute_features(t, R, Rdot, state, fluid, gas, failure_flag)

    return KMSimulationResult(
        t_s=t,
        R_m=R,
        Rdot_m_s=Rdot,
        features=features,
        failure_flag=failure_flag,
        failure_reason=failure_reason,
        solver_message=sol.message,
    )


def _classify_failure(
    sol: Any,
    R: np.ndarray,
    Rdot: np.ndarray,
    state: KMState,
    fluid: FluidProperties,
) -> tuple[bool, str]:
    if not sol.success:
        return True, "integration_failure"
    if R.size == 0 or Rdot.size == 0:
        return True, "empty_solution"
    if np.any(~np.isfinite(R)) or np.any(~np.isfinite(Rdot)):
        return True, "nonfinite_solution"
    if np.min(R) <= 0.02 * state.R0_m:
        return True, "nonphysical_radius"
    if np.max(np.abs(Rdot)) >= 0.8 * fluid.sound_speed_m_s:
        return True, "excessive_wall_velocity"
    return False, ""


def _compute_features(
    t_s: np.ndarray,
    R_m: np.ndarray,
    Rdot_m_s: np.ndarray,
    state: KMState,
    fluid: FluidProperties,
    gas: GasProperties,
    failure_flag: bool,
) -> dict[str, float]:
    from src.chemistry.low_fidelity import compute_low_fidelity_proxies

    if R_m.size == 0:
        return {
            "Rmax_over_R0": np.nan,
            "Rmin_over_R0": np.nan,
            "Tmax_K": np.nan,
            "max_wall_velocity_m_s": np.nan,
            "collapse_severity": np.nan,
            "E_abs_proxy_J": np.nan,
            "Phi_OH_low": np.nan,
            "Phi_H2O2_low": np.nan,
            "Phi_H2O2_bubble_low": np.nan,
            "Phi_H2O2_recomb_low": np.nan,
            "Phi_SL_low": np.nan,
            "Phi_interface_low": np.nan,
            "Phi_red_low": np.nan,
            "Phi_consume_low": np.nan,
            "Phi_collapse_work_low": np.nan,
            "failure": 1.0,
        }

    period_s = 1.0 / state.frequency_Hz
    analyze_start = max(0.0, t_s[-1] - state.cycles_to_analyze * period_s)
    mask = t_s >= analyze_start
    if not np.any(mask):
        mask = np.ones_like(t_s, dtype=bool)

    R_window = R_m[mask]
    Rdot_window = Rdot_m_s[mask]
    t_window = t_s[mask]
    Tg_window = gas_temperature(R_window, state.R0_m, fluid, gas)

    viscous_power = 16.0 * np.pi * fluid.viscosity_Pa_s * R_window * Rdot_window**2
    E_abs_proxy = float(np.trapz(viscous_power, t_window)) if t_window.size > 1 else 0.0
    collapse_severity = float(np.max(np.maximum(0.0, -Rdot_window) ** 2 / state.R0_m))

    features = {
        "Rmax_over_R0": float(np.max(R_window) / state.R0_m),
        "Rmin_over_R0": float(np.min(R_window) / state.R0_m),
        "Tmax_K": float(np.max(Tg_window)),
        "max_wall_velocity_m_s": float(np.max(np.abs(Rdot_window))),
        "collapse_severity": collapse_severity,
        "E_abs_proxy_J": E_abs_proxy,
        "failure": 1.0 if failure_flag else 0.0,
    }
    features.update(
        compute_low_fidelity_proxies(
            t_s=t_window,
            R_m=R_window,
            Rdot_m_s=Rdot_window,
            R0_m=state.R0_m,
            fluid=fluid,
            gas=gas,
        )
    )
    return features

"""Reduced air-chemistry sensitivity correction model.

This module is intentionally explicit and conservative. It is not a validated
combustion/sonochemistry mechanism. It provides a stiff reduced H2O/O2/N2/NOx
post-processing solver that can be run on representative Keller-Miksis
trajectories to create a first reduced-chemistry correction target and to expose
solver failures instead of hiding them.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp

from src.single_bubble.thermo import FluidProperties, GasProperties, bubble_pressure, gas_temperature


SPECIES = ["H2O", "O2", "N2", "H", "O", "OH", "HO2", "H2O2", "N", "NO", "NO2"]
SPECIES_INDEX = {name: idx for idx, name in enumerate(SPECIES)}


@dataclass(frozen=True)
class ArrheniusReaction:
    """Dimensionless reduced reaction used for chemistry correction targets."""

    name: str
    reactants: dict[str, float]
    products: dict[str, float]
    A: float
    b: float
    Ea_over_R_K: float
    order: float
    density_power: float = 1.0


@dataclass(frozen=True)
class HighFidelityChemistryParams:
    """Numerical and initial-state parameters for the reduced mechanism."""

    initial_h2o_fraction: float = 0.035
    initial_o2_fraction: float = 0.203
    initial_n2_fraction: float = 0.762
    temperature_floor_K: float = 250.0
    density_scale_min: float = 1.0e-3
    density_scale_max: float = 1.0e5
    active_temperature_K: float = 900.0
    max_active_points: int = 900
    rtol: float = 1.0e-6
    atol: float = 1.0e-12
    max_step_fraction: float = 0.02


REACTIONS = [
    ArrheniusReaction("H2O + M -> H + OH + M", {"H2O": 1}, {"H": 1, "OH": 1}, 2.5e9, 0.0, 52000.0, 1.0),
    ArrheniusReaction("O2 + M -> 2 O + M", {"O2": 1}, {"O": 2}, 6.0e8, 0.0, 59500.0, 1.0),
    ArrheniusReaction("N2 + M -> 2 N + M", {"N2": 1}, {"N": 2}, 2.0e8, 0.0, 113000.0, 1.0),
    ArrheniusReaction("H + O2 -> O + OH", {"H": 1, "O2": 1}, {"O": 1, "OH": 1}, 1.5e7, 0.0, 8500.0, 2.0),
    ArrheniusReaction("O + H2O -> 2 OH", {"O": 1, "H2O": 1}, {"OH": 2}, 1.0e7, 0.0, 8200.0, 2.0),
    ArrheniusReaction("H + O2 + M -> HO2 + M", {"H": 1, "O2": 1}, {"HO2": 1}, 8.0e6, -0.4, 0.0, 2.0, 1.5),
    ArrheniusReaction("OH + OH -> H2O2", {"OH": 2}, {"H2O2": 1}, 4.0e7, -0.5, 0.0, 2.0, 1.4),
    ArrheniusReaction("H2O2 + M -> 2 OH + M", {"H2O2": 1}, {"OH": 2}, 1.1e9, 0.0, 24000.0, 1.0),
    ArrheniusReaction("OH + H2O2 -> HO2 + H2O", {"OH": 1, "H2O2": 1}, {"HO2": 1, "H2O": 1}, 5.0e6, 0.0, 1800.0, 2.0),
    ArrheniusReaction("H + HO2 -> 2 OH", {"H": 1, "HO2": 1}, {"OH": 2}, 3.0e7, 0.0, 0.0, 2.0),
    ArrheniusReaction("H + OH -> H2O", {"H": 1, "OH": 1}, {"H2O": 1}, 2.0e7, 0.0, 0.0, 2.0),
    ArrheniusReaction("N + O2 -> NO + O", {"N": 1, "O2": 1}, {"NO": 1, "O": 1}, 8.0e7, 0.0, 3200.0, 2.0),
    ArrheniusReaction("N + OH -> NO + H", {"N": 1, "OH": 1}, {"NO": 1, "H": 1}, 5.0e7, 0.0, 0.0, 2.0),
    ArrheniusReaction("NO + O + M -> NO2 + M", {"NO": 1, "O": 1}, {"NO2": 1}, 2.0e7, -0.2, 0.0, 2.0, 1.4),
    ArrheniusReaction("NO2 + O -> NO + O2", {"NO2": 1, "O": 1}, {"NO": 1, "O2": 1}, 1.0e7, 0.0, 600.0, 2.0),
]


def compute_high_fidelity_air_chemistry(
    t_s: np.ndarray,
    R_m: np.ndarray,
    Rdot_m_s: np.ndarray,
    R0_m: float,
    fluid: FluidProperties,
    gas: GasProperties | None = None,
    params: HighFidelityChemistryParams | None = None,
) -> dict[str, float | str | bool]:
    """Run reduced air chemistry on a KM trajectory and return correction targets."""

    del Rdot_m_s
    gas = gas or GasProperties()
    params = params or HighFidelityChemistryParams()
    t = np.asarray(t_s, dtype=float)
    R = np.asarray(R_m, dtype=float)
    if t.size < 3 or R.size < 3:
        return _failure_result("empty_or_short_trajectory")

    T = np.asarray(gas_temperature(R, R0_m, fluid, gas), dtype=float)
    p_b = np.asarray([bubble_pressure(max(float(r), 1.0e-12), R0_m, fluid, gas) for r in R], dtype=float)
    finite = np.isfinite(t) & np.isfinite(R) & np.isfinite(T) & np.isfinite(p_b)
    t, R, T, p_b = t[finite], R[finite], T[finite], p_b[finite]
    if t.size < 3:
        return _failure_result("nonfinite_trajectory")

    active = T >= params.active_temperature_K
    if not np.any(active):
        return _inactive_result(float(np.max(T)), float(np.max(p_b)))

    i0 = max(0, int(np.argmax(active)) - 2)
    i1 = min(len(t), len(t) - int(np.argmax(active[::-1])) + 2)
    t_win, R_win, T_win, p_win = t[i0:i1], R[i0:i1], T[i0:i1], p_b[i0:i1]
    if t_win.size > params.max_active_points:
        idx = np.linspace(0, t_win.size - 1, params.max_active_points).round().astype(int)
        t_win, R_win, T_win, p_win = t_win[idx], R_win[idx], T_win[idx], p_win[idx]
    t0 = float(t_win[0])
    tau = t_win - t0
    if tau[-1] <= 0.0:
        return _failure_result("zero_active_window")

    density_scale = np.clip((R0_m / np.maximum(R_win, 1.0e-12)) ** 3, params.density_scale_min, params.density_scale_max)
    T_driver = np.maximum(T_win, params.temperature_floor_K)

    y0 = np.zeros(len(SPECIES), dtype=float)
    y0[SPECIES_INDEX["H2O"]] = params.initial_h2o_fraction
    y0[SPECIES_INDEX["O2"]] = params.initial_o2_fraction
    y0[SPECIES_INDEX["N2"]] = params.initial_n2_fraction

    try:
        sol = solve_ivp(
            fun=lambda tt, yy: _rhs(tt, yy, tau, T_driver, density_scale),
            t_span=(0.0, float(tau[-1])),
            y0=y0,
            method="BDF",
            rtol=params.rtol,
            atol=params.atol,
            max_step=max(float(tau[-1]) * params.max_step_fraction, 1.0e-12),
        )
    except Exception as exc:
        return _failure_result(f"chemistry_exception:{type(exc).__name__}", max_T=float(np.max(T_win)), max_p=float(np.max(p_win)))

    if (not sol.success) or sol.y.size == 0 or np.any(~np.isfinite(sol.y)):
        reason = "chemistry_integration_failure" if not sol.success else "nonfinite_chemistry_solution"
        return _failure_result(reason, solver_message=str(sol.message), max_T=float(np.max(T_win)), max_p=float(np.max(p_win)))

    y = np.maximum(sol.y, 0.0)
    species_final = y[:, -1]
    t_sol = sol.t
    oh_time = y[SPECIES_INDEX["OH"]]
    h2o2_time = y[SPECIES_INDEX["H2O2"]]
    ho2_time = y[SPECIES_INDEX["HO2"]]
    h_time = y[SPECIES_INDEX["H"]]
    o_time = y[SPECIES_INDEX["O"]]
    nox_time = y[SPECIES_INDEX["NO"]] + y[SPECIES_INDEX["NO2"]]

    phi_oh = _trapz(oh_time, t_sol)
    phi_h2o2 = float(species_final[SPECIES_INDEX["H2O2"]] + _trapz(h2o2_time, t_sol))
    phi_o = _trapz(o_time, t_sol)
    phi_ho2 = _trapz(ho2_time, t_sol)
    phi_nox = float(species_final[SPECIES_INDEX["NO"]] + species_final[SPECIES_INDEX["NO2"]] + _trapz(nox_time, t_sol))
    phi_red = _trapz(h_time + ho2_time, t_sol)
    flux_integrals = _integrated_reaction_fluxes(sol.t, y, tau, T_driver, density_scale)
    phi_consume = float(
        flux_integrals["OH + H2O2 -> HO2 + H2O"]
        + flux_integrals["N + OH -> NO + H"]
        + flux_integrals["NO + O + M -> NO2 + M"]
    )

    return {
        "hf_failure_flag": False,
        "hf_failure_reason": "",
        "hf_solver_message": str(sol.message),
        "hf_n_steps": int(sol.t.size),
        "hf_active_window_s": float(tau[-1]),
        "hf_Tmax_window_K": float(np.max(T_win)),
        "hf_pmax_window_Pa": float(np.max(p_win)),
        "Phi_OH_high": phi_oh,
        "Phi_H2O2_high": phi_h2o2,
        "Phi_O_high": phi_o,
        "Phi_HO2_high": phi_ho2,
        "Phi_NOx_high": phi_nox,
        "Phi_red_high": phi_red,
        "Phi_consume_high": phi_consume,
        **{f"hf_final_{species}": float(species_final[SPECIES_INDEX[species]]) for species in SPECIES},
    }


def _rhs(
    t_s: float,
    y: np.ndarray,
    driver_t: np.ndarray,
    driver_T: np.ndarray,
    driver_density_scale: np.ndarray,
) -> np.ndarray:
    y_pos = np.maximum(y, 0.0)
    T = float(np.interp(t_s, driver_t, driver_T))
    density_scale = float(np.interp(t_s, driver_t, driver_density_scale))
    dy = np.zeros_like(y_pos)

    for reaction in REACTIONS:
        rate = _rate(reaction, y_pos, T, density_scale)
        for species, coefficient in reaction.reactants.items():
            dy[SPECIES_INDEX[species]] -= coefficient * rate
        for species, coefficient in reaction.products.items():
            dy[SPECIES_INDEX[species]] += coefficient * rate

    return dy


def _integrated_reaction_fluxes(
    t_s: np.ndarray,
    y: np.ndarray,
    driver_t: np.ndarray,
    driver_T: np.ndarray,
    driver_density_scale: np.ndarray,
) -> dict[str, float]:
    if t_s.size < 2:
        return {reaction.name: 0.0 for reaction in REACTIONS}
    fluxes: dict[str, list[float]] = {reaction.name: [] for reaction in REACTIONS}
    for col, tt in enumerate(t_s):
        y_pos = np.maximum(y[:, col], 0.0)
        T = float(np.interp(tt, driver_t, driver_T))
        density_scale = float(np.interp(tt, driver_t, driver_density_scale))
        for reaction in REACTIONS:
            fluxes[reaction.name].append(_rate(reaction, y_pos, T, density_scale))
    return {name: _trapz(np.asarray(values, dtype=float), t_s) for name, values in fluxes.items()}


def _rate(reaction: ArrheniusReaction, y: np.ndarray, T_K: float, density_scale: float) -> float:
    temp_factor = (max(T_K, 1.0) / 1000.0) ** reaction.b
    k = reaction.A * temp_factor * np.exp(-reaction.Ea_over_R_K / max(T_K, 1.0))
    rate = k * density_scale**reaction.density_power
    for species, coefficient in reaction.reactants.items():
        rate *= max(y[SPECIES_INDEX[species]], 0.0) ** coefficient
    if not np.isfinite(rate):
        return 0.0
    return float(max(rate, 0.0))


def _trapz(y: np.ndarray, t: np.ndarray) -> float:
    if len(t) < 2:
        return 0.0
    value = float(np.trapz(np.maximum(y, 0.0), t))
    return value if np.isfinite(value) else np.nan


def _inactive_result(max_T: float, max_p: float) -> dict[str, float | str | bool]:
    return {
        "hf_failure_flag": False,
        "hf_failure_reason": "inactive_temperature_window",
        "hf_solver_message": "no chemistry window above active_temperature_K",
        "hf_n_steps": 0,
        "hf_active_window_s": 0.0,
        "hf_Tmax_window_K": max_T,
        "hf_pmax_window_Pa": max_p,
        "Phi_OH_high": 0.0,
        "Phi_H2O2_high": 0.0,
        "Phi_O_high": 0.0,
        "Phi_HO2_high": 0.0,
        "Phi_NOx_high": 0.0,
        "Phi_red_high": 0.0,
        "Phi_consume_high": 0.0,
        **{f"hf_final_{species}": 0.0 for species in SPECIES},
    }


def _failure_result(
    reason: str,
    solver_message: str = "",
    max_T: float = np.nan,
    max_p: float = np.nan,
) -> dict[str, float | str | bool]:
    return {
        "hf_failure_flag": True,
        "hf_failure_reason": reason,
        "hf_solver_message": solver_message,
        "hf_n_steps": 0,
        "hf_active_window_s": np.nan,
        "hf_Tmax_window_K": max_T,
        "hf_pmax_window_Pa": max_p,
        "Phi_OH_high": np.nan,
        "Phi_H2O2_high": np.nan,
        "Phi_O_high": np.nan,
        "Phi_HO2_high": np.nan,
        "Phi_NOx_high": np.nan,
        "Phi_red_high": np.nan,
        "Phi_consume_high": np.nan,
        **{f"hf_final_{species}": np.nan for species in SPECIES},
    }

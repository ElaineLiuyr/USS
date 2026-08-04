"""Batched fixed-step Keller-Miksis solver for GPU dataset generation.

This module is a throughput-oriented companion to the SciPy `solve_ivp` solver.
It uses fixed-step RK4 integration over a batch of independent bubbles, making
it suitable for GPU dataset generation. It should be validated against the CPU
solver on representative subsets before being used for final datasets.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import torch

from src.chemistry.dimensionless_proxies import append_dimensionless_proxies


@dataclass(frozen=True)
class TorchKMConfig:
    cycles: int = 8
    points_per_cycle: int = 120
    cycles_to_analyze: int = 4
    dtype: str = "float64"
    device: str = "cuda"
    density_kg_m3: float = 998.2
    sound_speed_m_s: float = 1481.0
    vapor_pressure_Pa: float = 2338.0
    ambient_pressure_Pa: float = 101325.0
    polytropic_exponent: float = 1.4


LOW_FIDELITY_DEFAULTS = {
    "oh_activation_K": 12_000.0,
    "h2o2_activation_K": 9_000.0,
    "sl_activation_K": 22_000.0,
    "interface_activation_K": 6_000.0,
    "red_temperature_K": 9_000.0,
    "red_width_K": 1_200.0,
    "collapse_temperature_K": 1_200.0,
    "collapse_speed_threshold_m_s": 1.0,
}


def simulate_km_batch_torch(frame: pd.DataFrame, config: TorchKMConfig | None = None) -> pd.DataFrame:
    """Simulate a dataframe of single-bubble cases and return feature columns."""

    config = config or TorchKMConfig()
    device = torch.device(config.device if torch.cuda.is_available() else "cpu")
    dtype = torch.float64 if config.dtype == "float64" else torch.float32

    R0 = _tensor(frame["R0_m"].to_numpy(), device, dtype)
    Pa = _tensor(frame["pressure_amplitude_Pa"].to_numpy(), device, dtype)
    freq = _tensor(frame["frequency_Hz"].to_numpy(), device, dtype)
    temperature = _tensor(_column_or_default(frame, "temperature_K", 293.15), device, dtype)
    viscosity = _tensor(_column_or_default(frame, "viscosity_Pa_s", 1.0e-3), device, dtype)
    surface_tension = _tensor(_column_or_default(frame, "surface_tension_N_m", 0.072), device, dtype)

    rho = torch.full_like(R0, config.density_kg_m3)
    c = torch.full_like(R0, config.sound_speed_m_s)
    p_v = torch.full_like(R0, config.vapor_pressure_Pa)
    p0 = torch.full_like(R0, config.ambient_pressure_Pa)
    kappa = torch.full_like(R0, config.polytropic_exponent)

    omega = 2.0 * torch.pi * freq
    dt = 1.0 / (freq * config.points_per_cycle)
    n_steps = int(config.cycles * config.points_per_cycle)
    analyze_start = int(max(0, config.cycles - config.cycles_to_analyze) * config.points_per_cycle)

    R = R0.clone()
    Rdot = torch.zeros_like(R0)
    failed = torch.zeros_like(R0, dtype=torch.bool)
    failure_code = torch.zeros_like(R0, dtype=torch.int64)

    Rmax = torch.full_like(R0, -torch.inf)
    Rmin = torch.full_like(R0, torch.inf)
    Tmax = torch.full_like(R0, -torch.inf)
    max_abs_rdot = torch.zeros_like(R0)
    collapse_severity = torch.zeros_like(R0)
    E_abs_proxy = torch.zeros_like(R0)
    proxies = {key: torch.zeros_like(R0) for key in _proxy_output_names()}

    for step in range(n_steps):
        phase = 2.0 * torch.pi * (step / config.points_per_cycle)
        phase_half = 2.0 * torch.pi * ((step + 0.5) / config.points_per_cycle)
        phase_next = 2.0 * torch.pi * ((step + 1.0) / config.points_per_cycle)

        R_prev = R
        Rdot_prev = Rdot
        k1_R, k1_V = _rhs(
            R,
            Rdot,
            phase,
            R0,
            Pa,
            omega,
            p0,
            p_v,
            rho,
            c,
            viscosity,
            surface_tension,
            kappa,
        )
        k2_R, k2_V = _rhs(
            R + 0.5 * dt * k1_R,
            Rdot + 0.5 * dt * k1_V,
            phase_half,
            R0,
            Pa,
            omega,
            p0,
            p_v,
            rho,
            c,
            viscosity,
            surface_tension,
            kappa,
        )
        k3_R, k3_V = _rhs(
            R + 0.5 * dt * k2_R,
            Rdot + 0.5 * dt * k2_V,
            phase_half,
            R0,
            Pa,
            omega,
            p0,
            p_v,
            rho,
            c,
            viscosity,
            surface_tension,
            kappa,
        )
        k4_R, k4_V = _rhs(
            R + dt * k3_R,
            Rdot + dt * k3_V,
            phase_next,
            R0,
            Pa,
            omega,
            p0,
            p_v,
            rho,
            c,
            viscosity,
            surface_tension,
            kappa,
        )

        R_new = R + (dt / 6.0) * (k1_R + 2.0 * k2_R + 2.0 * k3_R + k4_R)
        Rdot_new = Rdot + (dt / 6.0) * (k1_V + 2.0 * k2_V + 2.0 * k3_V + k4_V)

        invalid = (
            (~torch.isfinite(R_new))
            | (~torch.isfinite(Rdot_new))
            | (R_new <= 0.02 * R0)
            | (torch.abs(Rdot_new) >= 0.8 * c)
        )
        new_failure = invalid & (~failed)
        failure_code = torch.where(new_failure & (~torch.isfinite(R_new)), torch.full_like(failure_code, 1), failure_code)
        failure_code = torch.where(new_failure & (~torch.isfinite(Rdot_new)), torch.full_like(failure_code, 1), failure_code)
        failure_code = torch.where(new_failure & (R_new <= 0.02 * R0), torch.full_like(failure_code, 2), failure_code)
        failure_code = torch.where(new_failure & (torch.abs(Rdot_new) >= 0.8 * c), torch.full_like(failure_code, 3), failure_code)
        failed = failed | invalid

        R = torch.where(failed, R_prev, R_new)
        Rdot = torch.where(failed, Rdot_prev, Rdot_new)

        if step >= analyze_start:
            Tg = _gas_temperature(R, R0, temperature, kappa)
            R_window = torch.clamp(R, min=1.0e-12)
            Rmax = torch.maximum(Rmax, R_window)
            Rmin = torch.minimum(Rmin, R_window)
            Tmax = torch.maximum(Tmax, Tg)
            max_abs_rdot = torch.maximum(max_abs_rdot, torch.abs(Rdot))
            collapse_severity = torch.maximum(collapse_severity, torch.clamp(-Rdot, min=0.0) ** 2 / R0)

            viscous_power = 16.0 * torch.pi * viscosity * R_window * Rdot**2
            E_abs_proxy = E_abs_proxy + torch.clamp(viscous_power, min=0.0) * dt

            proxy_rates = _low_fidelity_proxy_rates(
                R=R_window,
                Rdot=Rdot,
                R0=R0,
                Tg=Tg,
            )
            for key, rate in proxy_rates.items():
                proxies[key] = proxies[key] + torch.clamp(rate, min=0.0) * dt

    output = frame.reset_index(drop=True).copy()
    output["failure_flag"] = _cpu_numpy(failed).astype(bool)
    output["failure_reason"] = _failure_reasons(_cpu_numpy(failure_code))
    output["solver_message"] = np.where(output["failure_flag"], "fixed_step_failure", "fixed_step_completed")
    output["Rmax_over_R0"] = _cpu_numpy(Rmax / R0)
    output["Rmin_over_R0"] = _cpu_numpy(Rmin / R0)
    output["Tmax_K"] = _cpu_numpy(Tmax)
    output["max_wall_velocity_m_s"] = _cpu_numpy(max_abs_rdot)
    output["collapse_severity"] = _cpu_numpy(collapse_severity)
    output["E_abs_proxy_J"] = _cpu_numpy(E_abs_proxy)
    output["failure"] = output["failure_flag"].astype(float)

    phi_h2o2_bubble = proxies["Phi_H2O2_bubble_low"]
    phi_h2o2_recomb = proxies["Phi_H2O2_recomb_low"]
    output["Phi_OH_low"] = _cpu_numpy(proxies["Phi_OH_low"])
    output["Phi_H2O2_bubble_low"] = _cpu_numpy(phi_h2o2_bubble)
    output["Phi_H2O2_recomb_low"] = _cpu_numpy(phi_h2o2_recomb)
    # Dimensionally valid compatibility alias.  The L^2 T bubble and L^4 T
    # recombination integrals are retained separately and never summed raw.
    output["Phi_H2O2_low"] = output["Phi_H2O2_bubble_low"]
    output["Phi_SL_low"] = _cpu_numpy(proxies["Phi_SL_low"])
    output["Phi_interface_low"] = _cpu_numpy(proxies["Phi_interface_low"])
    output["Phi_red_low"] = _cpu_numpy(proxies["Phi_red_low"])
    output["Phi_consume_low"] = output["Phi_red_low"]
    output["Phi_collapse_work_low"] = _cpu_numpy(proxies["Phi_collapse_work_low"])
    analyzed_window_s = float(config.cycles_to_analyze) / output["frequency_Hz"].to_numpy(dtype=float)
    return append_dimensionless_proxies(output, analyzed_window_s=analyzed_window_s)


def _rhs(
    R: torch.Tensor,
    Rdot: torch.Tensor,
    phase: float,
    R0: torch.Tensor,
    Pa: torch.Tensor,
    omega: torch.Tensor,
    p0: torch.Tensor,
    p_v: torch.Tensor,
    rho: torch.Tensor,
    c: torch.Tensor,
    mu: torch.Tensor,
    sigma: torch.Tensor,
    kappa: torch.Tensor,
) -> tuple[torch.Tensor, torch.Tensor]:
    R_safe = torch.clamp(R, min=1.0e-12)
    pg0 = p0 + 2.0 * sigma / R0 - p_v
    p_b_noncond = pg0 * (R0 / R_safe) ** (3.0 * kappa)
    p_b = p_b_noncond + p_v
    p_inf = p0 - Pa * torch.sin(torch.as_tensor(phase, device=R.device, dtype=R.dtype))
    dp_b_dt = -3.0 * kappa * p_b_noncond * Rdot / R_safe
    dp_inf_dt = -Pa * omega * torch.cos(torch.as_tensor(phase, device=R.device, dtype=R.dtype))

    F = p_b - p_inf - 2.0 * sigma / R_safe - 4.0 * mu * Rdot / R_safe
    dF_no_acc = (
        dp_b_dt
        - dp_inf_dt
        + 2.0 * sigma * Rdot / (R_safe**2)
        + 4.0 * mu * (Rdot**2) / (R_safe**2)
    )
    lhs_velocity = 1.5 * (1.0 - Rdot / (3.0 * c)) * Rdot**2
    rhs_pressure = (1.0 / rho) * (1.0 + Rdot / c) * F
    rhs_derivative = R_safe * dF_no_acc / (rho * c)
    acceleration_coeff = (1.0 - Rdot / c) * R_safe + 4.0 * mu / (rho * c)
    acceleration_coeff = torch.where(
        torch.abs(acceleration_coeff) < 1.0e-18,
        torch.sign(acceleration_coeff + 1.0e-30) * 1.0e-18,
        acceleration_coeff,
    )
    Rddot = (rhs_pressure + rhs_derivative - lhs_velocity) / acceleration_coeff
    return Rdot, Rddot


def _gas_temperature(
    R: torch.Tensor,
    R0: torch.Tensor,
    liquid_temperature_K: torch.Tensor,
    kappa: torch.Tensor,
) -> torch.Tensor:
    exponent = 3.0 * (kappa - 1.0)
    return liquid_temperature_K * (R0 / torch.clamp(R, min=1.0e-12)) ** exponent


def _low_fidelity_proxy_rates(
    R: torch.Tensor,
    Rdot: torch.Tensor,
    R0: torch.Tensor,
    Tg: torch.Tensor,
) -> dict[str, torch.Tensor]:
    params = LOW_FIDELITY_DEFAULTS
    area = 4.0 * torch.pi * R**2
    volume = (4.0 / 3.0) * torch.pi * R**3
    expansion_gate = torch.clamp(R / R0 - 1.0, min=0.0)
    compression_gate = torch.clamp(1.0 - R / R0, min=0.0)
    collapse_gate = _collapse_gate(Tg, Rdot)
    oh_rate = area * collapse_gate * _arrhenius(Tg, params["oh_activation_K"])
    h2o2_rate = area * collapse_gate * _arrhenius(Tg, params["h2o2_activation_K"])
    sl_rate = volume * collapse_gate * compression_gate * _arrhenius(Tg, params["sl_activation_K"])
    interface_rate = area * (1.0 + expansion_gate) * _arrhenius(Tg, params["interface_activation_K"])
    red_rate = volume * _smooth_step(Tg, params["red_temperature_K"], params["red_width_K"]) * (
        1.0 + compression_gate
    )
    return {
        "Phi_OH_low": oh_rate,
        "Phi_H2O2_bubble_low": h2o2_rate,
        "Phi_H2O2_recomb_low": oh_rate**2,
        "Phi_SL_low": sl_rate,
        "Phi_interface_low": interface_rate,
        "Phi_red_low": red_rate,
        "Phi_collapse_work_low": torch.clamp(torch.abs(Rdot), min=0.0) * compression_gate,
    }


def _collapse_gate(Tg: torch.Tensor, Rdot: torch.Tensor) -> torch.Tensor:
    params = LOW_FIDELITY_DEFAULTS
    thermal = _smooth_step(
        Tg,
        params["collapse_temperature_K"],
        params["collapse_temperature_K"] / 8.0,
    )
    inertial = _smooth_step(
        torch.clamp(-Rdot, min=0.0),
        params["collapse_speed_threshold_m_s"],
        params["collapse_speed_threshold_m_s"],
    )
    return thermal * inertial


def _arrhenius(Tg: torch.Tensor, activation_K: float) -> torch.Tensor:
    return torch.exp(-activation_K / torch.clamp(Tg, min=1.0))


def _smooth_step(x: torch.Tensor, center: float, width: float) -> torch.Tensor:
    z = torch.clamp((x - center) / max(width, 1.0e-12), min=-60.0, max=60.0)
    return 1.0 / (1.0 + torch.exp(-z))


def _proxy_output_names() -> tuple[str, ...]:
    return (
        "Phi_OH_low",
        "Phi_H2O2_bubble_low",
        "Phi_H2O2_recomb_low",
        "Phi_SL_low",
        "Phi_interface_low",
        "Phi_red_low",
        "Phi_collapse_work_low",
    )


def _tensor(values: np.ndarray, device: torch.device, dtype: torch.dtype) -> torch.Tensor:
    return torch.as_tensor(values, device=device, dtype=dtype)


def _column_or_default(frame: pd.DataFrame, key: str, default: float) -> np.ndarray:
    if key in frame:
        return frame[key].to_numpy(dtype=float)
    return np.full(len(frame), default, dtype=float)


def _cpu_numpy(values: torch.Tensor) -> np.ndarray:
    return values.detach().cpu().numpy()


def _failure_reasons(codes: np.ndarray) -> list[str]:
    mapping = {
        0: "",
        1: "nonfinite_solution",
        2: "nonphysical_radius",
        3: "excessive_wall_velocity",
    }
    return [mapping.get(int(code), "fixed_step_failure") for code in codes]

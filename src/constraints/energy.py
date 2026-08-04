"""Energy-budget proxy for virtual LABP population worlds."""

from __future__ import annotations

import numpy as np
import pandas as pd


def apply_energy_budget(
    table: pd.DataFrame,
    *,
    enabled: bool,
    disable_energy_budget: bool,
    drive_pressure_Pa: float,
    eta_ac: float,
    reactor_radius_m: float,
    reactor_volume_m3: float,
    available_fraction: float = 0.02,
    duration_s: float = 1.0,
    rho_kg_m3: float = 997.0,
    sound_speed_m_s: float = 1480.0,
    transducer_area_m2: float | None = None,
) -> dict[str, float | bool]:
    """Scale `n_density_m3_m` if the absorbed-energy proxy exceeds the budget.

    The absorbed-energy proxy uses the same population weight as the observable
    heads and the single-bubble `E_abs_proxy_J`. The available-energy proxy is
    intentionally idealized; it is a virtual-world constraint, not a calibrated
    power balance for a specific reactor.
    """

    if not np.isfinite(reactor_volume_m3) or reactor_volume_m3 <= 0.0:
        raise ValueError("reactor_volume_m3 must be finite and positive")

    absorbed_uncapped_density = absorbed_energy_density_proxy(table)
    absorbed_uncapped = absorbed_uncapped_density * float(reactor_volume_m3)
    available = available_energy_proxy(
        drive_pressure_Pa=drive_pressure_Pa,
        eta_ac=eta_ac,
        reactor_radius_m=reactor_radius_m,
        available_fraction=available_fraction,
        duration_s=duration_s,
        rho_kg_m3=rho_kg_m3,
        sound_speed_m_s=sound_speed_m_s,
        transducer_area_m2=transducer_area_m2,
    )
    ratio = absorbed_uncapped / max(available, 1.0e-300)
    scale = 1.0
    if enabled and not disable_energy_budget and absorbed_uncapped > available > 0.0:
        scale = available / absorbed_uncapped
        table["n_density_m3_m"] = table["n_density_m3_m"].to_numpy(dtype=float) * scale
    absorbed_capped_density = absorbed_energy_density_proxy(table)
    absorbed_capped = absorbed_capped_density * float(reactor_volume_m3)
    return {
        "energy_budget_enabled": bool(enabled),
        "energy_budget_applied": bool(enabled and not disable_energy_budget),
        "energy_available_proxy_J": float(available),
        "energy_absorbed_uncapped_density_proxy_J_m3": float(absorbed_uncapped_density),
        "energy_absorbed_capped_density_proxy_J_m3": float(absorbed_capped_density),
        "energy_absorbed_uncapped_proxy_J": float(absorbed_uncapped),
        "energy_absorbed_capped_proxy_J": float(absorbed_capped),
        "energy_budget_ratio_uncapped": float(ratio),
        "energy_budget_scale": float(scale),
    }


def absorbed_energy_density_proxy(table: pd.DataFrame) -> float:
    """Return the population-integrated absorbed-energy density proxy in J m^-3.

    ``n_density_m3_m * dR_m`` has units m^-3, while
    ``E_abs_proxy_J`` is an energy per bubble.  Spatial quadrature weights are
    normalized, so their product is an energy density rather than an energy.
    """

    weight = (
        table["n_density_m3_m"].to_numpy(dtype=float)
        * table["dR_m"].to_numpy(dtype=float)
        * table["space_weight"].to_numpy(dtype=float)
    )
    if "failure_risk" in table:
        risk = np.clip(table["failure_risk"].to_numpy(dtype=float), 0.0, 1.0)
    else:
        risk = np.zeros(len(table), dtype=float)
    risk_damping = 1.0 - 0.5 * risk
    if "E_abs_proxy_J" in table:
        e_abs = table["E_abs_proxy_J"].to_numpy(dtype=float)
    else:
        e_abs = np.zeros(len(table), dtype=float)
    return float(np.sum(weight * risk_damping * np.maximum(e_abs, 0.0)))


def available_energy_proxy(
    *,
    drive_pressure_Pa: float,
    eta_ac: float,
    reactor_radius_m: float,
    available_fraction: float = 0.02,
    duration_s: float = 1.0,
    rho_kg_m3: float = 997.0,
    sound_speed_m_s: float = 1480.0,
    transducer_area_m2: float | None = None,
) -> float:
    """Return an idealized available acoustic-energy proxy."""

    area_m2 = float(transducer_area_m2) if transducer_area_m2 is not None else float(np.pi * reactor_radius_m**2)
    coupled_pressure = float(eta_ac) * float(drive_pressure_Pa)
    intensity_proxy = coupled_pressure**2 / max(2.0 * float(rho_kg_m3) * float(sound_speed_m_s), 1.0e-300)
    return float(float(available_fraction) * intensity_proxy * area_m2 * float(duration_s))

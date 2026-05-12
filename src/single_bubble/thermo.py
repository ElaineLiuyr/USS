"""Thermodynamic helper models for first-pass single-bubble simulations.

The first implementation deliberately uses a compact polytropic air model.
It is intended for sanity checks and low-fidelity maps, not for final
high-fidelity intra-bubble chemistry.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class FluidProperties:
    """Liquid properties used by the Keller-Miksis solver."""

    density_kg_m3: float = 998.2
    sound_speed_m_s: float = 1481.0
    viscosity_Pa_s: float = 1.0e-3
    surface_tension_N_m: float = 0.072
    vapor_pressure_Pa: float = 2338.0
    ambient_pressure_Pa: float = 101325.0
    temperature_K: float = 293.15


@dataclass(frozen=True)
class GasProperties:
    """Gas properties for a polytropic air bubble model."""

    polytropic_exponent: float = 1.4
    name: str = "air"


def initial_gas_pressure(R0_m: float, fluid: FluidProperties) -> float:
    """Return non-condensable gas pressure at equilibrium."""

    return (
        fluid.ambient_pressure_Pa
        + 2.0 * fluid.surface_tension_N_m / R0_m
        - fluid.vapor_pressure_Pa
    )


def bubble_pressure(
    R_m: np.ndarray | float,
    R0_m: float,
    fluid: FluidProperties,
    gas: GasProperties,
) -> np.ndarray | float:
    """Return total bubble pressure, including vapor pressure."""

    R_safe = np.maximum(R_m, 1.0e-12)
    pg0 = initial_gas_pressure(R0_m, fluid)
    pg = pg0 * (R0_m / R_safe) ** (3.0 * gas.polytropic_exponent)
    return pg + fluid.vapor_pressure_Pa


def bubble_pressure_derivative(
    R_m: float,
    Rdot_m_s: float,
    R0_m: float,
    fluid: FluidProperties,
    gas: GasProperties,
) -> float:
    """Return d(p_B)/dt for the polytropic pressure model."""

    R_safe = max(R_m, 1.0e-12)
    p_noncondensable = bubble_pressure(R_safe, R0_m, fluid, gas) - fluid.vapor_pressure_Pa
    return -3.0 * gas.polytropic_exponent * p_noncondensable * Rdot_m_s / R_safe


def gas_temperature(
    R_m: np.ndarray | float,
    R0_m: float,
    fluid: FluidProperties,
    gas: GasProperties,
) -> np.ndarray | float:
    """Return a low-fidelity polytropic gas temperature estimate."""

    R_safe = np.maximum(R_m, 1.0e-12)
    exponent = 3.0 * (gas.polytropic_exponent - 1.0)
    return fluid.temperature_K * (R0_m / R_safe) ** exponent


"""Acoustic fields generated independently of the LABP training templates.

The training worlds use closed-form uniform, standing-wave and exponentially
decaying horn templates from :mod:`src.acoustics.fields`.  This module provides
two deliberately different numerical constructions for frozen-model stress
tests:

* a damped one-dimensional Helmholtz boundary-value problem solved by finite
  differences; and
* an axisymmetric Rayleigh integral over a baffled circular piston.

Both return the same integration-table contract as the training field module,
but neither implementation is used during LABP fitting.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import spsolve


def build_independent_acoustic_points(
    generator: str,
    frequency_Hz: float,
    points_per_reactor: int,
    height_m: float,
    radius_m: float,
    sound_speed_m_s: float = 1481.0,
    helmholtz_loss_factor: float = 0.025,
    piston_radius_m: float = 0.010,
    rayleigh_attenuation_m_inv: float = 8.0,
    rayleigh_radial_quadrature: int = 28,
    rayleigh_angular_quadrature: int = 48,
) -> pd.DataFrame:
    """Return an independently generated normalized pressure field."""

    if generator == "helmholtz_fd":
        return _helmholtz_fd_points(
            frequency_Hz=frequency_Hz,
            count=points_per_reactor,
            height_m=height_m,
            sound_speed_m_s=sound_speed_m_s,
            loss_factor=helmholtz_loss_factor,
        )
    if generator == "rayleigh_piston":
        return _rayleigh_piston_points(
            frequency_Hz=frequency_Hz,
            count=points_per_reactor,
            height_m=height_m,
            reactor_radius_m=radius_m,
            sound_speed_m_s=sound_speed_m_s,
            piston_radius_m=piston_radius_m,
            attenuation_m_inv=rayleigh_attenuation_m_inv,
            radial_quadrature=rayleigh_radial_quadrature,
            angular_quadrature=rayleigh_angular_quadrature,
        )
    raise ValueError(f"Unsupported independent field generator: {generator}")


def _helmholtz_fd_points(
    frequency_Hz: float,
    count: int,
    height_m: float,
    sound_speed_m_s: float,
    loss_factor: float,
) -> pd.DataFrame:
    if count < 3:
        raise ValueError("Helmholtz benchmark requires at least three integration points")
    fine_count = max(513, 64 * count + 1)
    z = np.linspace(0.0, height_m, fine_count)
    dz = float(z[1] - z[0])
    wave_number = (2.0 * np.pi * frequency_Hz / sound_speed_m_s) * (1.0 + 1j * loss_factor)

    matrix = np.zeros((fine_count, fine_count), dtype=np.complex128)
    rhs = np.zeros(fine_count, dtype=np.complex128)
    matrix[0, 0] = 1.0
    rhs[0] = 1.0
    interior = np.arange(1, fine_count - 1)
    matrix[interior, interior - 1] = 1.0 / dz**2
    matrix[interior, interior] = -2.0 / dz**2 + wave_number**2
    matrix[interior, interior + 1] = 1.0 / dz**2
    # Rigid termination: dp/dz = 0 at the far wall.
    matrix[-1, -1] = 1.0
    matrix[-1, -2] = -1.0
    pressure = spsolve(csc_matrix(matrix), rhs)
    amplitude = np.abs(pressure)

    edges = np.linspace(0.0, height_m, count + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])
    binned = np.empty(count, dtype=float)
    for index in range(count):
        if index == count - 1:
            mask = (z >= edges[index]) & (z <= edges[index + 1])
        else:
            mask = (z >= edges[index]) & (z < edges[index + 1])
        binned[index] = float(np.sqrt(np.mean(amplitude[mask] ** 2)))
    binned = _normalize_shape(binned)
    return pd.DataFrame(
        {
            "point_id": np.arange(count, dtype=int),
            "x_norm": centers / height_m,
            "z_m": centers,
            "r_m": np.zeros(count, dtype=float),
            "path_coordinate": centers / height_m,
            "pressure_shape": binned,
            "space_weight": np.full(count, 1.0 / count),
        }
    )


def _rayleigh_piston_points(
    frequency_Hz: float,
    count: int,
    height_m: float,
    reactor_radius_m: float,
    sound_speed_m_s: float,
    piston_radius_m: float,
    attenuation_m_inv: float,
    radial_quadrature: int,
    angular_quadrature: int,
) -> pd.DataFrame:
    if count < 4:
        raise ValueError("Rayleigh benchmark requires at least four integration points")
    radial_count = 2
    axial_count = int(np.ceil(count / radial_count))
    z_edges = np.linspace(0.004, height_m, axial_count + 1)
    r_edges = np.linspace(0.0, reactor_radius_m, radial_count + 1)

    source_edges = np.linspace(0.0, piston_radius_m, radial_quadrature + 1)
    source_radius = 0.5 * (source_edges[:-1] + source_edges[1:])
    source_width = np.diff(source_edges)
    theta = (np.arange(angular_quadrature, dtype=float) + 0.5) * (2.0 * np.pi / angular_quadrature)
    source_radius_grid, theta_grid = np.meshgrid(source_radius, theta, indexing="ij")
    source_area = (
        source_radius_grid
        * source_width[:, None]
        * (2.0 * np.pi / angular_quadrature)
    )
    wave_number = 2.0 * np.pi * frequency_Hz / sound_speed_m_s

    rows: list[dict[str, float]] = []
    complex_pressure: list[complex] = []
    for axial_index in range(axial_count):
        z_value = 0.5 * (z_edges[axial_index] + z_edges[axial_index + 1])
        dz = z_edges[axial_index + 1] - z_edges[axial_index]
        for radial_index in range(radial_count):
            r_value = 0.5 * (r_edges[radial_index] + r_edges[radial_index + 1])
            annulus_area = np.pi * (r_edges[radial_index + 1] ** 2 - r_edges[radial_index] ** 2)
            distance = np.sqrt(
                z_value**2
                + r_value**2
                + source_radius_grid**2
                - 2.0 * r_value * source_radius_grid * np.cos(theta_grid)
            )
            kernel = np.exp(-(attenuation_m_inv + 1j * wave_number) * distance) / np.maximum(distance, 1.0e-12)
            complex_pressure.append(complex(np.sum(kernel * source_area)))
            rows.append(
                {
                    "z_m": float(z_value),
                    "r_m": float(r_value),
                    "x_norm": float(z_value / height_m),
                    "path_coordinate": float(z_value / height_m),
                    "space_weight": float(annulus_area * dz),
                }
            )
    frame = pd.DataFrame(rows).head(count).copy()
    frame["point_id"] = np.arange(len(frame), dtype=int)
    frame["pressure_shape"] = _normalize_shape(np.abs(np.asarray(complex_pressure[: len(frame)])))
    frame["space_weight"] = frame["space_weight"] / frame["space_weight"].sum()
    return frame[
        ["point_id", "x_norm", "z_m", "r_m", "path_coordinate", "pressure_shape", "space_weight"]
    ]


def _normalize_shape(values: np.ndarray) -> np.ndarray:
    values = np.nan_to_num(np.asarray(values, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    maximum = float(values.max(initial=0.0))
    if maximum <= 0.0:
        raise RuntimeError("Independent acoustic field has zero amplitude everywhere")
    return np.clip(values / maximum, 0.0, 1.0)


__all__ = ["build_independent_acoustic_points"]

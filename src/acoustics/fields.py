"""Idealized acoustic fields for virtual LABP prior worlds."""

from __future__ import annotations

import numpy as np
import pandas as pd


def build_acoustic_points(
    reactor_type: str,
    points_per_reactor: int,
    height_m: float,
    radius_m: float,
    horn_lz_m: float,
    horn_lr_m: float,
) -> pd.DataFrame:
    """Return spatial points with normalized pressure shape and integration weights."""

    if reactor_type == "uniform":
        return _uniform_points(points_per_reactor, height_m)
    if reactor_type == "standing_wave":
        return _standing_wave_points(points_per_reactor, height_m)
    if reactor_type == "horn_near_field":
        return _horn_points(points_per_reactor, height_m, radius_m, horn_lz_m, horn_lr_m)
    raise ValueError(f"Unsupported reactor_type: {reactor_type}")


def apply_mean_field_attenuation(
    points: pd.DataFrame,
    pressure_amplitude_Pa: float,
    attenuation_strength: float,
    density_proxy: np.ndarray,
) -> np.ndarray:
    """Apply bounded mean-field shielding to an idealized pressure field.

    `attenuation_strength` is a sampled nuisance/sensitivity parameter used to
    test how cavitation shielding could limit local effective pressure. It is
    dimensionless in this reduced-order closure and should not be interpreted as
    a calibrated acoustic absorption coefficient for a specific reactor.
    """

    pa0 = pressure_amplitude_Pa * points["pressure_shape"].to_numpy(dtype=float)
    if attenuation_strength <= 0:
        return pa0

    density = np.nan_to_num(np.asarray(density_proxy, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    if density.max() > 0:
        density = density / density.max()
    order = np.argsort(points["path_coordinate"].to_numpy(dtype=float))
    cumulative = np.zeros_like(density)
    running = 0.0
    weights = points["space_weight"].to_numpy(dtype=float)
    for idx in order:
        running += density[idx] * weights[idx]
        cumulative[idx] = running
    if cumulative.max() > 0:
        cumulative = cumulative / cumulative.max()
    return pa0 * np.exp(-attenuation_strength * cumulative)


def _uniform_points(count: int, height_m: float) -> pd.DataFrame:
    x = (np.arange(count, dtype=float) + 0.5) / count
    return pd.DataFrame(
        {
            "point_id": np.arange(count, dtype=int),
            "x_norm": x,
            "z_m": x * height_m,
            "r_m": 0.0,
            "path_coordinate": x,
            "pressure_shape": np.ones(count, dtype=float),
            "space_weight": np.full(count, 1.0 / count),
        }
    )


def _standing_wave_points(count: int, height_m: float) -> pd.DataFrame:
    x = (np.arange(count, dtype=float) + 0.5) / count
    shape = 0.15 + 0.85 * np.abs(np.sin(np.pi * x))
    shape = shape / shape.max()
    return pd.DataFrame(
        {
            "point_id": np.arange(count, dtype=int),
            "x_norm": x,
            "z_m": x * height_m,
            "r_m": 0.0,
            "path_coordinate": x,
            "pressure_shape": shape,
            "space_weight": np.full(count, 1.0 / count),
        }
    )


def _horn_points(
    count: int,
    height_m: float,
    radius_m: float,
    horn_lz_m: float,
    horn_lr_m: float,
) -> pd.DataFrame:
    radial_count = max(4, int(round(np.sqrt(count / 2))))
    axial_count = max(4, int(np.ceil(count / radial_count)))
    z_edges = np.linspace(0.0, height_m, axial_count + 1)
    r_edges = np.linspace(0.0, radius_m, radial_count + 1)
    rows = []
    for iz in range(axial_count):
        z = 0.5 * (z_edges[iz] + z_edges[iz + 1])
        dz = z_edges[iz + 1] - z_edges[iz]
        for ir in range(radial_count):
            r = 0.5 * (r_edges[ir] + r_edges[ir + 1])
            annulus_area = np.pi * (r_edges[ir + 1] ** 2 - r_edges[ir] ** 2)
            shape = np.exp(-z / horn_lz_m) * np.exp(-(r**2) / (2.0 * horn_lr_m**2))
            rows.append(
                {
                    "z_m": z,
                    "r_m": r,
                    "x_norm": z / max(height_m, 1.0e-12),
                    "path_coordinate": z / max(height_m, 1.0e-12),
                    "pressure_shape": shape,
                    "space_weight": annulus_area * dz,
                }
            )
    frame = pd.DataFrame(rows).head(count).copy()
    frame["point_id"] = np.arange(len(frame), dtype=int)
    frame["pressure_shape"] = frame["pressure_shape"] / frame["pressure_shape"].max()
    frame["space_weight"] = frame["space_weight"] / frame["space_weight"].sum()
    return frame[["point_id", "x_norm", "z_m", "r_m", "path_coordinate", "pressure_shape", "space_weight"]]

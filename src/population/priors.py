"""Population-prior worlds for LABP smoke tests."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


P_ATM = 101_325.0


@dataclass(frozen=True)
class PriorWorld:
    world_id: int
    nuclei_mode: str
    number_density_m3: float
    eta_ac: float
    attenuation_strength: float
    spatial_focus: float
    fragmentation_strength: float


def sample_prior_worlds(
    count: int,
    nuclei_modes: list[str],
    number_density_range_m3: tuple[float, float],
    eta_ac_range: tuple[float, float],
    attenuation_strength_range: tuple[float, float],
    spatial_focus_range: tuple[float, float],
    fragmentation_strength_range: tuple[float, float],
    rng: np.random.Generator,
) -> list[PriorWorld]:
    """Sample nuisance-variable worlds."""

    worlds = []
    for idx in range(count):
        worlds.append(
            PriorWorld(
                world_id=idx,
                nuclei_mode=str(nuclei_modes[idx % len(nuclei_modes)]),
                number_density_m3=float(_log_uniform(number_density_range_m3, rng)),
                eta_ac=float(rng.uniform(*eta_ac_range)),
                attenuation_strength=float(rng.uniform(*attenuation_strength_range)),
                spatial_focus=float(rng.uniform(*spatial_focus_range)),
                fragmentation_strength=float(rng.uniform(*fragmentation_strength_range)),
            )
        )
    return worlds


def radius_grid(count: int, min_m: float, max_m: float) -> tuple[np.ndarray, np.ndarray]:
    """Return radius centers and integration widths."""

    edges = np.geomspace(min_m, max_m, count + 1)
    centers = np.sqrt(edges[:-1] * edges[1:])
    widths = np.diff(edges)
    return centers, widths


def build_population_table(
    points: pd.DataFrame,
    radii_m: np.ndarray,
    dR_m: np.ndarray,
    frequency_Hz: float,
    pressure_eff_Pa: np.ndarray,
    world: PriorWorld,
) -> pd.DataFrame:
    """Build a discretized latent population prior table."""

    r_res = minnaert_radius(frequency_Hz)
    radius_pdf = _radius_pdf(radii_m, r_res, world.nuclei_mode)
    radius_pdf = radius_pdf / max(float(np.sum(radius_pdf * dR_m)), 1.0e-300)

    spatial_weight = _spatial_preference(points, world.spatial_focus)
    spatial_weight = spatial_weight / max(float(np.sum(spatial_weight * points["space_weight"].to_numpy())), 1.0e-300)

    rows = []
    for point_idx, point in points.iterrows():
        pa_eff = float(pressure_eff_Pa[point_idx])
        survival = _survival_probability(radii_m, pa_eff, r_res, world.fragmentation_strength)
        density = world.number_density_m3 * spatial_weight[point_idx] * radius_pdf * survival
        for radius_idx, radius in enumerate(radii_m):
            rows.append(
                {
                    "point_id": int(point["point_id"]),
                    "radius_id": int(radius_idx),
                    "R0_m": float(radius),
                    "dR_m": float(dR_m[radius_idx]),
                    "space_weight": float(point["space_weight"]),
                    "pressure_eff_Pa": pa_eff,
                    "n_density_m3_m": float(density[radius_idx]),
                }
            )
    return pd.DataFrame(rows)


def build_fixed_distribution_population_table(
    points: pd.DataFrame,
    radii_m: np.ndarray,
    dR_m: np.ndarray,
    pressure_eff_Pa: np.ndarray,
    world: PriorWorld,
    median_m: float = 2.5e-6,
    sigma: float = 1.0,
) -> pd.DataFrame:
    """Build a fixed radius/spatial population independent of f, P and reactor shape."""

    radius_pdf = _lognormal_pdf(radii_m, median_m, sigma)
    radius_pdf = radius_pdf / max(float(np.sum(radius_pdf * dR_m)), 1.0e-300)
    spatial_weight = np.ones(len(points), dtype=float)
    spatial_weight = spatial_weight / max(float(np.sum(spatial_weight * points["space_weight"].to_numpy())), 1.0e-300)

    rows = []
    for point_idx, point in points.iterrows():
        pa_eff = float(pressure_eff_Pa[point_idx])
        density = world.number_density_m3 * spatial_weight[point_idx] * radius_pdf
        for radius_idx, radius in enumerate(radii_m):
            rows.append(
                {
                    "point_id": int(point["point_id"]),
                    "radius_id": int(radius_idx),
                    "R0_m": float(radius),
                    "dR_m": float(dR_m[radius_idx]),
                    "space_weight": float(point["space_weight"]),
                    "pressure_eff_Pa": pa_eff,
                    "n_density_m3_m": float(density[radius_idx]),
                }
            )
    return pd.DataFrame(rows)


def density_proxy_by_point(
    points: pd.DataFrame,
    radii_m: np.ndarray,
    dR_m: np.ndarray,
    frequency_Hz: float,
    pressure_nominal_Pa: np.ndarray,
    world: PriorWorld,
) -> np.ndarray:
    """A cheap pointwise density proxy used before attenuation is applied."""

    r_res = minnaert_radius(frequency_Hz)
    radius_pdf = _radius_pdf(radii_m, r_res, world.nuclei_mode)
    radius_pdf = radius_pdf / max(float(np.sum(radius_pdf * dR_m)), 1.0e-300)
    spatial_weight = _spatial_preference(points, world.spatial_focus)
    values = []
    for point_idx in range(len(points)):
        survival = _survival_probability(radii_m, pressure_nominal_Pa[point_idx], r_res, world.fragmentation_strength)
        values.append(float(np.sum(radius_pdf * survival * dR_m)) * spatial_weight[point_idx])
    return np.asarray(values)


def fixed_density_proxy_by_point(points: pd.DataFrame) -> np.ndarray:
    """Condition-independent density proxy for fixed-distribution ablations."""

    return np.ones(len(points), dtype=float)


def minnaert_radius(frequency_Hz: float | np.ndarray) -> np.ndarray:
    gamma = 1.4
    rho = 997.0
    return (1.0 / (2.0 * np.pi * np.asarray(frequency_Hz))) * np.sqrt(3.0 * gamma * P_ATM / rho)


def _radius_pdf(radii_m: np.ndarray, r_res: float, nuclei_mode: str) -> np.ndarray:
    if nuclei_mode == "small_nuclei":
        components = [(0.55, 0.18 * r_res, 0.55), (0.35, 0.55 * r_res, 0.45), (0.10, 1.8 * r_res, 0.55)]
    elif nuclei_mode == "resonant":
        components = [(0.20, 0.25 * r_res, 0.50), (0.60, 0.9 * r_res, 0.32), (0.20, 1.7 * r_res, 0.45)]
    elif nuclei_mode == "broad_tail":
        components = [(0.30, 0.25 * r_res, 0.75), (0.35, 1.0 * r_res, 0.55), (0.35, 2.8 * r_res, 0.70)]
    else:
        raise ValueError(f"Unsupported nuclei_mode: {nuclei_mode}")
    pdf = np.zeros_like(radii_m, dtype=float)
    for weight, median, sigma in components:
        median = np.clip(median, radii_m.min(), radii_m.max())
        pdf += weight * _lognormal_pdf(radii_m, median, sigma)
    return pdf


def _lognormal_pdf(radii_m: np.ndarray, median_m: float, sigma: float) -> np.ndarray:
    safe_r = np.maximum(radii_m, 1.0e-300)
    mu = np.log(median_m)
    return np.exp(-0.5 * ((np.log(safe_r) - mu) / sigma) ** 2) / (safe_r * sigma * np.sqrt(2.0 * np.pi))


def _spatial_preference(points: pd.DataFrame, spatial_focus: float) -> np.ndarray:
    shape = points["pressure_shape"].to_numpy(dtype=float)
    return 0.2 + np.power(np.maximum(shape, 0.0), spatial_focus)


def _survival_probability(
    radii_m: np.ndarray,
    pressure_eff_Pa: float,
    r_res: float,
    fragmentation_strength: float,
) -> np.ndarray:
    activation = _sigmoid((pressure_eff_Pa - 120_000.0) / 80_000.0)
    large_gate = _sigmoid((radii_m / max(r_res, 1.0e-12) - 1.8) / 0.4)
    high_pressure = _sigmoid((pressure_eff_Pa - 650_000.0) / 120_000.0)
    fragmentation = 1.0 - fragmentation_strength * high_pressure * large_gate
    return np.clip((0.15 + 0.85 * activation) * fragmentation, 0.03, 1.0)


def _sigmoid(x: np.ndarray | float) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -60.0, 60.0)))


def _log_uniform(bounds: tuple[float, float], rng: np.random.Generator) -> float:
    low, high = float(bounds[0]), float(bounds[1])
    return float(np.exp(rng.uniform(np.log(low), np.log(high))))

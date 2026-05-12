"""Spatial smoothness penalty for latent bubble population fields."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SpatialSmoothnessParams:
    """Weights and numerical settings for the smoothness constraint.

    The penalty is diagnostic/regularizing: it discourages unnecessarily rough
    spatial density fields while allowing reactor-specific gradients. Horn
    near-fields therefore use a lower default weight than standing-wave fields.
    """

    uniform_weight: float = 0.1
    standing_wave_weight: float = 1.0
    horn_near_field_weight: float = 0.25
    horn_k_nearest: int = 3
    eps: float = 1.0e-300
    log_transform: bool = True

    def weight_for(self, reactor_type: str) -> float:
        if reactor_type == "uniform":
            return float(self.uniform_weight)
        if reactor_type == "standing_wave":
            return float(self.standing_wave_weight)
        if reactor_type == "horn_near_field":
            return float(self.horn_near_field_weight)
        raise ValueError(f"Unsupported reactor_type: {reactor_type!r}")


def point_population_density(
    table: pd.DataFrame,
    *,
    point_column: str = "point_id",
    density_column: str = "n_density_m3_m",
    radius_width_column: str = "dR_m",
    failure_risk_column: str = "failure_risk",
    failure_risk_damping_weight: float = 0.5,
) -> pd.Series:
    """Integrate `n_theta(x,R0)` over radius to obtain pointwise `N_theta(x)`."""

    work = table[[point_column, density_column, radius_width_column]].copy()
    weight = work[density_column].to_numpy(dtype=float) * work[radius_width_column].to_numpy(dtype=float)
    if failure_risk_column in table:
        risk = np.clip(table[failure_risk_column].to_numpy(dtype=float), 0.0, 1.0)
        weight = weight * np.clip(1.0 - float(failure_risk_damping_weight) * risk, 0.0, 1.0)
    work["point_population_density"] = np.maximum(weight, 0.0)
    return work.groupby(point_column)["point_population_density"].sum()


def smoothness_penalty_from_population_table(
    points: pd.DataFrame,
    table: pd.DataFrame,
    reactor_type: str,
    params: SpatialSmoothnessParams | None = None,
) -> dict[str, float | int | str]:
    """Compute a weighted smoothness penalty from a radius-resolved population table."""

    density = point_population_density(table)
    aligned = points[["point_id"]].copy()
    aligned["point_population_density"] = aligned["point_id"].map(density).fillna(0.0)
    return spatial_smoothness_penalty(
        points=points,
        point_values=aligned["point_population_density"].to_numpy(dtype=float),
        reactor_type=reactor_type,
        params=params,
    )


def spatial_smoothness_penalty(
    points: pd.DataFrame,
    point_values: np.ndarray | pd.Series,
    reactor_type: str,
    params: SpatialSmoothnessParams | None = None,
) -> dict[str, float | int | str]:
    """Return smoothness metrics for pointwise latent population values."""

    params = params or SpatialSmoothnessParams()
    values = np.nan_to_num(np.asarray(point_values, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    values = np.maximum(values, 0.0)
    if params.log_transform:
        reference = np.median(values[values > 0.0]) if np.any(values > 0.0) else 1.0
        transformed = np.log((values + params.eps) / max(float(reference), params.eps))
    else:
        reference = float(np.mean(values)) if np.any(values > 0.0) else 1.0
        transformed = values / max(reference, params.eps)

    edges = build_spatial_edges(points, reactor_type=reactor_type, params=params)
    if edges.empty:
        raw_penalty = 0.0
    else:
        point_ids = points["point_id"].to_numpy(dtype=int)
        id_to_position = {int(point_id): idx for idx, point_id in enumerate(point_ids)}
        src = np.asarray([id_to_position[int(point_id)] for point_id in edges["source"]], dtype=int)
        dst = np.asarray([id_to_position[int(point_id)] for point_id in edges["target"]], dtype=int)
        distance = np.maximum(edges["normalized_distance"].to_numpy(dtype=float), params.eps)
        edge_weight = edges["edge_weight"].to_numpy(dtype=float)
        gradient = (transformed[dst] - transformed[src]) / distance
        raw_penalty = float(np.sum(edge_weight * gradient**2) / max(float(np.sum(edge_weight)), params.eps))

    reactor_weight = params.weight_for(reactor_type)
    return {
        "reactor_type": reactor_type,
        "smoothness_raw_penalty": raw_penalty,
        "smoothness_weight": reactor_weight,
        "smoothness_weighted_penalty": float(reactor_weight * raw_penalty),
        "smoothness_edge_count": int(len(edges)),
        "smoothness_value_min": float(values.min()) if len(values) else 0.0,
        "smoothness_value_median": float(np.median(values)) if len(values) else 0.0,
        "smoothness_value_max": float(values.max()) if len(values) else 0.0,
        "smoothness_log_value_range": float(np.nanmax(transformed) - np.nanmin(transformed)) if len(values) else 0.0,
    }


def build_spatial_edges(
    points: pd.DataFrame,
    reactor_type: str,
    params: SpatialSmoothnessParams | None = None,
) -> pd.DataFrame:
    """Build finite-difference graph edges for a reactor spatial grid."""

    params = params or SpatialSmoothnessParams()
    if reactor_type == "horn_near_field":
        return _nearest_neighbor_edges(points, k_nearest=params.horn_k_nearest, eps=params.eps)
    return _path_edges(points, eps=params.eps)


def _path_edges(points: pd.DataFrame, eps: float) -> pd.DataFrame:
    ordered = points.sort_values("path_coordinate").reset_index(drop=True)
    point_ids = ordered["point_id"].to_numpy(dtype=int)
    coord = ordered["path_coordinate"].to_numpy(dtype=float)
    distances = np.diff(coord)
    positive = distances[distances > eps]
    median_distance = float(np.median(positive)) if len(positive) else 1.0
    rows = []
    for idx, distance in enumerate(distances):
        if distance <= eps:
            continue
        rows.append(
            {
                "source": int(point_ids[idx]),
                "target": int(point_ids[idx + 1]),
                "distance": float(distance),
                "normalized_distance": float(distance / median_distance),
                "edge_weight": 1.0,
            }
        )
    return pd.DataFrame(rows)


def _nearest_neighbor_edges(points: pd.DataFrame, k_nearest: int, eps: float) -> pd.DataFrame:
    coords = points[["z_m", "r_m"]].to_numpy(dtype=float)
    point_ids = points["point_id"].to_numpy(dtype=int)
    n_points = len(points)
    if n_points < 2:
        return pd.DataFrame(columns=["source", "target", "distance", "normalized_distance", "edge_weight"])

    distances = np.linalg.norm(coords[:, None, :] - coords[None, :, :], axis=-1)
    np.fill_diagonal(distances, np.inf)
    edges: set[tuple[int, int]] = set()
    for idx in range(n_points):
        nearest = np.argsort(distances[idx])[: max(1, int(k_nearest))]
        for other in nearest:
            if not np.isfinite(distances[idx, other]) or distances[idx, other] <= eps:
                continue
            source = int(min(point_ids[idx], point_ids[other]))
            target = int(max(point_ids[idx], point_ids[other]))
            edges.add((source, target))

    rows = []
    id_to_index = {int(point_id): idx for idx, point_id in enumerate(point_ids)}
    positive_distances = []
    for source, target in sorted(edges):
        distance = float(distances[id_to_index[source], id_to_index[target]])
        positive_distances.append(distance)
    median_distance = float(np.median(positive_distances)) if positive_distances else 1.0
    for source, target in sorted(edges):
        distance = float(distances[id_to_index[source], id_to_index[target]])
        rows.append(
            {
                "source": source,
                "target": target,
                "distance": distance,
                "normalized_distance": float(distance / max(median_distance, eps)),
                "edge_weight": 1.0,
            }
        )
    return pd.DataFrame(rows)


__all__ = [
    "SpatialSmoothnessParams",
    "build_spatial_edges",
    "point_population_density",
    "smoothness_penalty_from_population_table",
    "spatial_smoothness_penalty",
]

"""Physical constraint utilities for LABP virtual worlds."""

from .smoothness import (
    SpatialSmoothnessParams,
    build_spatial_edges,
    point_population_density,
    smoothness_penalty_from_population_table,
    spatial_smoothness_penalty,
)

__all__ = [
    "SpatialSmoothnessParams",
    "build_spatial_edges",
    "point_population_density",
    "smoothness_penalty_from_population_table",
    "spatial_smoothness_penalty",
]

"""Inference utilities."""

from .marginalize_u import (
    MarginalizationConfig,
    band_width_summary,
    marginalize_over_nuisance,
    merge_state_fractions,
)

__all__ = [
    "MarginalizationConfig",
    "band_width_summary",
    "marginalize_over_nuisance",
    "merge_state_fractions",
]

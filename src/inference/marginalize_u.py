"""Nuisance-variable marginalization utilities for LABP outputs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class MarginalizationConfig:
    """Grouping and quantile settings for marginalizing over nuisance worlds."""

    group_columns: tuple[str, ...] = ("condition_id", "reactor_type", "frequency_Hz", "pressure_Pa")
    quantiles: tuple[float, ...] = (0.1, 0.5, 0.9)


def marginalize_over_nuisance(
    frame: pd.DataFrame,
    value_columns: Iterable[str],
    config: MarginalizationConfig | None = None,
) -> pd.DataFrame:
    """Return mean/std/quantile bands after integrating over nuisance u."""

    config = config or MarginalizationConfig()
    value_columns = list(value_columns)
    rows = []
    for group_key, group in frame.groupby(list(config.group_columns), dropna=False):
        if not isinstance(group_key, tuple):
            group_key = (group_key,)
        row = {column: value for column, value in zip(config.group_columns, group_key, strict=True)}
        row["nuisance_samples"] = int(len(group))
        for column in value_columns:
            values = pd.to_numeric(group[column], errors="coerce").to_numpy(dtype=float)
            finite = values[np.isfinite(values)]
            row[f"{column}_mean"] = float(np.mean(finite)) if len(finite) else np.nan
            row[f"{column}_std"] = float(np.std(finite, ddof=0)) if len(finite) else np.nan
            for quantile in config.quantiles:
                label = f"q{int(round(quantile * 100)):02d}"
                row[f"{column}_{label}"] = float(np.quantile(finite, quantile)) if len(finite) else np.nan
        rows.append(row)
    return pd.DataFrame(rows).sort_values(list(config.group_columns)).reset_index(drop=True)


def merge_state_fractions(
    macro: pd.DataFrame,
    states: pd.DataFrame,
    state_order: Iterable[str],
    value_column: str = "population_contribution",
) -> pd.DataFrame:
    """Merge integrated latent state fractions into a macro-observable table."""

    state_order = list(state_order)
    pivot = states.pivot_table(index="world_id", columns="state", values=value_column, aggfunc="sum", fill_value=0.0)
    for state in state_order:
        if state not in pivot:
            pivot[state] = 0.0
    pivot = pivot[state_order]
    fractions = pivot.div(pivot.sum(axis=1).replace(0.0, np.nan), axis=0).fillna(0.0)
    fractions.columns = [f"state_fraction_{state}" for state in state_order]
    merged = macro.merge(fractions, left_on="world_id", right_index=True, how="left")
    merged[[f"state_fraction_{state}" for state in state_order]] = merged[
        [f"state_fraction_{state}" for state in state_order]
    ].fillna(0.0)
    return merged


def band_width_summary(
    marginalized: pd.DataFrame,
    value_columns: Iterable[str],
    low_label: str = "q10",
    high_label: str = "q90",
) -> pd.DataFrame:
    """Summarize uncertainty-band widths across marginalized conditions."""

    rows = []
    for column in value_columns:
        width = marginalized[f"{column}_{high_label}"] - marginalized[f"{column}_{low_label}"]
        rows.append(
            {
                "value_column": column,
                "conditions": int(len(marginalized)),
                "median_band_width": float(width.median()),
                "p90_band_width": float(width.quantile(0.9)),
                "median_std": float(marginalized[f"{column}_std"].median()),
            }
        )
    return pd.DataFrame(rows)

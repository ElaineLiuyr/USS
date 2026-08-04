"""State-free virtual observable targets from dimensionless local fields.

The target graph in this module is deliberately separate from the soft-state
graph.  It performs one population integration over continuous dimensionless
fields and never reads a ``pi_*`` column.  Mechanical states may therefore be
used to analyse the learned population without also defining its targets.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Mapping

import numpy as np
import pandas as pd


STATE_FREE_LOCAL_COLUMNS = {
    "Y_SL": "local_state_free_SL",
    "Y_OH": "local_state_free_OH",
    "Y_H2O2": "local_state_free_H2O2",
    "Y_KI": "local_state_free_KI",
}


@dataclass(frozen=True)
class StateFreeTargetConfig:
    """Column mapping and nonnegative weights for state-free targets.

    Every configured field must already be dimensionless.  Canonical defaults
    use the ``Z_*`` names emitted by the proxy-normalization layer.
    """

    sl_field: str = "Z_SL_low"
    oh_field: str = "Z_OH_low"
    h2o2_bubble_field: str = "Z_H2O2_bubble_low"
    h2o2_recomb_field: str = "Z_H2O2_recomb_low"
    hot_loss_field: str = "Z_hot_loss_low"
    sl_weight: float = 1.0
    oh_weight: float = 1.0
    h2o2_bubble_weight: float = 1.0
    h2o2_recomb_weight: float = 1.0
    h2o2_hot_loss_weight: float = 0.25
    ki_oh_weight: float = 1.0
    ki_h2o2_weight: float = 1.0
    ki_hot_loss_weight: float = 0.35
    failure_risk_damping_weight: float = 0.5
    population_reference_m3: float = 1.0e12
    eps: float = 1.0e-300

    @property
    def field_columns(self) -> tuple[str, ...]:
        return (
            self.sl_field,
            self.oh_field,
            self.h2o2_bubble_field,
            self.h2o2_recomb_field,
            self.hot_loss_field,
        )

    def validate(self) -> None:
        for item in fields(self):
            value = getattr(self, item.name)
            if item.name.endswith("_field"):
                if not isinstance(value, str) or not value:
                    raise ValueError(f"{item.name} must name a dimensionless field column")
                continue
            numeric = float(value)
            if not np.isfinite(numeric) or numeric < 0.0:
                raise ValueError(f"{item.name} must be finite and nonnegative; got {value!r}")
        if self.population_reference_m3 <= 0.0 or self.eps <= 0.0:
            raise ValueError("population_reference_m3 and eps must be positive")


def integrate_state_free_targets(
    table: pd.DataFrame,
    config: StateFreeTargetConfig | None = None,
) -> tuple[dict[str, float], pd.DataFrame]:
    """Integrate continuous dimensionless fields without soft-state gating.

    ``n_density_m3_m * dR_m * space_weight / population_reference_m3``
    supplies a dimensionless quadrature weight.  Because all ``Z_*`` inputs are
    dimensionless, each returned ``Y_*`` is dimensionless as well.
    """

    cfg = config or StateFreeTargetConfig()
    cfg.validate()
    assert_state_free_target_contract(table)
    _require_columns(
        table,
        ("n_density_m3_m", "dR_m", "space_weight", *cfg.field_columns),
    )
    work = table.copy()
    weight = state_free_population_weight(work, cfg)
    z_sl = _nonnegative(work[cfg.sl_field])
    z_oh = _nonnegative(work[cfg.oh_field])
    z_h2o2_bubble = _nonnegative(work[cfg.h2o2_bubble_field])
    z_h2o2_recomb = _nonnegative(work[cfg.h2o2_recomb_field])
    z_hot_loss = _nonnegative(work[cfg.hot_loss_field])

    h2o2_source = (
        cfg.h2o2_bubble_weight * z_h2o2_bubble
        + cfg.h2o2_recomb_weight * z_h2o2_recomb
    )
    # Bubble and recombination channels are normalized separately and each is
    # included exactly once.  A single hot-loss channel replaces the former
    # duplicate ``red``/``consume`` aliases.
    h2o2_net = np.maximum(h2o2_source - cfg.h2o2_hot_loss_weight * z_hot_loss, 0.0)
    ki_net = np.maximum(
        cfg.ki_oh_weight * z_oh
        + cfg.ki_h2o2_weight * h2o2_source
        - cfg.ki_hot_loss_weight * z_hot_loss,
        0.0,
    )

    work[STATE_FREE_LOCAL_COLUMNS["Y_SL"]] = weight * cfg.sl_weight * z_sl
    work[STATE_FREE_LOCAL_COLUMNS["Y_OH"]] = weight * cfg.oh_weight * z_oh
    work[STATE_FREE_LOCAL_COLUMNS["Y_H2O2"]] = weight * h2o2_net
    work[STATE_FREE_LOCAL_COLUMNS["Y_KI"]] = weight * ki_net
    work["state_free_population_weight_normalized"] = weight
    work["state_free_population_weight_m3"] = weight * cfg.population_reference_m3

    observables = {
        observable: float(work[column].sum())
        for observable, column in STATE_FREE_LOCAL_COLUMNS.items()
    }
    observables.update(
        {
            "failure_risk_weighted_mean": _weighted_failure_risk(work, weight, cfg.eps),
            "active_population_integral": float(work["state_free_population_weight_m3"].sum()),
            "normalized_active_population_integral": float(weight.sum()),
        }
    )
    return observables, work


def state_free_population_weight(
    table: pd.DataFrame,
    config: StateFreeTargetConfig | None = None,
) -> pd.Series:
    """Return dimensionless population quadrature weights."""

    cfg = config or StateFreeTargetConfig()
    cfg.validate()
    base = (
        _nonnegative(table["n_density_m3_m"])
        * _nonnegative(table["dR_m"])
        * _nonnegative(table["space_weight"])
        / cfg.population_reference_m3
    )
    risk_values = table["failure_risk"] if "failure_risk" in table else np.zeros(len(table))
    risk = np.clip(np.nan_to_num(np.asarray(risk_values, dtype=float), nan=0.0), 0.0, 1.0)
    damping = np.clip(1.0 - cfg.failure_risk_damping_weight * risk, 0.0, 1.0)
    return pd.Series(np.asarray(base) * damping, index=table.index, dtype=float)


def state_free_radius_contributions(
    component_table: pd.DataFrame,
    edges_m: np.ndarray,
) -> pd.DataFrame:
    """Aggregate state-free local targets by radius, never by soft state.

    All reductions below are positional NumPy reductions.  Generator query
    tables can legitimately carry repeated pandas index labels; using
    label-based ``.loc`` selection in that case can count a component more
    than once even though the radius-bin masks themselves are disjoint.
    """

    edges = np.asarray(edges_m, dtype=float)
    if edges.ndim != 1 or len(edges) < 2 or not np.all(np.diff(edges) > 0.0):
        raise ValueError("edges_m must be a strictly increasing one-dimensional array")
    _require_columns(
        component_table,
        ("R0_m", "state_free_population_weight_m3", *STATE_FREE_LOCAL_COLUMNS.values()),
    )
    radius = _column_array(component_table, "R0_m")
    bin_ids = np.clip(np.digitize(radius, edges, right=False) - 1, 0, len(edges) - 2)
    population_values = _column_array(component_table, "state_free_population_weight_m3")
    local_values = {
        observable: _column_array(component_table, column)
        for observable, column in STATE_FREE_LOCAL_COLUMNS.items()
    }
    population_total = float(np.sum(population_values))
    observable_totals = {
        observable: float(np.sum(values))
        for observable, values in local_values.items()
    }
    rows: list[dict[str, float | int]] = []
    for bin_id in range(len(edges) - 1):
        mask = bin_ids == bin_id
        population = float(np.sum(population_values[mask]))
        row: dict[str, float | int] = {
            "radius_bin": int(bin_id),
            "radius_min_m": float(edges[bin_id]),
            "radius_max_m": float(edges[bin_id + 1]),
            "radius_center_m": float(np.sqrt(edges[bin_id] * edges[bin_id + 1])),
            "population_contribution": population,
            "population_fraction": population / population_total if population_total > 0.0 else 0.0,
        }
        for observable, values in local_values.items():
            contribution = float(np.sum(values[mask]))
            total = observable_totals[observable]
            row[f"{observable}_contribution"] = contribution
            row[f"{observable}_fraction"] = contribution / total if total > 0.0 else 0.0
        rows.append(row)
    return pd.DataFrame(rows)


def target_provenance(config: StateFreeTargetConfig | None = None) -> Mapping[str, object]:
    """Return serializable metadata describing the separated target graph."""

    cfg = config or StateFreeTargetConfig()
    cfg.validate()
    return {
        "target_path": "state_free_continuous_dimensionless_fields",
        "uses_state_probabilities": False,
        "dimensionless_field_columns": list(cfg.field_columns),
        "population_reference_m3": float(cfg.population_reference_m3),
        "output_units": "dimensionless",
    }


def assert_state_free_target_contract(table: pd.DataFrame) -> None:
    """Reject state probabilities at the target-construction boundary.

    Generation should call this integration before appending mechanical-state
    columns.  Rejecting every ``pi_*`` input makes the absence of state gating a
    runtime invariant rather than a convention.
    """

    state_columns = [str(column) for column in table.columns if str(column).startswith("pi_")]
    if state_columns:
        raise ValueError(
            "State-free targets must be constructed from a table without state "
            f"probabilities; found {state_columns}"
        )


def _weighted_failure_risk(table: pd.DataFrame, weight: pd.Series, eps: float) -> float:
    if "failure_risk" not in table:
        return 0.0
    values = np.clip(table["failure_risk"].to_numpy(dtype=float), 0.0, 1.0)
    denominator = max(float(weight.sum()), eps)
    return float(np.sum(weight.to_numpy(dtype=float) * values) / denominator)


def _require_columns(table: pd.DataFrame, columns: tuple[str, ...]) -> None:
    missing = [column for column in columns if column not in table]
    if missing:
        raise KeyError(f"State-free target path is missing required columns: {missing}")


def _nonnegative(values: pd.Series) -> np.ndarray:
    array = np.nan_to_num(values.to_numpy(dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    return np.maximum(array, 0.0)


def _column_array(table: pd.DataFrame, column: str) -> np.ndarray:
    values = table[column]
    if isinstance(values, pd.DataFrame):
        values = values.iloc[:, 0]
    return values.to_numpy(dtype=float)


__all__ = [
    "STATE_FREE_LOCAL_COLUMNS",
    "StateFreeTargetConfig",
    "assert_state_free_target_contract",
    "integrate_state_free_targets",
    "state_free_population_weight",
    "state_free_radius_contributions",
    "target_provenance",
]

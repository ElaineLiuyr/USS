"""Configurable observable heads for virtual LABP worlds.

The public `integrate_observables` function preserves the v1 output contract:
it returns four macro observables (`Y_SL`, `Y_OH`, `Y_H2O2`, `Y_KI`) plus a
state-decomposition table with the same contribution/fraction columns used by
Figure 5 and the head-sensitivity diagnostics. The implementation is split
into explicit heads so the manuscript equations and sensitivity ranges can
refer to named, auditable weights rather than a monolithic smoke-test formula.
"""

from __future__ import annotations

from dataclasses import dataclass, fields

import numpy as np
import pandas as pd


STATE_NAMES = [
    "s0_low_activity",
    "s1_interfacial_ros",
    "s2_radical_producing",
    "s3_sl_active",
    "s4_over_hot_consuming",
]
STATE_SUFFIXES = ["s0", "s1", "s2", "s3", "s4"]
STATE_COLUMNS = [f"pi_phys_{state}" for state in STATE_NAMES]
LOCAL_PREFIX_BY_OBSERVABLE = {
    "SL": "local_SL",
    "OH": "local_OH",
    "H2O2": "local_H2O2",
    "KI": "local_KI",
}


@dataclass(frozen=True)
class ObservableHeadConfig:
    """Default nonnegative weights for SL/OH/H2O2/KI observable heads."""

    failure_risk_damping_weight: float = 0.5

    sl_s3_weight: float = 1.0
    sl_s4_weight: float = 0.65

    oh_s1_weight: float = 0.65
    oh_s2_weight: float = 1.0
    oh_s3_weight: float = 0.25

    h2o2_bubble_weight: float = 1.0
    h2o2_recomb_weight: float = 0.15
    h2o2_s1_weight: float = 1.0
    h2o2_s2_weight: float = 1.0
    h2o2_s3_weight: float = 0.25
    h2o2_s4_consumption_weight: float = 0.25

    ki_oh_weight: float = 1.0
    ki_h2o2_weight: float = 1.0
    ki_red_weight: float = 0.35
    ki_s1_weight: float = 1.0
    ki_s2_weight: float = 1.0
    ki_s3_weight: float = 0.20

    eps: float = 1.0e-300

    def validate(self) -> None:
        for item in fields(self):
            value = float(getattr(self, item.name))
            if value < 0.0:
                raise ValueError(f"Observable head weight must be nonnegative: {item.name}={value}")


def integrate_observables(
    table: pd.DataFrame,
    config: ObservableHeadConfig | None = None,
) -> tuple[dict[str, float], pd.DataFrame]:
    """Integrate SL/OH/H2O2/KI proxies and state contributions.

    This compatibility wrapper returns the same two objects as the original v1
    implementation. Use `integrate_observable_heads` when the component table is
    also needed for audits.
    """

    observables, state_decomposition, _components = integrate_observable_heads(table, config=config)
    return observables, state_decomposition


def integrate_observable_heads(
    table: pd.DataFrame,
    config: ObservableHeadConfig | None = None,
) -> tuple[dict[str, float], pd.DataFrame, pd.DataFrame]:
    """Evaluate all observable heads and return macro/state/component outputs."""

    cfg = config or ObservableHeadConfig()
    cfg.validate()
    work = table.copy()
    weight = compute_population_weight(work, cfg)
    probabilities = state_probabilities(work)

    sl_head(work, weight, probabilities, cfg)
    oh_ta_batch_head(work, weight, probabilities, cfg)
    h2o2_head(work, weight, probabilities, cfg)
    ki_net_oxidation_head(work, weight, probabilities, cfg)

    observables = {
        "Y_SL": float(work["local_SL"].sum()),
        "Y_OH": float(work["local_OH"].sum()),
        "Y_H2O2": float(work["local_H2O2"].sum()),
        "Y_KI": float(work["local_KI"].sum()),
        "failure_risk_weighted_mean": weighted_failure_risk_mean(work, weight, cfg),
        "active_population_integral": float(weight.sum()),
    }
    state_decomposition = state_contribution_table(work, weight, cfg)
    return observables, state_decomposition, work


def compute_population_weight(table: pd.DataFrame, config: ObservableHeadConfig | None = None) -> pd.Series:
    """Return population integration weights with failure-risk damping."""

    cfg = config or ObservableHeadConfig()
    base_weight = table["n_density_m3_m"] * table["dR_m"] * table["space_weight"]
    risk = np.clip(table.get("failure_risk", 0.0), 0.0, 1.0)
    risk_damping = 1.0 - cfg.failure_risk_damping_weight * risk
    return base_weight * np.clip(risk_damping, 0.0, 1.0)


def state_probabilities(table: pd.DataFrame) -> dict[str, pd.Series]:
    """Return state probability columns keyed by state suffix (`s0`...`s4`)."""

    return {suffix: table[column] for suffix, column in zip(STATE_SUFFIXES, STATE_COLUMNS)}


def sl_head(
    work: pd.DataFrame,
    weight: pd.Series,
    p: dict[str, pd.Series],
    config: ObservableHeadConfig | None = None,
) -> None:
    """Sonoluminescence head dominated by SL-active and over-hot states."""

    cfg = config or ObservableHeadConfig()
    work["local_SL_s0"] = 0.0
    work["local_SL_s1"] = 0.0
    work["local_SL_s2"] = 0.0
    work["local_SL_s3"] = weight * cfg.sl_s3_weight * p["s3"] * work["Phi_SL_low"]
    work["local_SL_s4"] = weight * cfg.sl_s4_weight * p["s4"] * work["Phi_SL_low"]
    _sum_state_components(work, "local_SL")


def oh_ta_batch_head(
    work: pd.DataFrame,
    weight: pd.Series,
    p: dict[str, pd.Series],
    config: ObservableHeadConfig | None = None,
) -> None:
    """Batch OH/TA head for bulk-escaping OH proxy."""

    cfg = config or ObservableHeadConfig()
    work["local_OH_s0"] = 0.0
    work["local_OH_s1"] = weight * cfg.oh_s1_weight * p["s1"] * work["Phi_OH_low"]
    work["local_OH_s2"] = weight * cfg.oh_s2_weight * p["s2"] * work["Phi_OH_low"]
    work["local_OH_s3"] = weight * cfg.oh_s3_weight * p["s3"] * work["Phi_OH_low"]
    work["local_OH_s4"] = 0.0
    _sum_state_components(work, "local_OH")


def h2o2_head(
    work: pd.DataFrame,
    weight: pd.Series,
    p: dict[str, pd.Series],
    config: ObservableHeadConfig | None = None,
) -> None:
    """H2O2 head with source terms and over-hot consumption."""

    cfg = config or ObservableHeadConfig()
    h2o2_source = cfg.h2o2_bubble_weight * work["Phi_H2O2_low"] + cfg.h2o2_recomb_weight * work[
        "Phi_H2O2_recomb_low"
    ]
    work["local_H2O2_s0_raw"] = 0.0
    work["local_H2O2_s1_raw"] = weight * cfg.h2o2_s1_weight * p["s1"] * h2o2_source
    work["local_H2O2_s2_raw"] = weight * cfg.h2o2_s2_weight * p["s2"] * h2o2_source
    work["local_H2O2_s3_raw"] = weight * cfg.h2o2_s3_weight * p["s3"] * h2o2_source
    work["local_H2O2_s4_consumption"] = weight * cfg.h2o2_s4_consumption_weight * p["s4"] * work[
        "Phi_consume_low"
    ]
    h2o2_source_total = work[["local_H2O2_s1_raw", "local_H2O2_s2_raw", "local_H2O2_s3_raw"]].sum(axis=1)
    h2o2_net = np.maximum(h2o2_source_total - work["local_H2O2_s4_consumption"], 0.0)
    h2o2_scale = np.where(h2o2_source_total > 0.0, h2o2_net / h2o2_source_total, 0.0)
    work["local_H2O2_s0"] = 0.0
    work["local_H2O2_s1"] = work["local_H2O2_s1_raw"] * h2o2_scale
    work["local_H2O2_s2"] = work["local_H2O2_s2_raw"] * h2o2_scale
    work["local_H2O2_s3"] = work["local_H2O2_s3_raw"] * h2o2_scale
    work["local_H2O2_s4"] = 0.0
    _sum_state_components(work, "local_H2O2")


def ki_net_oxidation_head(
    work: pd.DataFrame,
    weight: pd.Series,
    p: dict[str, pd.Series],
    config: ObservableHeadConfig | None = None,
) -> None:
    """KI/I3 head as a nonnegative net-oxidation proxy."""

    cfg = config or ObservableHeadConfig()
    net_oxidation = (
        cfg.ki_oh_weight * work["Phi_OH_low"]
        + cfg.ki_h2o2_weight * work["Phi_H2O2_low"]
        - cfg.ki_red_weight * work["Phi_red_low"]
    )
    positive_net_oxidation = np.maximum(net_oxidation, 0.0)
    work["local_KI_s0"] = 0.0
    work["local_KI_s1"] = weight * cfg.ki_s1_weight * p["s1"] * positive_net_oxidation
    work["local_KI_s2"] = weight * cfg.ki_s2_weight * p["s2"] * positive_net_oxidation
    work["local_KI_s3"] = weight * cfg.ki_s3_weight * p["s3"] * positive_net_oxidation
    work["local_KI_s4"] = 0.0
    _sum_state_components(work, "local_KI")


def weighted_failure_risk_mean(
    table: pd.DataFrame,
    weight: pd.Series,
    config: ObservableHeadConfig | None = None,
) -> float:
    """Population-weighted mean failure risk."""

    cfg = config or ObservableHeadConfig()
    risk = table["failure_risk"] if "failure_risk" in table else np.zeros(len(table))
    return float(np.average(risk, weights=np.maximum(weight, cfg.eps)))


def state_contribution_table(
    work: pd.DataFrame,
    weight: pd.Series,
    config: ObservableHeadConfig | None = None,
) -> pd.DataFrame:
    """Return state-wise population and observable-head contributions."""

    cfg = config or ObservableHeadConfig()
    rows = []
    for state_name, state_col, state_suffix in zip(STATE_NAMES, STATE_COLUMNS, STATE_SUFFIXES):
        state_weight = weight * work[state_col]
        row = {
            "state": state_name,
            "population_contribution": float(state_weight.sum()),
        }
        for obs, local_col in LOCAL_PREFIX_BY_OBSERVABLE.items():
            component_col = f"{local_col}_{state_suffix}"
            local = work[component_col]
            total = float(local.sum())
            observable_total = float(work[local_col].sum())
            row[f"{obs}_contribution_proxy"] = total
            row[f"{obs}_fraction_proxy"] = total / observable_total if observable_total > 0 else 0.0
        if state_name == "s4_over_hot_consuming":
            row["H2O2_consumption_proxy"] = float(work["local_H2O2_s4_consumption"].sum())
            row["KI_reduction_proxy"] = float(
                (weight * work[state_col] * np.maximum(cfg.ki_red_weight * work["Phi_red_low"], 0.0)).sum()
            )
        else:
            row["H2O2_consumption_proxy"] = 0.0
            row["KI_reduction_proxy"] = 0.0
        rows.append(row)
    return pd.DataFrame(rows)


def _sum_state_components(work: pd.DataFrame, local_prefix: str) -> None:
    component_cols = [f"{local_prefix}_{suffix}" for suffix in STATE_SUFFIXES]
    work[local_prefix] = work[component_cols].sum(axis=1)


__all__ = [
    "LOCAL_PREFIX_BY_OBSERVABLE",
    "ObservableHeadConfig",
    "STATE_COLUMNS",
    "STATE_NAMES",
    "STATE_SUFFIXES",
    "compute_population_weight",
    "h2o2_head",
    "integrate_observable_heads",
    "integrate_observables",
    "ki_net_oxidation_head",
    "oh_ta_batch_head",
    "sl_head",
    "state_contribution_table",
    "state_probabilities",
    "weighted_failure_risk_mean",
]

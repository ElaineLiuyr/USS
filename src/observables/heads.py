"""Observable heads for virtual LABP smoke tests."""

from __future__ import annotations

import numpy as np
import pandas as pd


STATE_COLUMNS = [
    "pi_phys_s0_low_activity",
    "pi_phys_s1_interfacial_ros",
    "pi_phys_s2_radical_producing",
    "pi_phys_s3_sl_active",
    "pi_phys_s4_over_hot_consuming",
]


def integrate_observables(table: pd.DataFrame) -> tuple[dict[str, float], pd.DataFrame]:
    """Integrate SL/OH/H2O2/KI proxies and state contributions."""

    work = table.copy()
    weight = work["n_density_m3_m"] * work["dR_m"] * work["space_weight"]
    risk_damping = 1.0 - 0.5 * np.clip(work.get("failure_risk", 0.0), 0.0, 1.0)
    weight = weight * risk_damping

    p_s0 = work["pi_phys_s0_low_activity"]
    p_s1 = work["pi_phys_s1_interfacial_ros"]
    p_s2 = work["pi_phys_s2_radical_producing"]
    p_s3 = work["pi_phys_s3_sl_active"]
    p_s4 = work["pi_phys_s4_over_hot_consuming"]

    work["local_SL_s0"] = 0.0
    work["local_SL_s1"] = 0.0
    work["local_SL_s2"] = 0.0
    work["local_SL_s3"] = weight * p_s3 * work["Phi_SL_low"]
    work["local_SL_s4"] = weight * 0.65 * p_s4 * work["Phi_SL_low"]
    work["local_SL"] = work[["local_SL_s0", "local_SL_s1", "local_SL_s2", "local_SL_s3", "local_SL_s4"]].sum(axis=1)

    work["local_OH_s0"] = 0.0
    work["local_OH_s1"] = weight * 0.65 * p_s1 * work["Phi_OH_low"]
    work["local_OH_s2"] = weight * p_s2 * work["Phi_OH_low"]
    work["local_OH_s3"] = weight * 0.25 * p_s3 * work["Phi_OH_low"]
    work["local_OH_s4"] = 0.0
    work["local_OH"] = work[["local_OH_s0", "local_OH_s1", "local_OH_s2", "local_OH_s3", "local_OH_s4"]].sum(axis=1)

    h2o2_source = work["Phi_H2O2_low"] + 0.15 * work["Phi_H2O2_recomb_low"]
    work["local_H2O2_s0_raw"] = 0.0
    work["local_H2O2_s1_raw"] = weight * p_s1 * h2o2_source
    work["local_H2O2_s2_raw"] = weight * p_s2 * h2o2_source
    work["local_H2O2_s3_raw"] = weight * 0.25 * p_s3 * h2o2_source
    work["local_H2O2_s4_consumption"] = weight * 0.25 * p_s4 * work["Phi_consume_low"]
    h2o2_source_total = work[["local_H2O2_s1_raw", "local_H2O2_s2_raw", "local_H2O2_s3_raw"]].sum(axis=1)
    h2o2_net = np.maximum(h2o2_source_total - work["local_H2O2_s4_consumption"], 0.0)
    h2o2_scale = np.where(h2o2_source_total > 0.0, h2o2_net / h2o2_source_total, 0.0)
    work["local_H2O2_s0"] = 0.0
    work["local_H2O2_s1"] = work["local_H2O2_s1_raw"] * h2o2_scale
    work["local_H2O2_s2"] = work["local_H2O2_s2_raw"] * h2o2_scale
    work["local_H2O2_s3"] = work["local_H2O2_s3_raw"] * h2o2_scale
    work["local_H2O2_s4"] = 0.0
    work["local_H2O2"] = work[["local_H2O2_s0", "local_H2O2_s1", "local_H2O2_s2", "local_H2O2_s3", "local_H2O2_s4"]].sum(axis=1)

    net_oxidation = work["Phi_OH_low"] + work["Phi_H2O2_low"] - 0.35 * work["Phi_red_low"]
    positive_net_oxidation = np.maximum(net_oxidation, 0.0)
    work["local_KI_s0"] = 0.0
    work["local_KI_s1"] = weight * p_s1 * positive_net_oxidation
    work["local_KI_s2"] = weight * p_s2 * positive_net_oxidation
    work["local_KI_s3"] = weight * 0.20 * p_s3 * positive_net_oxidation
    work["local_KI_s4"] = 0.0
    work["local_KI"] = work[["local_KI_s0", "local_KI_s1", "local_KI_s2", "local_KI_s3", "local_KI_s4"]].sum(axis=1)

    observables = {
        "Y_SL": float(work["local_SL"].sum()),
        "Y_OH": float(work["local_OH"].sum()),
        "Y_H2O2": float(work["local_H2O2"].sum()),
        "Y_KI": float(work["local_KI"].sum()),
        "failure_risk_weighted_mean": float(np.average(work.get("failure_risk", np.zeros(len(work))), weights=np.maximum(weight, 1.0e-300))),
        "active_population_integral": float(weight.sum()),
    }

    rows = []
    state_names = ["s0_low_activity", "s1_interfacial_ros", "s2_radical_producing", "s3_sl_active", "s4_over_hot_consuming"]
    state_suffixes = ["s0", "s1", "s2", "s3", "s4"]
    for state_name, state_col, state_suffix in zip(state_names, STATE_COLUMNS, state_suffixes):
        state_weight = weight * work[state_col]
        row = {
            "state": state_name,
            "population_contribution": float(state_weight.sum()),
        }
        for obs, local_col in [
            ("SL", "local_SL"),
            ("OH", "local_OH"),
            ("H2O2", "local_H2O2"),
            ("KI", "local_KI"),
        ]:
            component_col = f"{local_col}_{state_suffix}"
            local = work[component_col]
            total = float(local.sum())
            observable_total = float(work[local_col].sum())
            row[f"{obs}_contribution_proxy"] = total
            row[f"{obs}_fraction_proxy"] = total / observable_total if observable_total > 0 else 0.0
        if state_name == "s4_over_hot_consuming":
            row["H2O2_consumption_proxy"] = float(work["local_H2O2_s4_consumption"].sum())
            row["KI_reduction_proxy"] = float((weight * p_s4 * np.maximum(0.35 * work["Phi_red_low"], 0.0)).sum())
        else:
            row["H2O2_consumption_proxy"] = 0.0
            row["KI_reduction_proxy"] = 0.0
        rows.append(row)
    return observables, pd.DataFrame(rows)

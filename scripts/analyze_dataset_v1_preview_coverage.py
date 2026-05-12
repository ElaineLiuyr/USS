"""Analyze state and feature coverage for the dataset_v1 5k preview."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.models.state_prior import STATE_NAMES, state_scores_from_features


STATE_LABELS = {
    "s0_low_activity": "s0 low",
    "s1_interfacial_ros": "s1 interface",
    "s2_radical_producing": "s2 radical",
    "s3_sl_active": "s3 SL",
    "s4_over_hot_consuming": "s4 over-hot",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        default="data/single_bubble/dataset_v1_low_fidelity_preview_5k.csv",
    )
    parser.add_argument(
        "--outdir",
        default="results/single_bubble/dataset_v1_preview_coverage",
    )
    parser.add_argument(
        "--figure",
        default="figures/draft/dataset_v1_preview_coverage.png",
    )
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    Path(args.figure).parent.mkdir(parents=True, exist_ok=True)

    frame = pd.read_csv(args.input)
    valid = frame[~frame["failure_flag"].astype(bool)].copy()
    prob_cols = [f"pi_phys_{state}" for state in STATE_NAMES]

    _write_overall_summary(frame, valid, prob_cols, outdir)
    _write_state_counts(valid, outdir)
    _write_feature_quantiles(valid, outdir)
    _write_probability_coverage(valid, prob_cols, outdir)
    _write_candidate_tables(valid, prob_cols, outdir)
    _write_state_score_diagnostics(valid, outdir)
    _write_bin_coverage(valid, outdir)
    _plot_coverage(valid, args.figure)


def _write_overall_summary(
    frame: pd.DataFrame,
    valid: pd.DataFrame,
    prob_cols: list[str],
    outdir: Path,
) -> None:
    rows = [
        {"metric": "rows", "value": len(frame)},
        {"metric": "valid_rows", "value": len(valid)},
        {"metric": "failure_rows", "value": int(frame["failure_flag"].astype(bool).sum())},
        {
            "metric": "failure_fraction",
            "value": float(frame["failure_flag"].astype(bool).mean()),
        },
        {"metric": "Tmax_K_max", "value": float(valid["Tmax_K"].max())},
        {"metric": "Tmax_K_p99", "value": float(valid["Tmax_K"].quantile(0.99))},
        {"metric": "Rmax_over_R0_max", "value": float(valid["Rmax_over_R0"].max())},
        {
            "metric": "s4_probability_max",
            "value": float(valid["pi_phys_s4_over_hot_consuming"].max()),
        },
        {
            "metric": "s2_probability_max",
            "value": float(valid["pi_phys_s2_radical_producing"].max()),
        },
    ]
    for state, col in zip(STATE_NAMES, prob_cols):
        rows.append({"metric": f"{state}_probability_mean", "value": float(valid[col].mean())})
    pd.DataFrame(rows).to_csv(outdir / "overall_summary.csv", index=False)


def _write_state_counts(valid: pd.DataFrame, outdir: Path) -> None:
    state_col = "pi_phys_dominant_state"
    counts = valid[state_col].value_counts().rename_axis("state").reset_index(name="count")
    counts["fraction"] = counts["count"] / len(valid)
    counts.to_csv(outdir / "dominant_state_counts.csv", index=False)

    stratum_counts = (
        valid.groupby(["stratum", state_col])
        .size()
        .rename("count")
        .reset_index()
        .sort_values(["stratum", state_col])
    )
    stratum_counts["stratum_total"] = stratum_counts.groupby("stratum")["count"].transform("sum")
    stratum_counts["fraction_within_stratum"] = stratum_counts["count"] / stratum_counts["stratum_total"]
    stratum_counts.to_csv(outdir / "dominant_state_by_stratum.csv", index=False)


def _write_feature_quantiles(valid: pd.DataFrame, outdir: Path) -> None:
    features = [
        "frequency_Hz",
        "pressure_amplitude_Pa",
        "R0_m",
        "Rmax_over_R0",
        "Tmax_K",
        "collapse_severity",
        "E_abs_proxy_J",
        "Phi_OH_low",
        "Phi_H2O2_low",
        "Phi_SL_low",
        "Phi_interface_low",
        "Phi_red_low",
        "Phi_consume_low",
    ]
    quantiles = [0.0, 0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99, 1.0]
    records = []
    for state in STATE_NAMES:
        subset = valid[valid["pi_phys_dominant_state"] == state]
        if subset.empty:
            records.append({"state": state, "feature": "_count", "quantile": 0.0, "value": 0.0})
            continue
        for feature in features:
            values = subset[feature].replace([np.inf, -np.inf], np.nan).dropna()
            for q in quantiles:
                records.append(
                    {
                        "state": state,
                        "feature": feature,
                        "quantile": q,
                        "value": float(values.quantile(q)) if len(values) else np.nan,
                    }
                )
    pd.DataFrame(records).to_csv(outdir / "state_feature_quantiles.csv", index=False)


def _write_probability_coverage(
    valid: pd.DataFrame,
    prob_cols: list[str],
    outdir: Path,
) -> None:
    records = []
    thresholds = [0.01, 0.05, 0.1, 0.2, 0.3, 0.5]
    for state, col in zip(STATE_NAMES, prob_cols):
        values = valid[col]
        for threshold in thresholds:
            count = int((values >= threshold).sum())
            records.append(
                {
                    "state": state,
                    "probability_threshold": threshold,
                    "count": count,
                    "fraction": count / len(valid),
                }
            )
    pd.DataFrame(records).to_csv(outdir / "soft_probability_coverage.csv", index=False)


def _write_candidate_tables(
    valid: pd.DataFrame,
    prob_cols: list[str],
    outdir: Path,
) -> None:
    top_cols = [
        "sample_id",
        "stratum",
        "split",
        "frequency_Hz",
        "pressure_amplitude_Pa",
        "R0_m",
        "Rmax_over_R0",
        "Tmax_K",
        "Phi_OH_low",
        "Phi_H2O2_low",
        "Phi_SL_low",
        "Phi_red_low",
        "Phi_consume_low",
        "pi_phys_dominant_state",
        "pi_phys_s2_radical_producing",
        "pi_phys_s3_sl_active",
        "pi_phys_s4_over_hot_consuming",
    ]
    valid.sort_values("pi_phys_s2_radical_producing", ascending=False)[top_cols].head(50).to_csv(
        outdir / "top_s2_probability_rows.csv", index=False
    )
    valid.sort_values("pi_phys_s4_over_hot_consuming", ascending=False)[top_cols].head(50).to_csv(
        outdir / "top_s4_probability_rows.csv", index=False
    )

    candidate_rules = [
        ("Tmax_ge_4500K", valid["Tmax_K"] >= 4500.0),
        ("Tmax_ge_5000K", valid["Tmax_K"] >= 5000.0),
        ("Tmax_ge_5500K", valid["Tmax_K"] >= 5500.0),
        ("s2_prob_ge_0p10", valid["pi_phys_s2_radical_producing"] >= 0.10),
        ("s2_prob_ge_0p20", valid["pi_phys_s2_radical_producing"] >= 0.20),
        ("s4_prob_ge_0p01", valid["pi_phys_s4_over_hot_consuming"] >= 0.01),
        ("s4_prob_ge_0p05", valid["pi_phys_s4_over_hot_consuming"] >= 0.05),
    ]
    rows = []
    for name, mask in candidate_rules:
        subset = valid[mask]
        rows.append(
            {
                "candidate_rule": name,
                "count": len(subset),
                "fraction": len(subset) / len(valid),
                "Tmax_K_min": float(subset["Tmax_K"].min()) if len(subset) else np.nan,
                "Tmax_K_max": float(subset["Tmax_K"].max()) if len(subset) else np.nan,
                "pressure_Pa_min": float(subset["pressure_amplitude_Pa"].min()) if len(subset) else np.nan,
                "pressure_Pa_max": float(subset["pressure_amplitude_Pa"].max()) if len(subset) else np.nan,
                "R0_m_min": float(subset["R0_m"].min()) if len(subset) else np.nan,
                "R0_m_max": float(subset["R0_m"].max()) if len(subset) else np.nan,
            }
        )
    pd.DataFrame(rows).to_csv(outdir / "candidate_region_counts.csv", index=False)


def _write_state_score_diagnostics(valid: pd.DataFrame, outdir: Path) -> None:
    scores = state_scores_from_features(valid)
    score_frame = valid[
        [
            "sample_id",
            "stratum",
            "frequency_Hz",
            "pressure_amplitude_Pa",
            "R0_m",
            "Tmax_K",
            "Rmax_over_R0",
            "Phi_OH_low",
            "Phi_H2O2_low",
            "Phi_SL_low",
            "Phi_red_low",
            "pi_phys_dominant_state",
        ]
    ].copy()
    for idx, state in enumerate(STATE_NAMES):
        score_frame[f"score_{state}"] = scores[:, idx]
    score_frame["s2_minus_s3_score"] = (
        score_frame["score_s2_radical_producing"] - score_frame["score_s3_sl_active"]
    )
    score_frame["s4_minus_s3_score"] = (
        score_frame["score_s4_over_hot_consuming"] - score_frame["score_s3_sl_active"]
    )
    score_frame.sort_values("score_s2_radical_producing", ascending=False).head(200).to_csv(
        outdir / "top_s2_score_diagnostics.csv", index=False
    )
    score_frame.sort_values("score_s4_over_hot_consuming", ascending=False).head(200).to_csv(
        outdir / "top_s4_score_diagnostics.csv", index=False
    )


def _write_bin_coverage(valid: pd.DataFrame, outdir: Path) -> None:
    state_col = "pi_phys_dominant_state"
    binned = valid.copy()
    binned["frequency_bin"] = pd.cut(
        binned["frequency_Hz"],
        bins=[0.0, 5.0e4, 2.0e5, 7.5e5, 1.5e6, np.inf],
        labels=["<=50k", "50k-200k", "200k-750k", "750k-1.5M", ">1.5M"],
        include_lowest=True,
    )
    binned["pressure_bin"] = pd.cut(
        binned["pressure_amplitude_Pa"],
        bins=[0.0, 1.5e5, 3.5e5, 6.5e5, np.inf],
        labels=["<=0.15MPa", "0.15-0.35MPa", "0.35-0.65MPa", ">0.65MPa"],
        include_lowest=True,
    )
    binned["radius_bin_um"] = pd.cut(
        binned["R0_m"] * 1.0e6,
        bins=[0.0, 0.1, 0.5, 2.0, 10.0, 30.0, np.inf],
        labels=["<=0.1", "0.1-0.5", "0.5-2", "2-10", "10-30", ">30"],
        include_lowest=True,
    )
    for key in ["frequency_bin", "pressure_bin", "radius_bin_um"]:
        counts = (
            binned.groupby([key, state_col], observed=False)
            .size()
            .rename("count")
            .reset_index()
        )
        totals = binned.groupby(key, observed=False).size().rename("bin_total").reset_index()
        counts = counts.merge(totals, on=key, how="left")
        counts["fraction_within_bin"] = counts["count"] / counts["bin_total"]
        counts.to_csv(outdir / f"dominant_state_by_{key}.csv", index=False)


def _plot_coverage(valid: pd.DataFrame, figure_path: str) -> None:
    colors = {
        "s0_low_activity": "#8c8c8c",
        "s1_interfacial_ros": "#1f77b4",
        "s2_radical_producing": "#2ca02c",
        "s3_sl_active": "#d62728",
        "s4_over_hot_consuming": "#9467bd",
    }
    fig, axes = plt.subplots(2, 2, figsize=(12, 9), constrained_layout=True)

    counts = valid["pi_phys_dominant_state"].value_counts().reindex(STATE_NAMES, fill_value=0)
    axes[0, 0].bar(
        [STATE_LABELS[state] for state in STATE_NAMES],
        counts.values,
        color=[colors[state] for state in STATE_NAMES],
    )
    axes[0, 0].set_ylabel("count")
    axes[0, 0].set_title("Dominant state counts")
    axes[0, 0].tick_params(axis="x", rotation=25)

    for state in STATE_NAMES:
        subset = valid[valid["pi_phys_dominant_state"] == state]
        if subset.empty:
            continue
        axes[0, 1].scatter(
            subset["R0_m"] * 1.0e6,
            subset["pressure_amplitude_Pa"] / 1.0e6,
            s=8,
            alpha=0.55,
            c=colors[state],
            label=STATE_LABELS[state],
            linewidths=0,
        )
    axes[0, 1].set_xscale("log")
    axes[0, 1].set_xlabel("R0 (um)")
    axes[0, 1].set_ylabel("Pa (MPa)")
    axes[0, 1].set_title("R0-Pa coverage by dominant state")
    axes[0, 1].legend(fontsize=8)

    scatter = axes[1, 0].scatter(
        valid["Tmax_K"],
        valid["pi_phys_s4_over_hot_consuming"],
        c=valid["pressure_amplitude_Pa"] / 1.0e6,
        cmap="viridis",
        s=10,
        alpha=0.6,
        linewidths=0,
    )
    axes[1, 0].axvline(5500.0, color="black", linestyle="--", linewidth=1)
    axes[1, 0].set_xlabel("Tmax (K)")
    axes[1, 0].set_ylabel("p(s4)")
    axes[1, 0].set_title("s4 gate coverage")
    cbar = fig.colorbar(scatter, ax=axes[1, 0])
    cbar.set_label("Pa (MPa)")

    axes[1, 1].scatter(
        valid["pi_phys_s2_radical_producing"],
        valid["pi_phys_s3_sl_active"],
        s=10,
        alpha=0.45,
        color="#4c78a8",
        linewidths=0,
    )
    axes[1, 1].plot([0.0, 1.0], [0.0, 1.0], color="black", linestyle="--", linewidth=1)
    axes[1, 1].set_xlabel("p(s2 radical)")
    axes[1, 1].set_ylabel("p(s3 SL)")
    axes[1, 1].set_title("s2 vs s3 soft-probability competition")

    fig.savefig(figure_path, dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    main()

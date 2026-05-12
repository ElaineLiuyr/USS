"""Analyze the formal cavitation-threshold constraint."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]
OBS_LABELS = ["SL", "OH", "H2O2", "KI"]
PAIR_KEYS = ["world_id", "condition_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--threshold-dir", default="data/virtual_worlds/population_prior_v1_threshold")
    parser.add_argument("--no-threshold-dir", default="data/virtual_worlds/population_prior_v1_2k")
    parser.add_argument("--outdir", default="results/ablations/threshold_constraint")
    parser.add_argument("--figure", default="figures/draft/threshold_constraint_diagnostic_v1.png")
    args = parser.parse_args()

    threshold = load_dataset(ROOT / args.threshold_dir)
    no_threshold = load_dataset(ROOT / args.no_threshold_dir)
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    figure_path = ROOT / args.figure
    figure_path.parent.mkdir(parents=True, exist_ok=True)

    floors = observable_floors([threshold["macro"], no_threshold["macro"]])
    paired = pair_macro(threshold["macro"], no_threshold["macro"])
    paired_metrics = paired_macro_metrics(paired, floors)
    shifts = observable_shift_by_subset(paired, floors)
    activation = activation_by_pressure(threshold["macro"])
    threshold_quantiles = threshold_quantiles_table(threshold["macro"])
    corr = correlation_metrics(paired, floors)
    state_metrics = state_fraction_metrics(threshold["states"], no_threshold["states"])
    radius_metrics = radius_fraction_metrics(threshold["radius"], no_threshold["radius"])
    state_shift = state_fraction_shift(threshold["states"], no_threshold["states"])
    trend = pressure_trend_metrics(threshold["macro"], no_threshold["macro"], floors)

    paired_metrics.to_csv(outdir / "paired_macro_metrics.csv", index=False)
    shifts.to_csv(outdir / "observable_shift_by_subset.csv", index=False)
    activation.to_csv(outdir / "threshold_activation_by_pressure.csv", index=False)
    threshold_quantiles.to_csv(outdir / "threshold_quantiles.csv", index=False)
    corr.to_csv(outdir / "correlation_metrics.csv", index=False)
    state_metrics.to_csv(outdir / "state_fraction_metrics.csv", index=False)
    radius_metrics.to_csv(outdir / "radius_fraction_metrics.csv", index=False)
    state_shift.to_csv(outdir / "state_fraction_shift.csv", index=False)
    trend.to_csv(outdir / "pressure_trend_metrics.csv", index=False)
    plot_threshold_diagnostic(paired, activation, shifts, state_shift, floors, figure_path)

    summary = summary_markdown(
        paired_metrics,
        shifts,
        activation,
        threshold_quantiles,
        corr,
        state_metrics,
        radius_metrics,
        state_shift,
        trend,
        figure_path,
    )
    (outdir / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)
    print(f"Wrote {outdir}")


def load_dataset(path: Path) -> dict[str, pd.DataFrame]:
    return {
        "macro": pd.read_csv(path / "macro_observables.csv"),
        "states": pd.read_csv(path / "latent_state_decomposition.csv"),
        "radius": pd.read_csv(path / "radius_state_decomposition.csv"),
    }


def pair_macro(threshold: pd.DataFrame, no_threshold: pd.DataFrame) -> pd.DataFrame:
    merged = threshold.merge(no_threshold, on=PAIR_KEYS, suffixes=("_threshold", "_no_threshold"))
    if len(merged) != len(threshold) or len(merged) != len(no_threshold):
        raise RuntimeError(
            f"Pairing mismatch: threshold={len(threshold)} "
            f"no_threshold={len(no_threshold)} paired={len(merged)}"
        )
    merged["threshold_active"] = (
        merged["cavitation_threshold_strong_suppressed_fraction"].to_numpy(dtype=float) > 0.01
    )
    return merged


def paired_macro_metrics(paired: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    row = {
        "paired_rows": int(len(paired)),
        "threshold_active_rows": int(paired["threshold_active"].sum()),
        "threshold_active_fraction": float(paired["threshold_active"].mean()),
        "median_below_threshold_fraction": float(
            paired["cavitation_threshold_below_fraction_weighted"].median()
        ),
        "median_gate_weighted_mean": float(paired["cavitation_threshold_gate_weighted_mean"].median()),
        "median_strong_suppressed_fraction": float(
            paired["cavitation_threshold_strong_suppressed_fraction"].median()
        ),
        "p90_strong_suppressed_fraction": float(
            paired["cavitation_threshold_strong_suppressed_fraction"].quantile(0.9)
        ),
        "median_threshold_ratio": float(paired["cavitation_threshold_ratio_weighted_median"].median()),
    }
    active = paired["threshold_active"].to_numpy(dtype=bool)
    for obs in OBSERVABLES:
        diff = log_diff_threshold_minus_no_threshold(paired, obs, floors[obs])
        row[f"{obs}_median_log10_shift"] = float(np.median(diff))
        row[f"{obs}_p10_log10_shift"] = float(np.quantile(diff, 0.1))
        row[f"{obs}_paired_log10_mae"] = float(np.mean(np.abs(diff)))
        row[f"{obs}_active_median_log10_shift"] = float(np.median(diff[active])) if active.any() else np.nan
        row[f"{obs}_active_p10_log10_shift"] = float(np.quantile(diff[active], 0.1)) if active.any() else np.nan
    return pd.DataFrame([row])


def observable_shift_by_subset(paired: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    suppressed = paired["cavitation_threshold_strong_suppressed_fraction"].to_numpy(dtype=float)
    top10 = suppressed >= paired["cavitation_threshold_strong_suppressed_fraction"].quantile(0.9)
    masks = {
        "all": np.ones(len(paired), dtype=bool),
        "threshold_active": paired["threshold_active"].to_numpy(dtype=bool),
        "low_pressure": paired["pressure_Pa"].to_numpy(dtype=float) <= 200_000.0,
        "low_pressure_threshold_active": (paired["pressure_Pa"].to_numpy(dtype=float) <= 200_000.0)
        & paired["threshold_active"].to_numpy(dtype=bool),
        "top10_suppressed": top10,
    }
    rows = []
    for subset, mask in masks.items():
        for obs, label in zip(OBSERVABLES, OBS_LABELS):
            diff = log_diff_threshold_minus_no_threshold(paired, obs, floors[obs])
            selected = diff[mask]
            rows.append(
                {
                    "subset": subset,
                    "observable": obs,
                    "observable_label": label,
                    "rows": int(mask.sum()),
                    "median_log10_shift": float(np.median(selected)) if len(selected) else np.nan,
                    "p10_log10_shift": float(np.quantile(selected, 0.1)) if len(selected) else np.nan,
                    "mean_abs_log10_shift": float(np.mean(np.abs(selected))) if len(selected) else np.nan,
                }
            )
    return pd.DataFrame(rows)


def activation_by_pressure(macro: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (reactor, pressure), group in macro.groupby(["reactor_type", "pressure_Pa"]):
        suppressed = group["cavitation_threshold_strong_suppressed_fraction"].to_numpy(dtype=float)
        rows.append(
            {
                "reactor_type": reactor,
                "pressure_Pa": float(pressure),
                "rows": int(len(group)),
                "threshold_active_fraction": float((suppressed > 0.01).mean()),
                "median_below_threshold_fraction": float(
                    group["cavitation_threshold_below_fraction_weighted"].median()
                ),
                "median_gate_weighted_mean": float(group["cavitation_threshold_gate_weighted_mean"].median()),
                "median_strong_suppressed_fraction": float(np.median(suppressed)),
                "p90_strong_suppressed_fraction": float(np.quantile(suppressed, 0.9)),
            }
        )
    return pd.DataFrame(rows)


def threshold_quantiles_table(macro: pd.DataFrame) -> pd.DataFrame:
    suppressed = macro["cavitation_threshold_strong_suppressed_fraction"].to_numpy(dtype=float)
    gate = macro["cavitation_threshold_gate_weighted_mean"].to_numpy(dtype=float)
    below = macro["cavitation_threshold_below_fraction_weighted"].to_numpy(dtype=float)
    return pd.DataFrame(
        [
            {
                "rows": int(len(macro)),
                "threshold_active_fraction": float((suppressed > 0.01).mean()),
                "below_fraction_q50": float(np.quantile(below, 0.5)),
                "below_fraction_q90": float(np.quantile(below, 0.9)),
                "gate_q10": float(np.quantile(gate, 0.1)),
                "gate_q50": float(np.quantile(gate, 0.5)),
                "gate_q90": float(np.quantile(gate, 0.9)),
                "suppressed_fraction_q50": float(np.quantile(suppressed, 0.5)),
                "suppressed_fraction_q90": float(np.quantile(suppressed, 0.9)),
                "suppressed_fraction_q99": float(np.quantile(suppressed, 0.99)),
            }
        ]
    )


def correlation_metrics(paired: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    threshold_logs = np.column_stack(
        [np.log10(np.maximum(paired[f"{obs}_threshold"].to_numpy(dtype=float), floors[obs])) for obs in OBSERVABLES]
    )
    no_threshold_logs = np.column_stack(
        [np.log10(np.maximum(paired[f"{obs}_no_threshold"].to_numpy(dtype=float), floors[obs])) for obs in OBSERVABLES]
    )
    diff = safe_corrcoef(threshold_logs) - safe_corrcoef(no_threshold_logs)
    return pd.DataFrame(
        [
            {
                "model": "threshold_vs_no_threshold",
                "corr_frobenius_distance": float(np.linalg.norm(diff)),
                "corr_mean_abs_error": float(np.mean(np.abs(diff))),
            }
        ]
    )


def state_fraction_metrics(threshold: pd.DataFrame, no_threshold: pd.DataFrame) -> pd.DataFrame:
    threshold_p = state_pivot(threshold)
    no_threshold_p = state_pivot(no_threshold)
    common = threshold_p.index.intersection(no_threshold_p.index)
    diff = threshold_p.loc[common].to_numpy(dtype=float) - no_threshold_p.loc[common].to_numpy(dtype=float)
    return pd.DataFrame(
        [
            {
                "paired_worlds": int(len(common)),
                "state_fraction_mae": float(np.mean(np.abs(diff))),
                "state_fraction_rmse": float(np.sqrt(np.mean(diff**2))),
            }
        ]
    )


def radius_fraction_metrics(threshold: pd.DataFrame, no_threshold: pd.DataFrame) -> pd.DataFrame:
    keys = PAIR_KEYS + ["radius_bin", "state"]
    merged = threshold[keys + ["population_fraction"]].merge(
        no_threshold[keys + ["population_fraction"]],
        on=keys,
        suffixes=("_threshold", "_no_threshold"),
    )
    diff = merged["population_fraction_threshold"].to_numpy(dtype=float) - merged[
        "population_fraction_no_threshold"
    ].to_numpy(dtype=float)
    return pd.DataFrame(
        [
            {
                "paired_cells": int(len(merged)),
                "radius_state_fraction_mae": float(np.mean(np.abs(diff))),
                "radius_state_fraction_rmse": float(np.sqrt(np.mean(diff**2))),
            }
        ]
    )


def state_fraction_shift(threshold: pd.DataFrame, no_threshold: pd.DataFrame) -> pd.DataFrame:
    threshold_frac = state_global_fraction(threshold).rename(columns={"fraction": "threshold_fraction"})
    no_threshold_frac = state_global_fraction(no_threshold).rename(columns={"fraction": "no_threshold_fraction"})
    merged = threshold_frac.merge(no_threshold_frac, on="state", how="outer").fillna(0.0)
    merged["fraction_shift"] = merged["threshold_fraction"] - merged["no_threshold_fraction"]
    return merged.sort_values("state")


def state_global_fraction(frame: pd.DataFrame) -> pd.DataFrame:
    grouped = frame.groupby("state", as_index=False)["population_contribution"].sum()
    total = grouped["population_contribution"].sum()
    grouped["fraction"] = grouped["population_contribution"] / total if total > 0 else 0.0
    return grouped[["state", "fraction"]]


def pressure_trend_metrics(threshold: pd.DataFrame, no_threshold: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    rows = []
    for model, frame in [("threshold", threshold), ("no_threshold", no_threshold)]:
        work = frame.copy()
        for obs in OBSERVABLES:
            work[f"log_{obs}"] = np.log10(np.maximum(work[obs].to_numpy(dtype=float), floors[obs]))
        grouped = (
            work.groupby(["reactor_type", "frequency_Hz", "pressure_Pa"])[[f"log_{obs}" for obs in OBSERVABLES]]
            .median()
            .reset_index()
        )
        for obs in OBSERVABLES:
            for (reactor, freq), group in grouped.groupby(["reactor_type", "frequency_Hz"]):
                values = group.set_index("pressure_Pa")[f"log_{obs}"]
                rows.append(
                    {
                        "model": model,
                        "reactor_type": reactor,
                        "frequency_Hz": float(freq),
                        "observable": obs,
                        "log10_increment_120_to_350kPa": float(
                            values.get(350_000.0, np.nan) - values.get(120_000.0, np.nan)
                        ),
                        "log10_increment_120_to_800kPa": float(
                            values.get(800_000.0, np.nan) - values.get(120_000.0, np.nan)
                        ),
                    }
                )
    return pd.DataFrame(rows)


def plot_threshold_diagnostic(
    paired: pd.DataFrame,
    activation: pd.DataFrame,
    shifts: pd.DataFrame,
    state_shift: pd.DataFrame,
    floors: dict[str, float],
    path: Path,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.0), constrained_layout=True)

    ratio = paired["cavitation_threshold_ratio_weighted_median"].to_numpy(dtype=float)
    axes[0, 0].hist(np.log10(np.maximum(ratio, 1.0e-12)), bins=36, color="#476a6f", alpha=0.9)
    axes[0, 0].axvline(0.0, color="black", linestyle="--", linewidth=1)
    axes[0, 0].set_xlabel("log10 Pa_eff / P_th, weighted median")
    axes[0, 0].set_ylabel("worlds")
    axes[0, 0].set_title("A  Threshold diagnostic", loc="left", fontweight="bold")
    axes[0, 0].grid(True, axis="y", alpha=0.25)

    pressure_summary = activation.groupby("pressure_Pa")["median_strong_suppressed_fraction"].median().reset_index()
    axes[0, 1].plot(
        pressure_summary["pressure_Pa"] / 1000.0,
        pressure_summary["median_strong_suppressed_fraction"],
        marker="o",
        color="#b45f4d",
    )
    axes[0, 1].set_xlabel("drive pressure (kPa)")
    axes[0, 1].set_ylabel("median strong-state suppression")
    axes[0, 1].set_ylim(0, 1)
    axes[0, 1].set_title("B  Strong-state suppression", loc="left", fontweight="bold")
    axes[0, 1].grid(True, alpha=0.25)

    active = shifts[shifts["subset"] == "threshold_active"]
    axes[1, 0].bar(active["observable_label"], active["median_log10_shift"], color="#6b8f71")
    axes[1, 0].set_ylabel("threshold minus no-threshold, median log10")
    axes[1, 0].set_title("C  Observable change on active rows", loc="left", fontweight="bold")
    axes[1, 0].grid(True, axis="y", alpha=0.25)

    labels = [label_state(s) for s in state_shift["state"]]
    x = np.arange(len(labels))
    width = 0.38
    axes[1, 1].bar(
        x - width / 2,
        state_shift["no_threshold_fraction"],
        width=width,
        label="no threshold",
        color="#9b6a6c",
    )
    axes[1, 1].bar(
        x + width / 2,
        state_shift["threshold_fraction"],
        width=width,
        label="threshold",
        color="#41658a",
    )
    axes[1, 1].set_xticks(x)
    axes[1, 1].set_xticklabels(labels, rotation=35, ha="right")
    axes[1, 1].set_ylabel("global population fraction")
    axes[1, 1].set_title("D  State-composition shift", loc="left", fontweight="bold")
    axes[1, 1].legend(fontsize=8)
    axes[1, 1].grid(True, axis="y", alpha=0.25)

    fig.savefig(path, dpi=220)
    plt.close(fig)


def observable_floors(frames: list[pd.DataFrame]) -> dict[str, float]:
    floors = {}
    for obs in OBSERVABLES:
        values = np.concatenate([frame[obs].to_numpy(dtype=float) for frame in frames])
        positive = values[values > 0.0]
        floors[obs] = max(float(positive.min()) * 0.1, 1.0e-80) if len(positive) else 1.0e-80
    return floors


def log_diff_threshold_minus_no_threshold(paired: pd.DataFrame, obs: str, floor: float) -> np.ndarray:
    threshold_log = np.log10(np.maximum(paired[f"{obs}_threshold"].to_numpy(dtype=float), floor))
    no_threshold_log = np.log10(np.maximum(paired[f"{obs}_no_threshold"].to_numpy(dtype=float), floor))
    return threshold_log - no_threshold_log


def state_pivot(frame: pd.DataFrame) -> pd.DataFrame:
    pivot = frame.pivot_table(index=PAIR_KEYS, columns="state", values="population_contribution", aggfunc="sum", fill_value=0.0)
    return pivot.div(pivot.sum(axis=1).replace(0.0, np.nan), axis=0).fillna(0.0)


def safe_corrcoef(values: np.ndarray) -> np.ndarray:
    corr = np.eye(values.shape[1], dtype=float)
    for i in range(values.shape[1]):
        for j in range(i + 1, values.shape[1]):
            xi, xj = values[:, i], values[:, j]
            if np.std(xi) <= 1.0e-12 or np.std(xj) <= 1.0e-12:
                c = 0.0
            else:
                c = float(np.corrcoef(xi, xj)[0, 1])
            corr[i, j] = corr[j, i] = c
    return corr


def label_state(state: str) -> str:
    return (
        state.replace("s0_low_activity", "s0 low")
        .replace("s1_interfacial_ros", "s1 interface")
        .replace("s2_radical_producing", "s2 radical")
        .replace("s3_sl_active", "s3 SL")
        .replace("s4_over_hot_consuming", "s4 over-hot")
    )


def summary_markdown(
    paired_metrics: pd.DataFrame,
    shifts: pd.DataFrame,
    activation: pd.DataFrame,
    threshold_quantiles: pd.DataFrame,
    corr: pd.DataFrame,
    state_metrics: pd.DataFrame,
    radius_metrics: pd.DataFrame,
    state_shift: pd.DataFrame,
    trend: pd.DataFrame,
    figure_path: Path,
) -> str:
    active_shift = shifts[shifts["subset"] == "threshold_active"]
    pressure_activation = activation.groupby("pressure_Pa")[
        ["threshold_active_fraction", "median_strong_suppressed_fraction", "median_gate_weighted_mean"]
    ].mean()
    pressure_activation = pressure_activation.reset_index()
    trend_summary = (
        trend.groupby(["model", "observable"])
        .agg(
            median_increment_120_to_350kPa=("log10_increment_120_to_350kPa", "median"),
            median_increment_120_to_800kPa=("log10_increment_120_to_800kPa", "median"),
        )
        .reset_index()
    )
    return "\n".join(
        [
            "# Cavitation Threshold Constraint Diagnostic",
            "",
            "The threshold model applies a Minnaert-radius-aware soft pressure gate to the strong activity states (`s2_radical_producing`, `s3_sl_active`, and `s4_over_hot_consuming`). Below the local threshold, these state probabilities are suppressed and the state probabilities are renormalized before observable integration.",
            "",
            f"- Figure: `{figure_path.relative_to(ROOT)}`",
            "",
            "## Paired Macro Metrics",
            "",
            paired_metrics.to_markdown(index=False),
            "",
            "## Threshold Quantiles",
            "",
            threshold_quantiles.to_markdown(index=False),
            "",
            "## Threshold Activation by Pressure",
            "",
            pressure_activation.to_markdown(index=False),
            "",
            "## Observable Shift on Threshold-Active Rows",
            "",
            active_shift.to_markdown(index=False),
            "",
            "## Correlation Metrics",
            "",
            corr.to_markdown(index=False),
            "",
            "## Latent Fraction Metrics",
            "",
            state_metrics.to_markdown(index=False),
            "",
            radius_metrics.to_markdown(index=False),
            "",
            "## Global State-Fraction Shift",
            "",
            state_shift.to_markdown(index=False),
            "",
            "## Pressure Trend Summary",
            "",
            trend_summary.to_markdown(index=False),
            "",
            "## Interpretation",
            "",
            "- The constraint is most active in worlds where the effective pressure lies below the radius/frequency-dependent threshold.",
            "- Unlike the v1 energy budget, the threshold constraint changes state and radius-state composition because it selectively suppresses strong states before renormalization.",
            "- Observable shifts are reported as threshold minus no-threshold in log10 space; negative values indicate suppression by the threshold gate.",
            "- This is an idealized soft threshold for virtual prior worlds, not a calibrated experimental cavitation threshold for a specific reactor.",
            "",
        ]
    )


if __name__ == "__main__":
    main()

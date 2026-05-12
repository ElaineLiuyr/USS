"""Analyze energy-budget diagnostics and no-energy ablation."""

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
    parser.add_argument("--energy-dir", default="data/virtual_worlds/population_prior_v1_energy_budget")
    parser.add_argument("--no-energy-dir", default="data/virtual_worlds/population_prior_v1_no_energy")
    parser.add_argument("--outdir", default="results/ablations/no_energy")
    parser.add_argument("--figure", default="figures/draft/no_energy_budget_ablation_v1.png")
    args = parser.parse_args()

    energy = load_dataset(ROOT / args.energy_dir)
    no_energy = load_dataset(ROOT / args.no_energy_dir)
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    figure_path = ROOT / args.figure
    figure_path.parent.mkdir(parents=True, exist_ok=True)

    floors = observable_floors([energy["macro"], no_energy["macro"]])
    paired = pair_macro(energy["macro"], no_energy["macro"])
    paired_metrics = paired_macro_metrics(paired, floors)
    capped_shift = observable_shift_by_subset(paired, floors)
    activation = activation_by_pressure(energy["macro"])
    energy_quantiles = energy_budget_quantiles(energy["macro"])
    corr = correlation_metrics(paired, floors)
    state_metrics = state_fraction_metrics(energy["states"], no_energy["states"])
    radius_metrics = radius_fraction_metrics(energy["radius"], no_energy["radius"])
    trend = pressure_trend_metrics(energy["macro"], no_energy["macro"], floors)

    paired_metrics.to_csv(outdir / "paired_macro_metrics.csv", index=False)
    capped_shift.to_csv(outdir / "observable_shift_by_subset.csv", index=False)
    activation.to_csv(outdir / "budget_activation_by_pressure.csv", index=False)
    energy_quantiles.to_csv(outdir / "energy_budget_quantiles.csv", index=False)
    corr.to_csv(outdir / "correlation_metrics.csv", index=False)
    state_metrics.to_csv(outdir / "state_fraction_metrics.csv", index=False)
    radius_metrics.to_csv(outdir / "radius_fraction_metrics.csv", index=False)
    trend.to_csv(outdir / "pressure_trend_metrics.csv", index=False)
    plot_energy_ablation(paired, activation, capped_shift, trend, floors, figure_path)
    summary = summary_markdown(
        paired_metrics,
        capped_shift,
        activation,
        energy_quantiles,
        corr,
        state_metrics,
        radius_metrics,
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


def pair_macro(energy: pd.DataFrame, no_energy: pd.DataFrame) -> pd.DataFrame:
    merged = energy.merge(no_energy, on=PAIR_KEYS, suffixes=("_energy", "_no_energy"))
    if len(merged) != len(energy) or len(merged) != len(no_energy):
        raise RuntimeError(f"Pairing mismatch: energy={len(energy)} no_energy={len(no_energy)} paired={len(merged)}")
    merged["budget_active"] = merged["energy_budget_scale_energy"].to_numpy(dtype=float) < 0.999999
    return merged


def paired_macro_metrics(paired: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    row = {
        "paired_rows": int(len(paired)),
        "budget_active_rows": int(paired["budget_active"].sum()),
        "budget_active_fraction": float(paired["budget_active"].mean()),
        "median_energy_scale": float(paired["energy_budget_scale_energy"].median()),
        "min_energy_scale": float(paired["energy_budget_scale_energy"].min()),
        "median_uncapped_budget_ratio": float(paired["energy_budget_ratio_uncapped_energy"].median()),
        "p90_uncapped_budget_ratio": float(paired["energy_budget_ratio_uncapped_energy"].quantile(0.9)),
        "p99_uncapped_budget_ratio": float(paired["energy_budget_ratio_uncapped_energy"].quantile(0.99)),
        "max_uncapped_budget_ratio": float(paired["energy_budget_ratio_uncapped_energy"].max()),
    }
    for obs in OBSERVABLES:
        diff = log_diff_no_energy_minus_energy(paired, obs, floors[obs])
        row[f"{obs}_median_log10_shift"] = float(np.median(diff))
        row[f"{obs}_p90_log10_shift"] = float(np.quantile(diff, 0.9))
        row[f"{obs}_paired_log10_mae"] = float(np.mean(np.abs(diff)))
        active = paired["budget_active"].to_numpy(dtype=bool)
        row[f"{obs}_active_median_log10_shift"] = float(np.median(diff[active])) if active.any() else 0.0
        row[f"{obs}_active_p90_log10_shift"] = float(np.quantile(diff[active], 0.9)) if active.any() else 0.0
    return pd.DataFrame([row])


def observable_shift_by_subset(paired: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    masks = {
        "all": np.ones(len(paired), dtype=bool),
        "budget_active": paired["budget_active"].to_numpy(dtype=bool),
        "high_pressure": paired["pressure_Pa"].to_numpy(dtype=float) >= 650_000.0,
        "high_pressure_budget_active": (paired["pressure_Pa"].to_numpy(dtype=float) >= 650_000.0)
        & paired["budget_active"].to_numpy(dtype=bool),
        "top10_budget_ratio": paired["energy_budget_ratio_uncapped_energy"].to_numpy(dtype=float)
        >= paired["energy_budget_ratio_uncapped_energy"].quantile(0.9),
    }
    rows = []
    for subset, mask in masks.items():
        for obs, label in zip(OBSERVABLES, OBS_LABELS):
            diff = log_diff_no_energy_minus_energy(paired, obs, floors[obs])
            selected = diff[mask]
            rows.append(
                {
                    "subset": subset,
                    "observable": obs,
                    "observable_label": label,
                    "rows": int(mask.sum()),
                    "median_log10_shift": float(np.median(selected)) if len(selected) else np.nan,
                    "p90_log10_shift": float(np.quantile(selected, 0.9)) if len(selected) else np.nan,
                    "mean_abs_log10_shift": float(np.mean(np.abs(selected))) if len(selected) else np.nan,
                }
            )
    return pd.DataFrame(rows)


def activation_by_pressure(macro: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (reactor, pressure), group in macro.groupby(["reactor_type", "pressure_Pa"]):
        active = group["energy_budget_scale"].to_numpy(dtype=float) < 0.999999
        rows.append(
            {
                "reactor_type": reactor,
                "pressure_Pa": float(pressure),
                "rows": int(len(group)),
                "budget_active_fraction": float(active.mean()),
                "median_budget_scale": float(group["energy_budget_scale"].median()),
                "p10_budget_scale": float(group["energy_budget_scale"].quantile(0.1)),
                "median_uncapped_budget_ratio": float(group["energy_budget_ratio_uncapped"].median()),
                "p90_uncapped_budget_ratio": float(group["energy_budget_ratio_uncapped"].quantile(0.9)),
            }
        )
    return pd.DataFrame(rows)


def energy_budget_quantiles(macro: pd.DataFrame) -> pd.DataFrame:
    values = macro["energy_budget_ratio_uncapped"].to_numpy(dtype=float)
    scale = macro["energy_budget_scale"].to_numpy(dtype=float)
    return pd.DataFrame(
        [
            {
                "rows": int(len(macro)),
                "budget_active_fraction": float((scale < 0.999999).mean()),
                "ratio_q50": float(np.quantile(values, 0.5)),
                "ratio_q75": float(np.quantile(values, 0.75)),
                "ratio_q90": float(np.quantile(values, 0.9)),
                "ratio_q95": float(np.quantile(values, 0.95)),
                "ratio_q99": float(np.quantile(values, 0.99)),
                "ratio_max": float(np.max(values)),
                "scale_q01": float(np.quantile(scale, 0.01)),
                "scale_q05": float(np.quantile(scale, 0.05)),
                "scale_q10": float(np.quantile(scale, 0.10)),
                "scale_min": float(np.min(scale)),
            }
        ]
    )


def correlation_metrics(paired: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    energy_logs = np.column_stack(
        [np.log10(np.maximum(paired[f"{obs}_energy"].to_numpy(dtype=float), floors[obs])) for obs in OBSERVABLES]
    )
    no_logs = np.column_stack(
        [np.log10(np.maximum(paired[f"{obs}_no_energy"].to_numpy(dtype=float), floors[obs])) for obs in OBSERVABLES]
    )
    diff = safe_corrcoef(no_logs) - safe_corrcoef(energy_logs)
    return pd.DataFrame(
        [
            {
                "model": "no_energy_vs_energy_budget",
                "corr_frobenius_distance": float(np.linalg.norm(diff)),
                "corr_mean_abs_error": float(np.mean(np.abs(diff))),
            }
        ]
    )


def state_fraction_metrics(energy: pd.DataFrame, no_energy: pd.DataFrame) -> pd.DataFrame:
    energy_p = state_pivot(energy)
    no_p = state_pivot(no_energy)
    common = energy_p.index.intersection(no_p.index)
    diff = no_p.loc[common].to_numpy(dtype=float) - energy_p.loc[common].to_numpy(dtype=float)
    return pd.DataFrame(
        [
            {
                "paired_worlds": int(len(common)),
                "state_fraction_mae": float(np.mean(np.abs(diff))),
                "state_fraction_rmse": float(np.sqrt(np.mean(diff**2))),
            }
        ]
    )


def radius_fraction_metrics(energy: pd.DataFrame, no_energy: pd.DataFrame) -> pd.DataFrame:
    keys = ["world_id", "radius_bin", "state"]
    merged = energy[keys + ["population_fraction"]].merge(
        no_energy[keys + ["population_fraction"]],
        on=keys,
        suffixes=("_energy", "_no_energy"),
    )
    diff = merged["population_fraction_no_energy"].to_numpy(dtype=float) - merged["population_fraction_energy"].to_numpy(dtype=float)
    return pd.DataFrame(
        [
            {
                "paired_cells": int(len(merged)),
                "radius_state_fraction_mae": float(np.mean(np.abs(diff))),
                "radius_state_fraction_rmse": float(np.sqrt(np.mean(diff**2))),
            }
        ]
    )


def pressure_trend_metrics(energy: pd.DataFrame, no_energy: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    rows = []
    for model, frame in [("energy_budget", energy), ("no_energy", no_energy)]:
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
                        "log10_increment_650_to_800kPa": float(values.get(800_000.0, np.nan) - values.get(650_000.0, np.nan)),
                        "log10_increment_120_to_800kPa": float(values.get(800_000.0, np.nan) - values.get(120_000.0, np.nan)),
                    }
                )
    return pd.DataFrame(rows)


def plot_energy_ablation(
    paired: pd.DataFrame,
    activation: pd.DataFrame,
    shifts: pd.DataFrame,
    trend: pd.DataFrame,
    floors: dict[str, float],
    path: Path,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.0), constrained_layout=True)
    ratio = paired["energy_budget_ratio_uncapped_energy"].to_numpy(dtype=float)
    axes[0, 0].hist(np.log10(np.maximum(ratio, 1.0e-12)), bins=36, color="#4066a5", alpha=0.9)
    axes[0, 0].axvline(0.0, color="black", linestyle="--", linewidth=1)
    axes[0, 0].set_xlabel("log10 uncapped absorbed / available")
    axes[0, 0].set_ylabel("worlds")
    axes[0, 0].set_title("A  Energy-budget diagnostic", loc="left", fontweight="bold")
    axes[0, 0].grid(True, axis="y", alpha=0.25)

    pressure_summary = activation.groupby("pressure_Pa")["budget_active_fraction"].mean().reset_index()
    axes[0, 1].plot(pressure_summary["pressure_Pa"] / 1000.0, pressure_summary["budget_active_fraction"], marker="o", color="#b35b45")
    axes[0, 1].set_xlabel("drive pressure (kPa)")
    axes[0, 1].set_ylabel("budget-active fraction")
    axes[0, 1].set_ylim(0, 1)
    axes[0, 1].set_title("B  Budget activation", loc="left", fontweight="bold")
    axes[0, 1].grid(True, alpha=0.25)

    active = shifts[shifts["subset"] == "budget_active"]
    axes[1, 0].bar(active["observable_label"], active["median_log10_shift"], color="#5b9279")
    axes[1, 0].set_ylabel("no-energy minus energy, median log10")
    axes[1, 0].set_title("C  Observable inflation when cap is removed", loc="left", fontweight="bold")
    axes[1, 0].grid(True, axis="y", alpha=0.25)

    obs = "Y_H2O2"
    for model, color in [("energy_budget", "#4066a5"), ("no_energy", "#b35b45")]:
        frame = paired.copy()
        col = f"{obs}_{'energy' if model == 'energy_budget' else 'no_energy'}"
        frame[f"log_{obs}"] = np.log10(np.maximum(frame[col].to_numpy(dtype=float), floors[obs]))
        summary = frame.groupby("pressure_Pa")[f"log_{obs}"].median().reset_index()
        axes[1, 1].plot(summary["pressure_Pa"] / 1000.0, summary[f"log_{obs}"], marker="o", label=model, color=color)
    axes[1, 1].set_xlabel("drive pressure (kPa)")
    axes[1, 1].set_ylabel("median log10 H2O2")
    axes[1, 1].set_title("D  Pressure response", loc="left", fontweight="bold")
    axes[1, 1].legend(fontsize=8)
    axes[1, 1].grid(True, alpha=0.25)
    fig.savefig(path, dpi=220)
    plt.close(fig)


def observable_floors(frames: list[pd.DataFrame]) -> dict[str, float]:
    floors = {}
    for obs in OBSERVABLES:
        values = np.concatenate([frame[obs].to_numpy(dtype=float) for frame in frames])
        positive = values[values > 0.0]
        floors[obs] = max(float(positive.min()) * 0.1, 1.0e-80) if len(positive) else 1.0e-80
    return floors


def log_diff_no_energy_minus_energy(paired: pd.DataFrame, obs: str, floor: float) -> np.ndarray:
    energy_log = np.log10(np.maximum(paired[f"{obs}_energy"].to_numpy(dtype=float), floor))
    no_log = np.log10(np.maximum(paired[f"{obs}_no_energy"].to_numpy(dtype=float), floor))
    return no_log - energy_log


def state_pivot(frame: pd.DataFrame) -> pd.DataFrame:
    pivot = frame.pivot_table(index="world_id", columns="state", values="population_contribution", aggfunc="sum", fill_value=0.0)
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


def summary_markdown(
    paired_metrics: pd.DataFrame,
    shifts: pd.DataFrame,
    activation: pd.DataFrame,
    quantiles: pd.DataFrame,
    corr: pd.DataFrame,
    state_metrics: pd.DataFrame,
    radius_metrics: pd.DataFrame,
    trend: pd.DataFrame,
    figure_path: Path,
) -> str:
    active_shift = shifts[shifts["subset"] == "budget_active"]
    pressure_activation = activation.groupby("pressure_Pa")["budget_active_fraction"].mean().reset_index()
    trend_summary = (
        trend.groupby(["model", "observable"])
        .agg(
            median_increment_650_to_800kPa=("log10_increment_650_to_800kPa", "median"),
            median_increment_120_to_800kPa=("log10_increment_120_to_800kPa", "median"),
        )
        .reset_index()
    )
    return "\n".join(
        [
            "# Energy Budget Diagnostic and No-Energy Ablation",
            "",
            "The energy-budget model computes an uncapped absorbed-energy proxy from the latent bubble population and single-bubble `E_abs_proxy_J`, compares it with an available acoustic-energy proxy, and scales the local bubble number density when the budget is exceeded. The no-energy ablation uses the same sampled worlds and acoustic fields but disables this scaling.",
            "",
            f"- Figure: `{figure_path.relative_to(ROOT)}`",
            "",
            "## Paired Macro Metrics",
            "",
            paired_metrics.to_markdown(index=False),
            "",
            "## Energy-Budget Quantiles",
            "",
            quantiles.to_markdown(index=False),
            "",
            "## Budget Activation by Pressure",
            "",
            pressure_activation.to_markdown(index=False),
            "",
            "## Observable Shift on Budget-Active Rows",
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
            "## Pressure Trend Summary",
            "",
            trend_summary.to_markdown(index=False),
            "",
            "## Interpretation",
            "",
            "- The energy cap is active only for worlds whose uncapped absorbed-energy proxy exceeds available acoustic energy.",
            "- Removing the cap inflates absolute observables on budget-active worlds, especially high-ratio cases.",
            "- State and radius-state fractions remain nearly unchanged because this v1 energy budget scales the whole population in a world uniformly; it constrains magnitude rather than state composition.",
            "- This is an energy-budget diagnostic for virtual prior worlds, not a calibrated acoustic power balance for a specific reactor.",
            "",
        ]
    )


if __name__ == "__main__":
    main()

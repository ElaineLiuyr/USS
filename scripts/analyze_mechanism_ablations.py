"""Analyze no-shielding and fixed-distribution mechanism ablations."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full-dir", default="data/virtual_worlds/population_prior_v1_2k")
    parser.add_argument("--no-shield-dir", default="data/virtual_worlds/population_prior_v1_no_shielding")
    parser.add_argument("--fixed-dir", default="data/virtual_worlds/population_prior_v1_fixed_distribution")
    parser.add_argument("--outdir", default="results/ablations/mechanism_v1")
    parser.add_argument("--figdir", default="figures/draft")
    args = parser.parse_args()

    outdir = ROOT / args.outdir
    figdir = ROOT / args.figdir
    outdir.mkdir(parents=True, exist_ok=True)
    figdir.mkdir(parents=True, exist_ok=True)

    datasets = {
        "full": _load_dataset(ROOT / args.full_dir),
        "no_shielding": _load_dataset(ROOT / args.no_shield_dir),
        "fixed_distribution": _load_dataset(ROOT / args.fixed_dir),
    }
    floors = _observable_floors([data["macro"] for data in datasets.values()])

    paired = []
    for name in ["no_shielding", "fixed_distribution"]:
        paired.append(_paired_macro_metrics(datasets["full"]["macro"], datasets[name]["macro"], name, floors))
    paired_metrics = pd.DataFrame(paired)
    paired_metrics.to_csv(outdir / "paired_macro_metrics.csv", index=False)
    shielding_strata = _shielding_stratified_metrics(
        datasets["full"]["macro"],
        datasets["no_shielding"]["macro"],
        floors,
    )
    shielding_strata.to_csv(outdir / "no_shielding_high_attenuation_metrics.csv", index=False)

    trend = _pressure_trend_metrics(datasets, floors)
    trend.to_csv(outdir / "pressure_trend_metrics.csv", index=False)

    corr = _correlation_metrics(datasets, floors)
    corr.to_csv(outdir / "correlation_metrics.csv", index=False)

    state_metrics = []
    radius_metrics = []
    for name in ["no_shielding", "fixed_distribution"]:
        state_metrics.append(_state_fraction_metrics(datasets["full"]["states"], datasets[name]["states"], name))
        radius_metrics.append(_radius_fraction_metrics(datasets["full"]["radius"], datasets[name]["radius"], name))
    state_metrics = pd.DataFrame(state_metrics)
    radius_metrics = pd.DataFrame(radius_metrics)
    state_metrics.to_csv(outdir / "state_fraction_metrics.csv", index=False)
    radius_metrics.to_csv(outdir / "radius_fraction_metrics.csv", index=False)

    radius_response = _radius_frequency_response(datasets)
    radius_response.to_csv(outdir / "radius_frequency_response.csv", index=False)

    _plot_pressure_trends(datasets, floors, figdir / "mechanism_ablation_pressure_trends_v1.png")
    _plot_radius_response(radius_response, figdir / "mechanism_ablation_radius_response_v1.png")

    summary_md = _summary_markdown(
        paired_metrics,
        shielding_strata,
        trend,
        corr,
        state_metrics,
        radius_metrics,
        radius_response,
    )
    (outdir / "summary.md").write_text(summary_md, encoding="utf-8")
    print(summary_md)
    print(f"Wrote {outdir}")


def _load_dataset(path: Path) -> dict[str, pd.DataFrame]:
    return {
        "macro": pd.read_csv(path / "macro_observables.csv"),
        "states": pd.read_csv(path / "latent_state_decomposition.csv"),
        "radius": pd.read_csv(path / "radius_state_decomposition.csv"),
    }


def _observable_floors(frames: list[pd.DataFrame]) -> dict[str, float]:
    floors = {}
    for obs in OBSERVABLES:
        values = np.concatenate([frame[obs].to_numpy(dtype=float) for frame in frames])
        positive = values[values > 0.0]
        floors[obs] = max(float(positive.min()) * 0.1, 1.0e-80) if len(positive) else 1.0e-80
    return floors


def _paired_macro_metrics(full: pd.DataFrame, ablated: pd.DataFrame, name: str, floors: dict[str, float]) -> dict:
    merged = full.merge(
        ablated,
        on=["world_id", "condition_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"],
        suffixes=("_full", "_ablated"),
    )
    row = {"ablation": name, "paired_rows": int(len(merged))}
    for obs in OBSERVABLES:
        full_log = np.log10(np.maximum(merged[f"{obs}_full"].to_numpy(dtype=float), floors[obs]))
        ablated_log = np.log10(np.maximum(merged[f"{obs}_ablated"].to_numpy(dtype=float), floors[obs]))
        diff = ablated_log - full_log
        row[f"{obs}_paired_log10_mae"] = float(np.mean(np.abs(diff)))
        row[f"{obs}_median_log10_shift"] = float(np.median(diff))
        high = merged["pressure_Pa"] >= 650_000.0
        row[f"{obs}_high_pressure_median_log10_shift"] = float(np.median(diff[high])) if high.any() else np.nan
    row["Pa_eff_max_median_log10_shift"] = float(
        np.median(
            np.log10(np.maximum(merged["Pa_eff_max_ablated"].to_numpy(dtype=float), 1.0))
            - np.log10(np.maximum(merged["Pa_eff_max_full"].to_numpy(dtype=float), 1.0))
        )
    )
    return row


def _shielding_stratified_metrics(full: pd.DataFrame, no_shielding: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    merged = full.merge(
        no_shielding,
        on=["world_id", "condition_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"],
        suffixes=("_full", "_no_shielding"),
    )
    rows = []
    for threshold in [0.5, 1.0, 1.25]:
        mask = (merged["attenuation_strength_full"] >= threshold) & (merged["pressure_Pa"] >= 650_000.0)
        row = {
            "attenuation_strength_min": threshold,
            "pressure_min_Pa": 650_000.0,
            "rows": int(mask.sum()),
        }
        for obs in OBSERVABLES:
            full_log = np.log10(np.maximum(merged.loc[mask, f"{obs}_full"].to_numpy(dtype=float), floors[obs]))
            no_log = np.log10(np.maximum(merged.loc[mask, f"{obs}_no_shielding"].to_numpy(dtype=float), floors[obs]))
            diff = no_log - full_log
            row[f"{obs}_median_log10_shift"] = float(np.median(diff)) if len(diff) else np.nan
            row[f"{obs}_p90_log10_shift"] = float(np.quantile(diff, 0.9)) if len(diff) else np.nan
            row[f"{obs}_log10_mae"] = float(np.mean(np.abs(diff))) if len(diff) else np.nan
        pa_diff = (
            np.log10(np.maximum(merged.loc[mask, "Pa_eff_max_no_shielding"].to_numpy(dtype=float), 1.0))
            - np.log10(np.maximum(merged.loc[mask, "Pa_eff_max_full"].to_numpy(dtype=float), 1.0))
        )
        row["Pa_eff_max_median_log10_shift"] = float(np.median(pa_diff)) if len(pa_diff) else np.nan
        row["Pa_eff_max_p90_log10_shift"] = float(np.quantile(pa_diff, 0.9)) if len(pa_diff) else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def _pressure_trend_metrics(datasets: dict[str, dict[str, pd.DataFrame]], floors: dict[str, float]) -> pd.DataFrame:
    rows = []
    for name, data in datasets.items():
        macro = data["macro"].copy()
        for obs in OBSERVABLES:
            macro[f"log_{obs}"] = np.log10(np.maximum(macro[obs].to_numpy(dtype=float), floors[obs]))
        grouped = (
            macro.groupby(["reactor_type", "frequency_Hz", "pressure_Pa"])[[f"log_{obs}" for obs in OBSERVABLES]]
            .median()
            .reset_index()
        )
        for obs in OBSERVABLES:
            for (reactor, freq), group in grouped.groupby(["reactor_type", "frequency_Hz"]):
                values = group.set_index("pressure_Pa")[f"log_{obs}"]
                if 650_000.0 in values.index and 800_000.0 in values.index:
                    high_increment = float(values.loc[800_000.0] - values.loc[650_000.0])
                else:
                    high_increment = np.nan
                if 120_000.0 in values.index and 800_000.0 in values.index:
                    low_to_high = float(values.loc[800_000.0] - values.loc[120_000.0])
                else:
                    low_to_high = np.nan
                rows.append(
                    {
                        "model": name,
                        "reactor_type": reactor,
                        "frequency_Hz": freq,
                        "observable": obs,
                        "log10_increment_650_to_800kPa": high_increment,
                        "log10_increment_120_to_800kPa": low_to_high,
                    }
                )
    return pd.DataFrame(rows)


def _correlation_metrics(datasets: dict[str, dict[str, pd.DataFrame]], floors: dict[str, float]) -> pd.DataFrame:
    full_logs = _observable_log_matrix(datasets["full"]["macro"], floors)
    full_corr = np.corrcoef(full_logs, rowvar=False)
    rows = []
    for name, data in datasets.items():
        corr = np.corrcoef(_observable_log_matrix(data["macro"], floors), rowvar=False)
        rows.append(
            {
                "model": name,
                "corr_frobenius_distance_to_full": float(np.linalg.norm(corr - full_corr)),
                "corr_mean_abs_error_to_full": float(np.mean(np.abs(corr - full_corr))),
            }
        )
    return pd.DataFrame(rows)


def _observable_log_matrix(frame: pd.DataFrame, floors: dict[str, float]) -> np.ndarray:
    return np.column_stack([np.log10(np.maximum(frame[obs].to_numpy(dtype=float), floors[obs])) for obs in OBSERVABLES])


def _state_fraction_metrics(full: pd.DataFrame, ablated: pd.DataFrame, name: str) -> dict:
    full_p = _state_pivot(full)
    ablated_p = _state_pivot(ablated)
    common = full_p.index.intersection(ablated_p.index)
    diff = ablated_p.loc[common].to_numpy(dtype=float) - full_p.loc[common].to_numpy(dtype=float)
    return {
        "ablation": name,
        "paired_worlds": int(len(common)),
        "state_fraction_mae": float(np.mean(np.abs(diff))),
        "state_fraction_rmse": float(np.sqrt(np.mean(diff**2))),
    }


def _radius_fraction_metrics(full: pd.DataFrame, ablated: pd.DataFrame, name: str) -> dict:
    keys = ["world_id", "radius_bin", "state"]
    merged = full[keys + ["population_fraction"]].merge(
        ablated[keys + ["population_fraction"]],
        on=keys,
        suffixes=("_full", "_ablated"),
    )
    diff = merged["population_fraction_ablated"].to_numpy(dtype=float) - merged["population_fraction_full"].to_numpy(dtype=float)
    return {
        "ablation": name,
        "paired_cells": int(len(merged)),
        "radius_state_fraction_mae": float(np.mean(np.abs(diff))),
        "radius_state_fraction_rmse": float(np.sqrt(np.mean(diff**2))),
    }


def _state_pivot(frame: pd.DataFrame) -> pd.DataFrame:
    pivot = frame.pivot_table(index="world_id", columns="state", values="population_contribution", aggfunc="sum", fill_value=0.0)
    return pivot.div(pivot.sum(axis=1).replace(0.0, np.nan), axis=0).fillna(0.0)


def _radius_frequency_response(datasets: dict[str, dict[str, pd.DataFrame]]) -> pd.DataFrame:
    rows = []
    for name, data in datasets.items():
        radius = data["radius"].copy()
        radius["radius_um"] = radius["radius_center_m"] * 1.0e6
        grouped = (
            radius.groupby(["world_id", "reactor_type", "frequency_Hz", "pressure_Pa", "radius_bin", "radius_um"])["population_fraction"]
            .sum()
            .reset_index()
        )
        mean_radius = (
            grouped.assign(weighted_radius=lambda x: x["radius_um"] * x["population_fraction"])
            .groupby(["world_id", "reactor_type", "frequency_Hz", "pressure_Pa"])
            .agg(total=("population_fraction", "sum"), weighted=("weighted_radius", "sum"))
            .reset_index()
        )
        mean_radius["mean_radius_um"] = mean_radius["weighted"] / mean_radius["total"].replace(0.0, np.nan)
        condition_mean = (
            mean_radius.groupby(["reactor_type", "frequency_Hz", "pressure_Pa"])["mean_radius_um"]
            .median()
            .reset_index()
        )
        for (reactor, pressure), group in condition_mean.groupby(["reactor_type", "pressure_Pa"]):
            if group["frequency_Hz"].nunique() >= 2:
                slope = np.polyfit(np.log10(group["frequency_Hz"]), np.log10(group["mean_radius_um"]), deg=1)[0]
            else:
                slope = np.nan
            rows.append(
                {
                    "model": name,
                    "reactor_type": reactor,
                    "pressure_Pa": pressure,
                    "log_radius_vs_log_frequency_slope": float(slope),
                    "median_mean_radius_um": float(group["mean_radius_um"].median()),
                }
            )
    return pd.DataFrame(rows)


def _plot_pressure_trends(datasets: dict[str, dict[str, pd.DataFrame]], floors: dict[str, float], path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.5), constrained_layout=True)
    for ax, obs in zip(axes.flat, OBSERVABLES):
        for name, data in datasets.items():
            macro = data["macro"].copy()
            macro[f"log_{obs}"] = np.log10(np.maximum(macro[obs].to_numpy(dtype=float), floors[obs]))
            trend = macro.groupby("pressure_Pa")[f"log_{obs}"].median().reset_index()
            ax.plot(trend["pressure_Pa"] / 1000.0, trend[f"log_{obs}"], marker="o", label=name)
        ax.set_title(obs)
        ax.set_xlabel("pressure (kPa)")
        ax.set_ylabel("median log10 observable")
        ax.grid(True, alpha=0.25)
    axes[0, 0].legend(fontsize=8)
    fig.suptitle("Mechanism ablations: pressure trends")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _plot_radius_response(radius_response: pd.DataFrame, path: Path) -> None:
    summary = (
        radius_response.groupby(["model", "pressure_Pa"])
        .agg(
            slope_median=("log_radius_vs_log_frequency_slope", "median"),
            radius_median=("median_mean_radius_um", "median"),
        )
        .reset_index()
    )
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), constrained_layout=True)
    for model, group in summary.groupby("model"):
        axes[0].plot(group["pressure_Pa"] / 1000.0, group["slope_median"], marker="o", label=model)
        axes[1].plot(group["pressure_Pa"] / 1000.0, group["radius_median"], marker="o", label=model)
    axes[0].axhline(0.0, color="black", linewidth=1, alpha=0.4)
    axes[0].set_xlabel("pressure (kPa)")
    axes[0].set_ylabel("median slope d log R / d log f")
    axes[0].grid(True, alpha=0.25)
    axes[1].set_xlabel("pressure (kPa)")
    axes[1].set_ylabel("median mean radius (um)")
    axes[1].grid(True, alpha=0.25)
    axes[0].legend(fontsize=8)
    fig.suptitle("Mechanism ablations: radius distribution frequency response")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _summary_markdown(
    paired: pd.DataFrame,
    shielding_strata: pd.DataFrame,
    trend: pd.DataFrame,
    corr: pd.DataFrame,
    state: pd.DataFrame,
    radius: pd.DataFrame,
    radius_response: pd.DataFrame,
) -> str:
    high = (
        trend.groupby(["model", "observable"])[["log10_increment_650_to_800kPa", "log10_increment_120_to_800kPa"]]
        .median()
        .reset_index()
    )
    response_summary = (
        radius_response.groupby("model")
        .agg(
            median_radius_frequency_slope=("log_radius_vs_log_frequency_slope", "median"),
            median_mean_radius_um=("median_mean_radius_um", "median"),
        )
        .reset_index()
    )
    return "\n".join(
        [
            "# Mechanism Ablations v1",
            "",
            "## Paired Macro Metrics",
            "",
            paired.to_markdown(index=False),
            "",
            "## No-Shielding High-Attenuation Strata",
            "",
            shielding_strata.to_markdown(index=False),
            "",
            "## Correlation Metrics",
            "",
            corr.to_markdown(index=False),
            "",
            "## Pressure Trend Summary",
            "",
            high.to_markdown(index=False),
            "",
            "## State Fraction Metrics",
            "",
            state.to_markdown(index=False),
            "",
            "## Radius-State Fraction Metrics",
            "",
            radius.to_markdown(index=False),
            "",
            "## Radius Frequency Response",
            "",
            response_summary.to_markdown(index=False),
            "",
        ]
    )


if __name__ == "__main__":
    main()

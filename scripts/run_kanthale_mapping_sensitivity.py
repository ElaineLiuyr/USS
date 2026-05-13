"""Kanthale 2008 power-to-pressure mapping sensitivity.

This script tests whether the external Kanthale trend check is robust to
reasonable choices in the uncalibrated mapping from reported acoustic power to
the virtual pressure grid. Literature data are not fitted here.
"""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.validation.literature_metrics import (  # noqa: E402
    log10_floor,
    minmax_normalize,
    normalized_rmse,
    one_point_scale,
    spearman_corr,
    trend_sign_accuracy,
)


OBSERVABLES = {
    "SL": {
        "exp_raw": "SL_raw",
        "exp_norm": "SL_norm",
        "model": "Y_SL",
        "figure": "Fig. 1",
    },
    "H2O2": {
        "exp_raw": "H2O2_raw",
        "exp_norm": "H2O2_norm",
        "model": "Y_H2O2",
        "figure": "Fig. 2",
    },
}

PRESSURE_RANGES_MPA = [
    ("baseline", 0.12, 0.80),
    ("pmin_low", 0.10, 0.80),
    ("pmin_high", 0.16, 0.80),
    ("pmax_low", 0.12, 0.70),
    ("pmax_high", 0.12, 0.90),
    ("compressed", 0.16, 0.70),
    ("expanded", 0.10, 0.90),
]
POWER_MAPPINGS = ["linear", "sqrt"]
FREQUENCY_MAPPINGS = ["nearest", "log_interp"]


def main() -> None:
    outdir = ROOT / "results/literature/kanthale_mapping_sensitivity"
    table_dir = ROOT / "manuscript/supplementary_tables"
    figdir = ROOT / "figures/draft"
    outdir.mkdir(parents=True, exist_ok=True)
    table_dir.mkdir(parents=True, exist_ok=True)
    figdir.mkdir(parents=True, exist_ok=True)

    literature = pd.read_csv(ROOT / "data/literature/kanthale_2008.csv")
    macro = pd.read_csv(ROOT / "data/virtual_worlds/population_prior_v1_2k/macro_observables.csv")
    model = macro[macro["reactor_type"].eq("standing_wave")].copy()
    if model.empty:
        raise ValueError("No standing_wave virtual-world rows found.")

    all_points = []
    all_metrics = []
    summaries = []
    for scenario in build_scenarios():
        points = run_scenario(literature, model, scenario)
        metrics = kanthale_metrics(points)
        points.insert(0, "scenario_id", scenario["scenario_id"])
        metrics.insert(0, "scenario_id", scenario["scenario_id"])
        for key, value in scenario.items():
            if key != "scenario_id":
                points[key] = value
                metrics[key] = value
        all_points.append(points)
        all_metrics.append(metrics)
        summaries.append(summarize_scenario(scenario, metrics))

    point_frame = pd.concat(all_points, ignore_index=True)
    metric_frame = pd.concat(all_metrics, ignore_index=True)
    summary = pd.DataFrame(summaries)
    stability = summarize_stability(summary, metric_frame)
    group_summary = summarize_by_group(summary)

    point_frame.to_csv(outdir / "kanthale_mapping_sensitivity_points.csv", index=False)
    metric_frame.to_csv(outdir / "kanthale_mapping_sensitivity_metrics.csv", index=False)
    summary.to_csv(outdir / "kanthale_mapping_sensitivity_summary.csv", index=False)
    stability.to_csv(outdir / "kanthale_mapping_sensitivity_stability.csv", index=False)
    group_summary.to_csv(outdir / "kanthale_mapping_sensitivity_group_summary.csv", index=False)
    summary.to_csv(table_dir / "kanthale_mapping_sensitivity_v1.csv", index=False)

    figure_png = figdir / "kanthale_mapping_sensitivity_v1.png"
    figure_pdf = figdir / "kanthale_mapping_sensitivity_v1.pdf"
    plot_sensitivity(summary, figure_png, figure_pdf)

    markdown = write_markdown(summary, stability, group_summary)
    (outdir / "summary.md").write_text(markdown, encoding="utf-8")
    (table_dir / "kanthale_mapping_sensitivity_v1.md").write_text(markdown, encoding="utf-8")

    print(f"Wrote {outdir}")
    print(f"Wrote {table_dir / 'kanthale_mapping_sensitivity_v1.md'}")
    print(f"Wrote {figure_png}")


def build_scenarios() -> list[dict[str, object]]:
    scenarios = []
    for power_mapping in POWER_MAPPINGS:
        for pressure_label, p_min, p_max in PRESSURE_RANGES_MPA:
            for frequency_mapping in FREQUENCY_MAPPINGS:
                scenario_id = f"{power_mapping}_{pressure_label}_{frequency_mapping}"
                scenarios.append(
                    {
                        "scenario_id": scenario_id,
                        "power_mapping": power_mapping,
                        "pressure_range": pressure_label,
                        "pressure_min_MPa": p_min,
                        "pressure_max_MPa": p_max,
                        "frequency_mapping": frequency_mapping,
                        "pressure_selection": "nearest_grid",
                    }
                )
    return scenarios


def run_scenario(literature: pd.DataFrame, model: pd.DataFrame, scenario: dict[str, object]) -> pd.DataFrame:
    model_freqs = np.sort(model["frequency_Hz"].unique())
    model_pressures = np.sort(model["pressure_Pa"].unique())
    stats = build_model_stats(model)
    power_min = float(literature["acoustic_power_raw"].min())
    power_max = float(literature["acoustic_power_raw"].max())

    rows = []
    for obs_name, spec in OBSERVABLES.items():
        subset = literature[literature["figure"].eq(spec["figure"])].copy()
        subset = subset[pd.to_numeric(subset[spec["exp_norm"]], errors="coerce").notna()].copy()
        for _, row in subset.iterrows():
            mapped_pressure = map_power_to_pressure(
                power=float(row["acoustic_power_raw"]),
                power_min=power_min,
                power_max=power_max,
                pressure_min=float(scenario["pressure_min_MPa"]) * 1.0e6,
                pressure_max=float(scenario["pressure_max_MPa"]) * 1.0e6,
                mode=str(scenario["power_mapping"]),
            )
            nearest_pressure = nearest(model_pressures, mapped_pressure)
            prediction = select_model_prediction(
                stats=stats[obs_name],
                model_freqs=model_freqs,
                target_frequency=float(row["frequency_Hz"]),
                pressure=nearest_pressure,
                frequency_mapping=str(scenario["frequency_mapping"]),
            )
            rows.append(
                {
                    "observable": obs_name,
                    "series_id": row["series_id"],
                    "frequency_Hz": float(row["frequency_Hz"]),
                    "acoustic_power_raw": float(row["acoustic_power_raw"]),
                    "exp_raw": float(row[spec["exp_raw"]]) if pd.notna(row[spec["exp_raw"]]) else np.nan,
                    "exp_norm_global": float(row[spec["exp_norm"]]),
                    "mapped_pressure_Pa": mapped_pressure,
                    "model_pressure_Pa": nearest_pressure,
                    "pressure_rounding_error_Pa": nearest_pressure - mapped_pressure,
                    "model_frequency_Hz": prediction["model_frequency_Hz"],
                    "model_frequency_low_Hz": prediction["model_frequency_low_Hz"],
                    "model_frequency_high_Hz": prediction["model_frequency_high_Hz"],
                    "frequency_interp_weight": prediction["frequency_interp_weight"],
                    "model_reactor_type": "standing_wave",
                    "model_median": prediction["model_median"],
                    "model_q10": prediction["model_q10"],
                    "model_q90": prediction["model_q90"],
                }
            )

    return add_kanthale_normalizations(pd.DataFrame(rows))


def build_model_stats(model: pd.DataFrame) -> dict[str, pd.DataFrame]:
    out = {}
    for obs_name, spec in OBSERVABLES.items():
        rows = []
        for (frequency, pressure), group in model.groupby(["frequency_Hz", "pressure_Pa"], sort=True):
            values = group[spec["model"]].to_numpy(dtype=float)
            rows.append(
                {
                    "frequency_Hz": float(frequency),
                    "pressure_Pa": float(pressure),
                    "model_median": float(np.nanmedian(values)),
                    "model_q10": float(np.nanquantile(values, 0.1)),
                    "model_q90": float(np.nanquantile(values, 0.9)),
                }
            )
        out[obs_name] = pd.DataFrame(rows)
    return out


def map_power_to_pressure(
    *,
    power: float,
    power_min: float,
    power_max: float,
    pressure_min: float,
    pressure_max: float,
    mode: str,
) -> float:
    if np.isclose(power_max, power_min):
        return pressure_min
    fraction = np.clip((power - power_min) / (power_max - power_min), 0.0, 1.0)
    if mode == "sqrt":
        fraction = np.sqrt(fraction)
    elif mode != "linear":
        raise ValueError(f"Unknown power mapping: {mode}")
    return float(pressure_min + fraction * (pressure_max - pressure_min))


def select_model_prediction(
    *,
    stats: pd.DataFrame,
    model_freqs: np.ndarray,
    target_frequency: float,
    pressure: float,
    frequency_mapping: str,
) -> dict[str, float]:
    subset = stats[stats["pressure_Pa"].eq(pressure)].sort_values("frequency_Hz").copy()
    if subset.empty:
        raise ValueError(f"No model rows at pressure={pressure}")
    if frequency_mapping == "nearest":
        freq = nearest(model_freqs, target_frequency)
        row = subset[subset["frequency_Hz"].eq(freq)].iloc[0]
        return {
            "model_frequency_Hz": float(freq),
            "model_frequency_low_Hz": float(freq),
            "model_frequency_high_Hz": float(freq),
            "frequency_interp_weight": 0.0,
            "model_median": float(row["model_median"]),
            "model_q10": float(row["model_q10"]),
            "model_q90": float(row["model_q90"]),
        }
    if frequency_mapping != "log_interp":
        raise ValueError(f"Unknown frequency mapping: {frequency_mapping}")

    freqs = subset["frequency_Hz"].to_numpy(dtype=float)
    log_freqs = np.log10(freqs)
    log_target = float(np.clip(np.log10(target_frequency), log_freqs.min(), log_freqs.max()))
    high_idx = int(np.searchsorted(log_freqs, log_target, side="left"))
    if high_idx <= 0:
        low_idx = high_idx = 0
    elif high_idx >= len(log_freqs):
        low_idx = high_idx = len(log_freqs) - 1
    else:
        low_idx = high_idx - 1
    if low_idx == high_idx:
        weight = 0.0
    else:
        weight = (log_target - log_freqs[low_idx]) / (log_freqs[high_idx] - log_freqs[low_idx])

    out = {
        "model_frequency_Hz": float(target_frequency),
        "model_frequency_low_Hz": float(freqs[low_idx]),
        "model_frequency_high_Hz": float(freqs[high_idx]),
        "frequency_interp_weight": float(weight),
    }
    for col in ["model_median", "model_q10", "model_q90"]:
        values = subset[col].to_numpy(dtype=float)
        logs = log10_floor(values)
        interp_log = float(np.interp(log_target, log_freqs, logs))
        out[col] = float(10.0**interp_log)
    return out


def nearest(values: np.ndarray, target: float) -> float:
    values = np.asarray(values, dtype=float)
    return float(values[np.argmin(np.abs(values - target))])


def add_kanthale_normalizations(points: pd.DataFrame) -> pd.DataFrame:
    points = points.copy()
    points["model_norm_global"] = np.nan
    points["exp_norm_series"] = np.nan
    points["model_norm_series"] = np.nan
    points["model_calibration_scale"] = np.nan
    points["model_one_point_calibrated"] = np.nan

    for obs, obs_group in points.groupby("observable"):
        idx = obs_group.index
        model_log = log10_floor(obs_group["model_median"])
        points.loc[idx, "model_log10"] = model_log
        points.loc[idx, "model_norm_global"] = minmax_normalize(model_log)
        for _, group in obs_group.groupby("series_id"):
            series_idx = group.index
            series_log = points.loc[series_idx, "model_log10"]
            points.loc[series_idx, "exp_norm_series"] = minmax_normalize(group["exp_norm_global"])
            points.loc[series_idx, "model_norm_series"] = minmax_normalize(series_log)
            scale = one_point_scale(group["exp_raw"], group["model_median"])
            points.loc[series_idx, "model_calibration_scale"] = scale
            points.loc[series_idx, "model_one_point_calibrated"] = group["model_median"].to_numpy(dtype=float) * scale
    return points


def kanthale_metrics(points: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for obs, group in points.groupby("observable"):
        rows.append(
            {
                "observable": obs,
                "scope": "global_observable",
                "series_id": "all",
                "rows": int(len(group)),
                "spearman": spearman_corr(group["exp_norm_global"], group["model_norm_global"]),
                "normalized_rmse": normalized_rmse(group["exp_norm_global"], group["model_norm_global"]),
                "trend_sign_accuracy": np.nan,
                "peak_power_exp_W": float(group.loc[group["exp_norm_global"].idxmax(), "acoustic_power_raw"]),
                "peak_power_model_W": float(group.loc[group["model_norm_global"].idxmax(), "acoustic_power_raw"]),
            }
        )
        for series_id, series in group.groupby("series_id"):
            rows.append(
                {
                    "observable": obs,
                    "scope": "within_frequency_series",
                    "series_id": series_id,
                    "rows": int(len(series)),
                    "spearman": spearman_corr(series["exp_norm_series"], series["model_norm_series"]),
                    "normalized_rmse": normalized_rmse(series["exp_norm_series"], series["model_norm_series"]),
                    "trend_sign_accuracy": trend_sign_accuracy(
                        series["acoustic_power_raw"],
                        series["exp_norm_series"],
                        series["model_norm_series"],
                    ),
                    "peak_power_exp_W": float(series.loc[series["exp_norm_series"].idxmax(), "acoustic_power_raw"]),
                    "peak_power_model_W": float(series.loc[series["model_norm_series"].idxmax(), "acoustic_power_raw"]),
                }
            )
    return pd.DataFrame(rows)


def summarize_scenario(scenario: dict[str, object], metrics: pd.DataFrame) -> dict[str, object]:
    row = dict(scenario)
    global_metrics = metrics[metrics["scope"].eq("global_observable")]
    within = metrics[metrics["scope"].eq("within_frequency_series")]
    for obs in ["SL", "H2O2"]:
        g = global_metrics[global_metrics["observable"].eq(obs)].iloc[0]
        w = within[within["observable"].eq(obs)].copy()
        row[f"{obs}_global_spearman"] = float(g["spearman"])
        row[f"{obs}_global_norm_rmse"] = float(g["normalized_rmse"])
        row[f"{obs}_global_peak_exp_W"] = float(g["peak_power_exp_W"])
        row[f"{obs}_global_peak_model_W"] = float(g["peak_power_model_W"])
        row[f"{obs}_within_spearman_mean"] = float(w["spearman"].mean())
        row[f"{obs}_within_spearman_min"] = float(w["spearman"].min())
        row[f"{obs}_within_norm_rmse_mean"] = float(w["normalized_rmse"].mean())
        row[f"{obs}_trend_sign_accuracy_mean"] = float(w["trend_sign_accuracy"].mean())
        row[f"{obs}_peak_match_fraction"] = float((w["peak_power_exp_W"] == w["peak_power_model_W"]).mean())
    row["mean_global_spearman"] = float(np.mean([row["SL_global_spearman"], row["H2O2_global_spearman"]]))
    row["mean_within_spearman"] = float(np.mean([row["SL_within_spearman_mean"], row["H2O2_within_spearman_mean"]]))
    row["mean_trend_sign_accuracy"] = float(
        np.mean([row["SL_trend_sign_accuracy_mean"], row["H2O2_trend_sign_accuracy_mean"]])
    )
    return row


def summarize_stability(summary: pd.DataFrame, metrics: pd.DataFrame) -> pd.DataFrame:
    rows = []
    global_metrics = metrics[metrics["scope"].eq("global_observable")]
    within = metrics[metrics["scope"].eq("within_frequency_series")]
    for obs in ["SL", "H2O2"]:
        g = global_metrics[global_metrics["observable"].eq(obs)]
        w = within[within["observable"].eq(obs)]
        rows.extend(
            [
                {
                    "observable": obs,
                    "metric": "global_spearman",
                    "min": float(g["spearman"].min()),
                    "median": float(g["spearman"].median()),
                    "max": float(g["spearman"].max()),
                    "baseline": baseline_value(summary, obs, "global_spearman"),
                },
                {
                    "observable": obs,
                    "metric": "global_norm_rmse",
                    "min": float(g["normalized_rmse"].min()),
                    "median": float(g["normalized_rmse"].median()),
                    "max": float(g["normalized_rmse"].max()),
                    "baseline": baseline_value(summary, obs, "global_norm_rmse"),
                },
                {
                    "observable": obs,
                    "metric": "within_spearman_mean",
                    "min": float(summary[f"{obs}_within_spearman_mean"].min()),
                    "median": float(summary[f"{obs}_within_spearman_mean"].median()),
                    "max": float(summary[f"{obs}_within_spearman_mean"].max()),
                    "baseline": baseline_value(summary, obs, "within_spearman_mean"),
                },
                {
                    "observable": obs,
                    "metric": "trend_sign_accuracy_mean",
                    "min": float(summary[f"{obs}_trend_sign_accuracy_mean"].min()),
                    "median": float(summary[f"{obs}_trend_sign_accuracy_mean"].median()),
                    "max": float(summary[f"{obs}_trend_sign_accuracy_mean"].max()),
                    "baseline": baseline_value(summary, obs, "trend_sign_accuracy_mean"),
                },
                {
                    "observable": obs,
                    "metric": "within_spearman_all_series",
                    "min": float(w["spearman"].min()),
                    "median": float(w["spearman"].median()),
                    "max": float(w["spearman"].max()),
                    "baseline": float("nan"),
                },
            ]
        )
    return pd.DataFrame(rows)


def summarize_by_group(summary: pd.DataFrame) -> pd.DataFrame:
    rows = []
    metrics = [
        "SL_global_spearman",
        "H2O2_global_spearman",
        "SL_within_spearman_mean",
        "H2O2_within_spearman_mean",
        "mean_global_spearman",
        "mean_within_spearman",
    ]
    for group_col in ["power_mapping", "frequency_mapping", "pressure_range"]:
        for group_value, group in summary.groupby(group_col, sort=True):
            row = {
                "group": group_col,
                "value": group_value,
                "scenarios": int(len(group)),
            }
            for metric in metrics:
                row[f"{metric}_min"] = float(group[metric].min())
                row[f"{metric}_median"] = float(group[metric].median())
                row[f"{metric}_max"] = float(group[metric].max())
            rows.append(row)
    return pd.DataFrame(rows)


def baseline_value(summary: pd.DataFrame, obs: str, suffix: str) -> float:
    base = summary[
        summary["scenario_id"].eq("linear_baseline_nearest")
    ]
    if base.empty:
        return float("nan")
    return float(base[f"{obs}_{suffix}"].iloc[0])


def plot_sensitivity(summary: pd.DataFrame, path_png: Path, path_pdf: Path) -> None:
    plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9})
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.9), constrained_layout=True)

    plot_metric_scatter(
        axes[0],
        summary,
        "global_spearman",
        "A  Global normalized Spearman",
        ylabel="Spearman rho",
    )
    plot_metric_scatter(
        axes[1],
        summary,
        "within_spearman_mean",
        "B  Mean within-frequency Spearman",
        ylabel="Spearman rho",
    )
    plot_metric_scatter(
        axes[2],
        summary,
        "trend_sign_accuracy_mean",
        "C  Mean trend-sign accuracy",
        ylabel="fraction",
    )
    fig.savefig(path_png, dpi=300, bbox_inches="tight", pad_inches=0.08)
    fig.savefig(path_pdf, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


def plot_metric_scatter(ax: plt.Axes, summary: pd.DataFrame, metric_suffix: str, title: str, ylabel: str) -> None:
    colors = {"nearest": "#6b8fc7", "log_interp": "#4f9a63"}
    markers = {"linear": "o", "sqrt": "^"}
    x_positions = {"SL": 0, "H2O2": 1}
    for obs, xpos in x_positions.items():
        for _, row in summary.iterrows():
            x = xpos + (-0.08 if row["frequency_mapping"] == "nearest" else 0.08)
            y = row[f"{obs}_{metric_suffix}"]
            ax.scatter(
                x,
                y,
                color=colors[row["frequency_mapping"]],
                marker=markers[row["power_mapping"]],
                s=28,
                alpha=0.72,
                edgecolor="none",
            )
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["SL", "H2O2"])
    ax.set_ylabel(ylabel)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    handles = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor="#6b8fc7", label="nearest / linear", markersize=6),
        plt.Line2D([0], [0], marker="^", color="none", markerfacecolor="#6b8fc7", label="nearest / sqrt", markersize=6),
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor="#4f9a63", label="interp / linear", markersize=6),
        plt.Line2D([0], [0], marker="^", color="none", markerfacecolor="#4f9a63", label="interp / sqrt", markersize=6),
    ]
    ax.legend(handles=handles, frameon=False, fontsize=7, loc="best")


def write_markdown(summary: pd.DataFrame, stability: pd.DataFrame, group_summary: pd.DataFrame) -> str:
    baseline = summary[summary["scenario_id"].eq("linear_baseline_nearest")]
    best = summary.sort_values("mean_global_spearman", ascending=False).head(5)
    worst = summary.sort_values("mean_global_spearman", ascending=True).head(5)
    compact_cols = [
        "scenario_id",
        "power_mapping",
        "pressure_range",
        "frequency_mapping",
        "SL_global_spearman",
        "H2O2_global_spearman",
        "SL_within_spearman_mean",
        "H2O2_within_spearman_mean",
        "SL_trend_sign_accuracy_mean",
        "H2O2_trend_sign_accuracy_mean",
    ]
    group_cols = [
        "group",
        "value",
        "scenarios",
        "SL_global_spearman_min",
        "SL_global_spearman_median",
        "SL_global_spearman_max",
        "H2O2_global_spearman_min",
        "H2O2_global_spearman_median",
        "H2O2_global_spearman_max",
        "mean_within_spearman_median",
    ]
    lines = [
        "# Kanthale Mapping Sensitivity v1",
        "",
        "This diagnostic varies the idealized mapping from Kanthale reported acoustic power to virtual pressure amplitude. Literature measurements are not used for fitting.",
        "",
        "## Scenario Space",
        "",
        "- Power mapping: linear and square-root in normalized reported power.",
        "- Pressure range: baseline 0.12--0.80 MPa plus low/high/compressed/expanded endpoint perturbations.",
        "- Frequency mapping: nearest simulated frequency and log-frequency interpolation of log10 virtual-world medians.",
        "- Pressure selection after mapping: nearest virtual pressure-grid point.",
        "",
        "## Baseline Scenario",
        "",
        baseline[compact_cols].to_markdown(index=False, floatfmt=".3f") if not baseline.empty else "Baseline row missing.",
        "",
        "## Stability Ranges",
        "",
        stability.to_markdown(index=False, floatfmt=".3f"),
        "",
        "## Grouped Scenario Summary",
        "",
        group_summary[group_cols].to_markdown(index=False, floatfmt=".3f"),
        "",
        "## Best Mean Global Spearman Scenarios",
        "",
        best[compact_cols].to_markdown(index=False, floatfmt=".3f"),
        "",
        "## Lowest Mean Global Spearman Scenarios",
        "",
        worst[compact_cols].to_markdown(index=False, floatfmt=".3f"),
        "",
        "## Interpretation",
        "",
        "The Kanthale comparison should remain framed as normalized trend model checking under an idealized pressure mapping. The sensitivity table reports whether the ranking evidence survives reasonable mapping perturbations; it does not turn the literature comparison into a calibrated pressure or absolute-yield validation.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    main()

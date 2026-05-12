"""Build Figure 6: internal validation and ablation summary."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]
OBS_LABELS = ["SL", "OH", "H2O2", "KI"]


def main() -> None:
    outdir = ROOT / "results/figures/fig6_internal_validation_ablation_v3"
    outdir.mkdir(parents=True, exist_ok=True)
    figure_png = ROOT / "figures/draft/Fig6_internal_validation_ablation_v3.png"
    figure_pdf = ROOT / "figures/draft/Fig6_internal_validation_ablation_v3.pdf"
    figure_png.parent.mkdir(parents=True, exist_ok=True)

    baseline = _baseline_summary()
    corr = baseline[["model", "corr_frobenius_distance", "corr_mean_abs_error"]].copy()
    latent = _latent_summary()

    mechanism_macro = pd.read_csv(ROOT / "results/ablations/mechanism_v1/paired_macro_metrics.csv")
    shielding = pd.read_csv(ROOT / "results/ablations/mechanism_v1/no_shielding_high_attenuation_metrics.csv")
    radius_response = pd.read_csv(ROOT / "results/ablations/mechanism_v1/radius_frequency_response.csv")
    radius_fraction = pd.read_csv(ROOT / "results/ablations/mechanism_v1/radius_fraction_metrics.csv")
    state_fraction = pd.read_csv(ROOT / "results/ablations/mechanism_v1/state_fraction_metrics.csv")
    mechanism_corr = pd.read_csv(ROOT / "results/ablations/mechanism_v1/correlation_metrics.csv")

    no_energy_macro = pd.read_csv(ROOT / "results/ablations/no_energy/paired_macro_metrics.csv")
    no_energy_shift = pd.read_csv(ROOT / "results/ablations/no_energy/observable_shift_by_subset.csv")
    no_energy_state = pd.read_csv(ROOT / "results/ablations/no_energy/state_fraction_metrics.csv")
    no_energy_radius = pd.read_csv(ROOT / "results/ablations/no_energy/radius_fraction_metrics.csv")
    no_energy_corr = pd.read_csv(ROOT / "results/ablations/no_energy/correlation_metrics.csv")

    threshold_macro = pd.read_csv(ROOT / "results/ablations/threshold_constraint/paired_macro_metrics.csv")
    threshold_shift = pd.read_csv(ROOT / "results/ablations/threshold_constraint/observable_shift_by_subset.csv")
    threshold_state = pd.read_csv(ROOT / "results/ablations/threshold_constraint/state_fraction_metrics.csv")
    threshold_radius = pd.read_csv(ROOT / "results/ablations/threshold_constraint/radius_fraction_metrics.csv")
    threshold_corr = pd.read_csv(ROOT / "results/ablations/threshold_constraint/correlation_metrics.csv")

    mechanism_impact = _mechanism_observable_mae(mechanism_macro, no_energy_macro, threshold_macro)
    energy_shift = _energy_active_shift(no_energy_shift)
    threshold_active_shift = _threshold_active_shift(threshold_shift)
    constraint_shift = _constraint_active_shift(energy_shift, threshold_active_shift)
    fraction_impact = _mechanism_fraction_impact(
        state_fraction,
        radius_fraction,
        no_energy_state,
        no_energy_radius,
        threshold_state,
        threshold_radius,
    )
    summary_table = _internal_validation_summary_table(
        baseline=baseline,
        mechanism_macro=mechanism_macro,
        mechanism_corr=mechanism_corr,
        state_fraction=state_fraction,
        radius_fraction=radius_fraction,
        radius_response=radius_response,
        no_energy_macro=no_energy_macro,
        no_energy_shift=no_energy_shift,
        no_energy_state=no_energy_state,
        no_energy_radius=no_energy_radius,
        no_energy_corr=no_energy_corr,
        threshold_macro=threshold_macro,
        threshold_shift=threshold_shift,
        threshold_state=threshold_state,
        threshold_radius=threshold_radius,
        threshold_corr=threshold_corr,
    )

    baseline.to_csv(outdir / "panel_a_observable_prediction.csv", index=False)
    corr.to_csv(outdir / "panel_b_correlation_error.csv", index=False)
    latent.to_csv(outdir / "panel_c_latent_error.csv", index=False)
    mechanism_impact.to_csv(outdir / "panel_d_mechanism_observable_mae.csv", index=False)
    _shielding_shift(shielding).to_csv(outdir / "panel_e_no_shielding_shift.csv", index=False)
    _radius_slope(radius_response).to_csv(outdir / "panel_f_radius_slope.csv", index=False)
    energy_shift.to_csv(outdir / "panel_g_no_energy_active_shift.csv", index=False)
    threshold_active_shift.to_csv(outdir / "panel_g_threshold_active_shift.csv", index=False)
    constraint_shift.to_csv(outdir / "panel_g_constraint_active_shift.csv", index=False)
    fraction_impact.to_csv(outdir / "panel_h_mechanism_fraction_impact.csv", index=False)
    radius_fraction.to_csv(outdir / "mechanism_radius_fraction_metrics.csv", index=False)
    state_fraction.to_csv(outdir / "mechanism_state_fraction_metrics.csv", index=False)
    threshold_radius.to_csv(outdir / "threshold_radius_fraction_metrics.csv", index=False)
    threshold_state.to_csv(outdir / "threshold_state_fraction_metrics.csv", index=False)
    summary_table.to_csv(outdir / "internal_validation_summary_table.csv", index=False)
    (outdir / "internal_validation_summary_table.md").write_text(
        summary_table.to_markdown(index=False), encoding="utf-8"
    )

    _plot_figure(
        baseline=baseline,
        corr=corr,
        latent=latent,
        mechanism_impact=mechanism_impact,
        shielding=shielding,
        radius_response=radius_response,
        radius_fraction=radius_fraction,
        constraint_shift=constraint_shift,
        fraction_impact=fraction_impact,
        path_png=figure_png,
        path_pdf=figure_pdf,
    )
    _write_caption(
        outdir / "caption_and_notes.md",
        baseline,
        latent,
        radius_response,
        radius_fraction,
        no_energy_macro,
        threshold_macro,
        constraint_shift,
        fraction_impact,
    )
    print(f"Wrote {figure_png}")
    print(f"Wrote {figure_pdf}")
    print(f"Wrote {outdir}")


def _baseline_summary() -> pd.DataFrame:
    summary = pd.read_csv(ROOT / "results/baselines/summary.csv")
    closure = pd.read_csv(ROOT / "results/ablations/labp_closure_v1_summary/model_comparison.csv")
    closure_corr = pd.read_csv(ROOT / "results/ablations/labp_closure_v1_summary/correlation_comparison.csv")

    if "single_scalar_activity" not in set(summary["model"]):
        scalar_metrics = closure[closure["model"] == "single_scalar_activity"].iloc[0].to_dict()
        scalar_corr = closure_corr[closure_corr["model"] == "single_scalar_activity"].iloc[0].to_dict()
        summary = pd.concat(
            [
                summary,
                pd.DataFrame(
                    [
                        {
                            "model": "single_scalar_activity",
                            "rows": scalar_metrics["rows"],
                            "obs_log10_mae_mean": scalar_metrics["obs_log10_mae_mean"],
                            "obs_log10_rmse_mean": scalar_metrics["obs_log10_rmse_mean"],
                            "obs_r2_mean": scalar_metrics["obs_r2_mean"],
                            "corr_frobenius_distance": scalar_corr["corr_frobenius_distance"],
                            "corr_mean_abs_error": scalar_corr["corr_mean_abs_error"],
                            "has_latent_decomposition": False,
                            "notes": "One-dimensional activity bottleneck ablation.",
                            "source": "results/ablations/single_scalar_activity/labp_closure_v1",
                        }
                    ]
                ),
            ],
            ignore_index=True,
        )

    selected = [
        "state_resolved_labp_v1",
        "radius_binned_labp_v1",
        "direct_mlp",
        "hgb_pi_like",
        "single_scalar_activity",
        "single_bubble_representative",
    ]
    frame = summary[summary["model"].isin(selected)].copy()
    frame["order"] = frame["model"].map({name: idx for idx, name in enumerate(selected)})
    return frame.sort_values("order").drop(columns=["order"]).reset_index(drop=True)


def _latent_summary() -> pd.DataFrame:
    state = pd.read_csv(ROOT / "results/ablations/labp_closure_v1_summary/model_comparison.csv")
    state = state[state["model"] == "state_resolved_labp_v1"][["model", "state_fraction_mae_mean"]]
    radius_metrics = pd.read_csv(ROOT / "results/labp/labp_closure_v1_radius/metrics.csv")
    radius_test = radius_metrics[radius_metrics["split"] == "test"].iloc[0]
    rows = [
        {
            "model": "state_resolved_labp_v1",
            "metric": "integrated state MAE",
            "value": float(state["state_fraction_mae_mean"].iloc[0]),
        },
        {
            "model": "radius_binned_labp_v1",
            "metric": "integrated state MAE",
            "value": float(radius_test["state_fraction_mae_mean"]),
        },
        {
            "model": "radius_binned_labp_v1",
            "metric": "radius-state MAE",
            "value": float(radius_test["radius_state_fraction_mae_mean"]),
        },
    ]
    return pd.DataFrame(rows)


def _mechanism_observable_mae(
    mechanism_macro: pd.DataFrame,
    no_energy_macro: pd.DataFrame,
    threshold_macro: pd.DataFrame,
) -> pd.DataFrame:
    rows = []
    for _, row in mechanism_macro.iterrows():
        for obs, label in zip(OBSERVABLES, OBS_LABELS):
            rows.append(
                {
                    "ablation": row["ablation"],
                    "observable": label,
                    "paired_log10_mae": float(row[f"{obs}_paired_log10_mae"]),
                }
            )
    no_energy = no_energy_macro.iloc[0]
    for obs, label in zip(OBSERVABLES, OBS_LABELS):
        rows.append(
            {
                "ablation": "no_energy",
                "observable": label,
                "paired_log10_mae": float(no_energy[f"{obs}_paired_log10_mae"]),
            }
        )
    threshold = threshold_macro.iloc[0]
    for obs, label in zip(OBSERVABLES, OBS_LABELS):
        rows.append(
            {
                "ablation": "threshold_constraint",
                "observable": label,
                "paired_log10_mae": float(threshold[f"{obs}_paired_log10_mae"]),
            }
        )
    return pd.DataFrame(rows)


def _shielding_shift(shielding: pd.DataFrame) -> pd.DataFrame:
    row = shielding.loc[np.isclose(shielding["attenuation_strength_min"], 1.0)].iloc[0]
    return pd.DataFrame(
        [
            {
                "observable": label,
                "median_log10_shift": float(row[f"{obs}_median_log10_shift"]),
                "p90_log10_shift": float(row[f"{obs}_p90_log10_shift"]),
            }
            for obs, label in zip(OBSERVABLES, OBS_LABELS)
        ]
    )


def _radius_slope(radius_response: pd.DataFrame) -> pd.DataFrame:
    return (
        radius_response.groupby("model")
        .agg(
            median_radius_frequency_slope=("log_radius_vs_log_frequency_slope", "median"),
            median_mean_radius_um=("median_mean_radius_um", "median"),
        )
        .reset_index()
    )


def _energy_active_shift(no_energy_shift: pd.DataFrame) -> pd.DataFrame:
    return (
        no_energy_shift[no_energy_shift["subset"] == "budget_active"][
            ["observable_label", "rows", "median_log10_shift", "p90_log10_shift", "mean_abs_log10_shift"]
        ]
        .rename(columns={"observable_label": "observable"})
        .reset_index(drop=True)
    )


def _threshold_active_shift(threshold_shift: pd.DataFrame) -> pd.DataFrame:
    return (
        threshold_shift[threshold_shift["subset"] == "threshold_active"][
            ["observable_label", "rows", "median_log10_shift", "p10_log10_shift", "mean_abs_log10_shift"]
        ]
        .rename(columns={"observable_label": "observable", "p10_log10_shift": "tail_log10_shift"})
        .reset_index(drop=True)
    )


def _constraint_active_shift(energy_shift: pd.DataFrame, threshold_shift: pd.DataFrame) -> pd.DataFrame:
    energy = energy_shift.copy()
    energy["ablation"] = "no_energy"
    energy = energy.rename(columns={"p90_log10_shift": "tail_log10_shift"})
    threshold = threshold_shift.copy()
    threshold["ablation"] = "threshold_constraint"
    return pd.concat([energy, threshold], ignore_index=True)


def _mechanism_fraction_impact(
    state_fraction: pd.DataFrame,
    radius_fraction: pd.DataFrame,
    no_energy_state: pd.DataFrame,
    no_energy_radius: pd.DataFrame,
    threshold_state: pd.DataFrame,
    threshold_radius: pd.DataFrame,
) -> pd.DataFrame:
    rows = []
    for _, row in state_fraction.iterrows():
        rows.append({"ablation": row["ablation"], "metric": "state fraction MAE", "value": row["state_fraction_mae"]})
    for _, row in radius_fraction.iterrows():
        rows.append(
            {
                "ablation": row["ablation"],
                "metric": "radius-state fraction MAE",
                "value": row["radius_state_fraction_mae"],
            }
        )
    rows.append(
        {
            "ablation": "no_energy",
            "metric": "state fraction MAE",
            "value": float(no_energy_state["state_fraction_mae"].iloc[0]),
        }
    )
    rows.append(
        {
            "ablation": "no_energy",
            "metric": "radius-state fraction MAE",
            "value": float(no_energy_radius["radius_state_fraction_mae"].iloc[0]),
        }
    )
    rows.append(
        {
            "ablation": "threshold_constraint",
            "metric": "state fraction MAE",
            "value": float(threshold_state["state_fraction_mae"].iloc[0]),
        }
    )
    rows.append(
        {
            "ablation": "threshold_constraint",
            "metric": "radius-state fraction MAE",
            "value": float(threshold_radius["radius_state_fraction_mae"].iloc[0]),
        }
    )
    return pd.DataFrame(rows)


def _internal_validation_summary_table(
    *,
    baseline: pd.DataFrame,
    mechanism_macro: pd.DataFrame,
    mechanism_corr: pd.DataFrame,
    state_fraction: pd.DataFrame,
    radius_fraction: pd.DataFrame,
    radius_response: pd.DataFrame,
    no_energy_macro: pd.DataFrame,
    no_energy_shift: pd.DataFrame,
    no_energy_state: pd.DataFrame,
    no_energy_radius: pd.DataFrame,
    no_energy_corr: pd.DataFrame,
    threshold_macro: pd.DataFrame,
    threshold_shift: pd.DataFrame,
    threshold_state: pd.DataFrame,
    threshold_radius: pd.DataFrame,
    threshold_corr: pd.DataFrame,
) -> pd.DataFrame:
    rows = []
    labels = _labels()
    for _, row in baseline.iterrows():
        rows.append(
            {
                "category": "predictive baseline",
                "entry": labels[row["model"]],
                "primary_metric": "test observable log10 MAE",
                "primary_value": float(row["obs_log10_mae_mean"]),
                "secondary_metric": "correlation distance",
                "secondary_value": float(row["corr_frobenius_distance"]),
                "interpretation": row["notes"],
                "source": row["source"],
            }
        )

    corr_lookup = mechanism_corr.set_index("model")
    state_lookup = state_fraction.set_index("ablation")
    radius_lookup = radius_fraction.set_index("ablation")
    slope_lookup = _radius_slope(radius_response).set_index("model")
    for _, row in mechanism_macro.iterrows():
        ablation = row["ablation"]
        rows.append(
            {
                "category": "mechanism ablation",
                "entry": labels[ablation],
                "primary_metric": "mean paired observable log10 MAE",
                "primary_value": float(np.mean([row[f"{obs}_paired_log10_mae"] for obs in OBSERVABLES])),
                "secondary_metric": "state / radius-state fraction MAE",
                "secondary_value": (
                    f"{state_lookup.loc[ablation, 'state_fraction_mae']:.4g} / "
                    f"{radius_lookup.loc[ablation, 'radius_state_fraction_mae']:.4g}"
                ),
                "interpretation": _mechanism_interpretation(ablation, row, slope_lookup),
                "source": "results/ablations/mechanism_v1",
            }
        )
        rows[-1]["correlation_distance_to_full"] = float(corr_lookup.loc[ablation, "corr_frobenius_distance_to_full"])

    no_energy = no_energy_macro.iloc[0]
    active = no_energy_shift[no_energy_shift["subset"] == "budget_active"].set_index("observable_label")
    rows.append(
        {
            "category": "mechanism ablation",
            "entry": "No energy cap",
            "primary_metric": "budget-active fraction",
            "primary_value": float(no_energy["budget_active_fraction"]),
            "secondary_metric": "active median log10 shift SL/OH/H2O2/KI",
            "secondary_value": (
                f"{active.loc['SL', 'median_log10_shift']:.3f} / "
                f"{active.loc['OH', 'median_log10_shift']:.3f} / "
                f"{active.loc['H2O2', 'median_log10_shift']:.3f} / "
                f"{active.loc['KI', 'median_log10_shift']:.3f}"
            ),
            "interpretation": (
                "Energy cap constrains observable magnitudes in 19.17% of worlds; "
                "v1 uniform scaling leaves latent fractions unchanged."
            ),
            "source": "results/ablations/no_energy",
            "correlation_distance_to_full": float(no_energy_corr["corr_frobenius_distance"].iloc[0]),
            "state_fraction_mae": float(no_energy_state["state_fraction_mae"].iloc[0]),
            "radius_state_fraction_mae": float(no_energy_radius["radius_state_fraction_mae"].iloc[0]),
        }
    )

    threshold = threshold_macro.iloc[0]
    threshold_active = threshold_shift[threshold_shift["subset"] == "threshold_active"].set_index("observable_label")
    rows.append(
        {
            "category": "mechanism constraint",
            "entry": "Threshold gate",
            "primary_metric": "threshold-active fraction",
            "primary_value": float(threshold["threshold_active_fraction"]),
            "secondary_metric": "active median log10 shift SL/OH/H2O2/KI",
            "secondary_value": (
                f"{threshold_active.loc['SL', 'median_log10_shift']:.3f} / "
                f"{threshold_active.loc['OH', 'median_log10_shift']:.3f} / "
                f"{threshold_active.loc['H2O2', 'median_log10_shift']:.3f} / "
                f"{threshold_active.loc['KI', 'median_log10_shift']:.3f}"
            ),
            "interpretation": (
                "Soft threshold gate selectively suppresses s2/s3/s4 and changes latent composition; "
                "it is not a calibrated reactor threshold."
            ),
            "source": "results/ablations/threshold_constraint",
            "correlation_distance_to_full": float(threshold_corr["corr_frobenius_distance"].iloc[0]),
            "state_fraction_mae": float(threshold_state["state_fraction_mae"].iloc[0]),
            "radius_state_fraction_mae": float(threshold_radius["radius_state_fraction_mae"].iloc[0]),
        }
    )
    return pd.DataFrame(rows)


def _mechanism_interpretation(ablation: str, row: pd.Series, slope_lookup: pd.DataFrame) -> str:
    if ablation == "no_shielding":
        return (
            "Removing shielding increases effective high-density response, especially in high-attenuation/high-pressure subsets."
        )
    if ablation == "fixed_distribution":
        full_slope = slope_lookup.loc["full", "median_radius_frequency_slope"]
        fixed_slope = slope_lookup.loc["fixed_distribution", "median_radius_frequency_slope"]
        return f"Fixed radius priors suppress the radius-frequency response ({full_slope:.3f} to {fixed_slope:.3f})."
    return "Mechanism ablation."


def _plot_figure(
    *,
    baseline: pd.DataFrame,
    corr: pd.DataFrame,
    latent: pd.DataFrame,
    mechanism_impact: pd.DataFrame,
    shielding: pd.DataFrame,
    radius_response: pd.DataFrame,
    radius_fraction: pd.DataFrame,
    constraint_shift: pd.DataFrame,
    fraction_impact: pd.DataFrame,
    path_png: Path,
    path_pdf: Path,
) -> None:
    fig, axes = plt.subplots(2, 4, figsize=(18.2, 8.2), constrained_layout=True)
    colors = _colors()
    labels = _labels()

    _bar_panel(
        axes[0, 0],
        baseline["model"],
        baseline["obs_log10_mae_mean"],
        colors,
        labels,
        ylabel="test log10 MAE",
        title="A  Observable prediction",
    )
    _bar_panel(
        axes[0, 1],
        corr["model"],
        corr["corr_frobenius_distance"],
        colors,
        labels,
        ylabel="corr. matrix distance",
        title="B  Correlation structure",
    )
    _latent_panel(axes[0, 2], latent, colors)
    _mechanism_panel(axes[0, 3], mechanism_impact, colors, labels)
    _shielding_panel(axes[1, 0], _shielding_shift(shielding))
    _radius_panel(axes[1, 1], _radius_slope(radius_response), radius_fraction, colors, labels)
    _constraint_shift_panel(axes[1, 2], constraint_shift, colors, labels)
    _fraction_panel(axes[1, 3], fraction_impact, colors, labels)

    fig.suptitle("Internal validation and mechanism ablations", fontsize=14)
    fig.savefig(path_png, dpi=220)
    fig.savefig(path_pdf)
    plt.close(fig)


def _bar_panel(ax, keys, values, colors, labels, ylabel: str, title: str) -> None:
    x = np.arange(len(keys))
    ax.bar(x, values, color=[colors.get(k, "#777777") for k in keys], width=0.72)
    ax.set_xticks(x)
    ax.set_xticklabels([labels.get(k, k) for k in keys], rotation=25, ha="right")
    ax.set_ylabel(ylabel)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)
    for i, value in enumerate(values):
        ax.text(i, value, f"{value:.3g}", ha="center", va="bottom", fontsize=8)


def _latent_panel(ax, latent: pd.DataFrame, colors: dict) -> None:
    names = ["LABP\nstate", "R-bin\nstate", "R-bin\nradius-state"]
    values = latent["value"].to_numpy(dtype=float)
    keys = latent["model"].tolist()
    ax.bar(np.arange(len(values)), values, color=[colors.get(k, "#777777") for k in keys], width=0.65)
    ax.set_xticks(np.arange(len(values)))
    ax.set_xticklabels(names)
    ax.set_ylabel("fraction MAE")
    ax.set_title("C  Latent decomposition", loc="left", fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)
    for i, value in enumerate(values):
        ax.text(i, value, f"{value:.4f}", ha="center", va="bottom", fontsize=8)


def _mechanism_panel(ax, frame: pd.DataFrame, colors: dict, labels: dict) -> None:
    obs = OBS_LABELS
    ablations = ["no_shielding", "fixed_distribution", "no_energy", "threshold_constraint"]
    width = 0.19
    x = np.arange(len(obs))
    offsets = [-1.5 * width, -0.5 * width, 0.5 * width, 1.5 * width]
    for offset, ablation in zip(offsets, ablations):
        group = frame[frame["ablation"] == ablation].set_index("observable").loc[obs]
        ax.bar(
            x + offset,
            group["paired_log10_mae"],
            width=width,
            label=labels[ablation],
            color=colors[ablation],
        )
    ax.set_xticks(x)
    ax.set_xticklabels(obs)
    ax.set_ylabel("paired log10 MAE")
    ax.set_title("D  Mechanism ablation impact", loc="left", fontweight="bold")
    ax.legend(fontsize=8)
    ax.grid(True, axis="y", alpha=0.25)


def _shielding_panel(ax, frame: pd.DataFrame) -> None:
    x = np.arange(len(frame))
    ax.bar(x, frame["median_log10_shift"], color="#b37a2a", width=0.65, label="median")
    ax.scatter(x, frame["p90_log10_shift"], color="black", s=28, label="p90")
    ax.axhline(0.0, color="black", linewidth=1, alpha=0.45)
    ax.set_xticks(x)
    ax.set_xticklabels(frame["observable"])
    ax.set_ylabel("no-shielding log10 shift")
    ax.set_title("E  High attenuation, high pressure", loc="left", fontweight="bold")
    ax.legend(fontsize=8)
    ax.grid(True, axis="y", alpha=0.25)


def _radius_panel(ax, slope: pd.DataFrame, radius_fraction: pd.DataFrame, colors: dict, labels: dict) -> None:
    order = ["full", "no_shielding", "fixed_distribution"]
    slope = slope.set_index("model").loc[order].reset_index()
    x = np.arange(len(order))
    ax.bar(x, slope["median_radius_frequency_slope"], color=[colors[k] for k in order], width=0.65)
    ax.axhline(0.0, color="black", linewidth=1, alpha=0.45)
    ax.set_xticks(x)
    ax.set_xticklabels([labels[k] for k in order], rotation=20, ha="right")
    ax.set_ylabel("median d log R / d log f")
    ax.set_title("F  Radius-frequency response", loc="left", fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)
    fixed = radius_fraction[radius_fraction["ablation"] == "fixed_distribution"]["radius_state_fraction_mae"].iloc[0]
    no_shield = radius_fraction[radius_fraction["ablation"] == "no_shielding"]["radius_state_fraction_mae"].iloc[0]
    ax.text(
        0.02,
        0.04,
        f"radius-state MAE\nNo shielding: {no_shield:.4f}\nFixed: {fixed:.4f}",
        transform=ax.transAxes,
        fontsize=8,
        bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "#bbbbbb"},
    )


def _constraint_shift_panel(ax, frame: pd.DataFrame, colors: dict, labels: dict) -> None:
    obs = OBS_LABELS
    ablations = ["no_energy", "threshold_constraint"]
    width = 0.34
    x = np.arange(len(obs))
    offsets = [-width / 2, width / 2]
    for offset, ablation in zip(offsets, ablations):
        group = frame[frame["ablation"] == ablation].set_index("observable").loc[obs]
        ax.bar(
            x + offset,
            group["median_log10_shift"],
            width=width,
            label=labels[ablation],
            color=colors[ablation],
        )
        ax.scatter(x + offset, group["tail_log10_shift"], color="black", s=18)
    ax.axhline(0.0, color="black", linewidth=1, alpha=0.45)
    ax.set_xticks(x)
    ax.set_xticklabels(obs)
    ax.set_ylabel("active-row median log10 shift")
    ax.set_title("G  Constraint-active worlds", loc="left", fontweight="bold")
    ax.legend(fontsize=8)
    ax.grid(True, axis="y", alpha=0.25)
    ax.text(
        0.02,
        0.94,
        "black dots: p90 for no-energy,\np10 for threshold",
        transform=ax.transAxes,
        fontsize=8,
        va="top",
        bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "#bbbbbb"},
    )


def _fraction_panel(ax, frame: pd.DataFrame, colors: dict, labels: dict) -> None:
    ablations = ["no_shielding", "fixed_distribution", "no_energy", "threshold_constraint"]
    metrics = ["state fraction MAE", "radius-state fraction MAE"]
    width = 0.34
    x = np.arange(len(ablations))
    for offset, metric, hatch in [(-width / 2, metrics[0], ""), (width / 2, metrics[1], "//")]:
        values = (
            frame[frame["metric"] == metric]
            .set_index("ablation")
            .loc[ablations]["value"]
            .to_numpy(dtype=float)
        )
        bars = ax.bar(
            x + offset,
            values,
            width=width,
            label=metric.replace(" fraction", ""),
            color=[colors[a] for a in ablations],
            hatch=hatch,
            alpha=0.9,
        )
        for bar, value in zip(bars, values):
            label = f"{value:.2e}" if value < 1.0e-4 else f"{value:.3f}"
            ax.text(bar.get_x() + bar.get_width() / 2, value, label, ha="center", va="bottom", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels([labels[a] for a in ablations], rotation=20, ha="right")
    ax.set_ylabel("fraction MAE")
    ax.set_title("H  Latent composition impact", loc="left", fontweight="bold")
    ax.legend(fontsize=8)
    ax.grid(True, axis="y", alpha=0.25)


def _write_caption(
    path: Path,
    baseline: pd.DataFrame,
    latent: pd.DataFrame,
    radius_response: pd.DataFrame,
    radius_fraction: pd.DataFrame,
    no_energy_macro: pd.DataFrame,
    threshold_macro: pd.DataFrame,
    constraint_shift: pd.DataFrame,
    fraction_impact: pd.DataFrame,
) -> None:
    scalar = baseline[baseline["model"] == "single_scalar_activity"].iloc[0]
    radius = baseline[baseline["model"] == "radius_binned_labp_v1"].iloc[0]
    tree = baseline[baseline["model"] == "hgb_pi_like"].iloc[0]
    single_bubble = baseline[baseline["model"] == "single_bubble_representative"].iloc[0]
    fixed_slope = _radius_slope(radius_response).set_index("model").loc["fixed_distribution", "median_radius_frequency_slope"]
    full_slope = _radius_slope(radius_response).set_index("model").loc["full", "median_radius_frequency_slope"]
    fixed_mae = radius_fraction[radius_fraction["ablation"] == "fixed_distribution"]["radius_state_fraction_mae"].iloc[0]
    no_energy = no_energy_macro.iloc[0]
    threshold = threshold_macro.iloc[0]
    active = constraint_shift.set_index(["ablation", "observable"])
    composition = fraction_impact.set_index(["ablation", "metric"])
    notes = [
        "# Figure 6 Notes",
        "",
        "Draft caption: Internal validation and mechanism ablations for LABP v1.",
        "Panels A-B compare observable prediction and correlation-structure recovery across state-resolved LABP, radius-binned LABP, direct MLP, the best tree baseline, a one-dimensional activity bottleneck, and a representative single-bubble baseline.",
        "Panels C-H summarize latent reconstruction and mechanism ablations for shielding, dynamic radius distributions, the idealized energy budget, and the formal soft threshold gate.",
        "",
        "Key values:",
        f"- Radius-binned LABP test observable log10 MAE mean: {radius['obs_log10_mae_mean']:.3f}.",
        f"- Best tree baseline test observable log10 MAE mean: {tree['obs_log10_mae_mean']:.3f}.",
        f"- Single-scalar activity test observable log10 MAE mean: {scalar['obs_log10_mae_mean']:.3f}.",
        f"- Representative single-bubble test observable log10 MAE mean: {single_bubble['obs_log10_mae_mean']:.3f}.",
        f"- Full radius-frequency slope: {full_slope:.3f}; fixed-distribution slope: {fixed_slope:.3f}.",
        f"- Fixed-distribution radius-state MAE vs full: {fixed_mae:.4f}.",
        f"- Energy cap active fraction: {no_energy['budget_active_fraction']:.3f}.",
        f"- No-energy active median log10 shifts: SL {active.loc[('no_energy', 'SL'), 'median_log10_shift']:.3f}, OH {active.loc[('no_energy', 'OH'), 'median_log10_shift']:.3f}, H2O2 {active.loc[('no_energy', 'H2O2'), 'median_log10_shift']:.3f}, KI {active.loc[('no_energy', 'KI'), 'median_log10_shift']:.3f}.",
        f"- No-energy state-fraction MAE: {composition.loc[('no_energy', 'state fraction MAE'), 'value']:.2e}; radius-state MAE: {composition.loc[('no_energy', 'radius-state fraction MAE'), 'value']:.2e}.",
        f"- Threshold-active fraction: {threshold['threshold_active_fraction']:.3f}.",
        f"- Threshold-active median log10 shifts: SL {active.loc[('threshold_constraint', 'SL'), 'median_log10_shift']:.3f}, OH {active.loc[('threshold_constraint', 'OH'), 'median_log10_shift']:.3f}, H2O2 {active.loc[('threshold_constraint', 'H2O2'), 'median_log10_shift']:.3f}, KI {active.loc[('threshold_constraint', 'KI'), 'median_log10_shift']:.3f}.",
        f"- Threshold state-fraction MAE: {composition.loc[('threshold_constraint', 'state fraction MAE'), 'value']:.3f}; radius-state MAE: {composition.loc[('threshold_constraint', 'radius-state fraction MAE'), 'value']:.4f}.",
        "",
    ]
    path.write_text("\n".join(notes), encoding="utf-8")


def _colors() -> dict[str, str]:
    return {
        "state_resolved_labp_v1": "#3267a8",
        "radius_binned_labp_v1": "#2f8f5b",
        "direct_mlp": "#8a8f98",
        "hgb_pi_like": "#6d7894",
        "single_scalar_activity": "#b35b45",
        "single_bubble_representative": "#755c48",
        "no_states_direct_mlp": "#8a8f98",
        "no_shielding": "#b37a2a",
        "fixed_distribution": "#8e4f9e",
        "no_energy": "#c05a4a",
        "threshold_constraint": "#4c8f8f",
        "full": "#3267a8",
    }


def _labels() -> dict[str, str]:
    return {
        "state_resolved_labp_v1": "LABP",
        "radius_binned_labp_v1": "LABP + R bins",
        "direct_mlp": "Direct MLP",
        "hgb_pi_like": "Tree/Pi",
        "single_scalar_activity": "Single scalar",
        "single_bubble_representative": "Single bubble",
        "no_states_direct_mlp": "No states",
        "no_shielding": "No shielding",
        "fixed_distribution": "Fixed distribution",
        "no_energy": "No energy cap",
        "threshold_constraint": "Threshold gate",
        "full": "Full",
    }


if __name__ == "__main__":
    main()

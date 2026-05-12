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
    outdir = ROOT / "results/figures/fig6_internal_validation_ablation_v1"
    outdir.mkdir(parents=True, exist_ok=True)
    figure_png = ROOT / "figures/draft/Fig6_internal_validation_ablation_v1.png"
    figure_pdf = ROOT / "figures/draft/Fig6_internal_validation_ablation_v1.pdf"
    figure_png.parent.mkdir(parents=True, exist_ok=True)

    closure = _closure_summary()
    corr = _closure_corr_summary()
    latent = _latent_summary()
    macro = pd.read_csv(ROOT / "results/ablations/mechanism_v1/paired_macro_metrics.csv")
    shielding = pd.read_csv(ROOT / "results/ablations/mechanism_v1/no_shielding_high_attenuation_metrics.csv")
    radius_response = pd.read_csv(ROOT / "results/ablations/mechanism_v1/radius_frequency_response.csv")
    radius_fraction = pd.read_csv(ROOT / "results/ablations/mechanism_v1/radius_fraction_metrics.csv")

    closure.to_csv(outdir / "panel_a_closure_error.csv", index=False)
    corr.to_csv(outdir / "panel_b_correlation_error.csv", index=False)
    latent.to_csv(outdir / "panel_c_latent_error.csv", index=False)
    _mechanism_observable_mae(macro).to_csv(outdir / "panel_d_mechanism_observable_mae.csv", index=False)
    _shielding_shift(shielding).to_csv(outdir / "panel_e_no_shielding_shift.csv", index=False)
    _radius_slope(radius_response).to_csv(outdir / "panel_f_radius_slope.csv", index=False)
    radius_fraction.to_csv(outdir / "mechanism_radius_fraction_metrics.csv", index=False)

    _plot_figure(
        closure=closure,
        corr=corr,
        latent=latent,
        macro=macro,
        shielding=shielding,
        radius_response=radius_response,
        radius_fraction=radius_fraction,
        path_png=figure_png,
        path_pdf=figure_pdf,
    )
    _write_caption(outdir / "caption_and_notes.md", closure, corr, latent, macro, shielding, radius_response, radius_fraction)
    print(f"Wrote {figure_png}")
    print(f"Wrote {figure_pdf}")
    print(f"Wrote {outdir}")


def _closure_summary() -> pd.DataFrame:
    base = pd.read_csv(ROOT / "results/ablations/labp_closure_v1_summary/model_comparison.csv")
    radius = pd.read_csv(ROOT / "results/labp/labp_closure_v1_radius/metrics.csv")
    radius_test = radius[radius["split"] == "test"].iloc[0].to_dict()
    radius_row = {
        "model": "radius_binned_labp_v1",
        "rows": radius_test["rows"],
        "obs_log10_mae_mean": radius_test["obs_log10_mae_mean"],
        "obs_log10_rmse_mean": radius_test["obs_log10_rmse_mean"],
        "obs_r2_mean": radius_test["obs_r2_mean"],
        "state_fraction_mae_mean": radius_test["state_fraction_mae_mean"],
        "state_kl_mean": radius_test["state_kl_mean"],
    }
    frame = pd.concat([base, pd.DataFrame([radius_row])], ignore_index=True)
    order = ["state_resolved_labp_v1", "radius_binned_labp_v1", "no_states_direct_mlp", "single_scalar_activity"]
    frame["order"] = frame["model"].map({name: idx for idx, name in enumerate(order)})
    return frame.sort_values("order").drop(columns=["order"]).reset_index(drop=True)


def _closure_corr_summary() -> pd.DataFrame:
    base = pd.read_csv(ROOT / "results/ablations/labp_closure_v1_summary/correlation_comparison.csv")
    radius_distance = _prediction_corr_distance(ROOT / "results/labp/labp_closure_v1_radius/predictions_test.csv")
    radius_row = {
        "model": "radius_binned_labp_v1",
        "corr_frobenius_distance": radius_distance["corr_frobenius_distance"],
        "corr_mean_abs_error": radius_distance["corr_mean_abs_error"],
    }
    frame = pd.concat([base, pd.DataFrame([radius_row])], ignore_index=True)
    order = ["state_resolved_labp_v1", "radius_binned_labp_v1", "no_states_direct_mlp", "single_scalar_activity"]
    frame["order"] = frame["model"].map({name: idx for idx, name in enumerate(order)})
    return frame.sort_values("order").drop(columns=["order"]).reset_index(drop=True)


def _prediction_corr_distance(predictions_path: Path) -> dict[str, float]:
    frame = pd.read_csv(predictions_path)
    true = frame[[f"{obs}_true_log10" for obs in OBSERVABLES]].to_numpy(dtype=float)
    pred = frame[[f"{obs}_pred_log10" for obs in OBSERVABLES]].to_numpy(dtype=float)
    true_corr = np.corrcoef(true, rowvar=False)
    pred_corr = np.corrcoef(pred, rowvar=False)
    return {
        "corr_frobenius_distance": float(np.linalg.norm(pred_corr - true_corr)),
        "corr_mean_abs_error": float(np.mean(np.abs(pred_corr - true_corr))),
    }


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


def _mechanism_observable_mae(macro: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, row in macro.iterrows():
        for obs, label in zip(OBSERVABLES, OBS_LABELS):
            rows.append(
                {
                    "ablation": row["ablation"],
                    "observable": label,
                    "paired_log10_mae": float(row[f"{obs}_paired_log10_mae"]),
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


def _plot_figure(
    closure: pd.DataFrame,
    corr: pd.DataFrame,
    latent: pd.DataFrame,
    macro: pd.DataFrame,
    shielding: pd.DataFrame,
    radius_response: pd.DataFrame,
    radius_fraction: pd.DataFrame,
    path_png: Path,
    path_pdf: Path,
) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(14, 8.2), constrained_layout=True)
    colors = {
        "state_resolved_labp_v1": "#3267a8",
        "radius_binned_labp_v1": "#2f8f5b",
        "no_states_direct_mlp": "#8a8f98",
        "single_scalar_activity": "#b35b45",
        "no_shielding": "#b37a2a",
        "fixed_distribution": "#8e4f9e",
        "full": "#3267a8",
    }
    labels = {
        "state_resolved_labp_v1": "LABP",
        "radius_binned_labp_v1": "LABP + R bins",
        "no_states_direct_mlp": "No states",
        "single_scalar_activity": "Single scalar",
        "no_shielding": "No shielding",
        "fixed_distribution": "Fixed distribution",
        "full": "Full",
    }

    _bar_panel(
        axes[0, 0],
        closure["model"],
        closure["obs_log10_mae_mean"],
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
    _latent_panel(axes[0, 2], latent, colors, labels)
    _mechanism_panel(axes[1, 0], _mechanism_observable_mae(macro), colors, labels)
    _shielding_panel(axes[1, 1], _shielding_shift(shielding))
    _radius_panel(axes[1, 2], _radius_slope(radius_response), radius_fraction, colors, labels)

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


def _latent_panel(ax, latent: pd.DataFrame, colors: dict, labels: dict) -> None:
    names = [
        "LABP\nstate",
        "R-bin\nstate",
        "R-bin\nradius-state",
    ]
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
    width = 0.34
    x = np.arange(len(obs))
    for offset, ablation in [(-width / 2, "no_shielding"), (width / 2, "fixed_distribution")]:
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
    ax.set_ylabel("paired log10 MAE vs full")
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
    ax.bar(
        x,
        slope["median_radius_frequency_slope"],
        color=[colors[k] for k in order],
        width=0.65,
    )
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


def _write_caption(
    path: Path,
    closure: pd.DataFrame,
    corr: pd.DataFrame,
    latent: pd.DataFrame,
    macro: pd.DataFrame,
    shielding: pd.DataFrame,
    radius_response: pd.DataFrame,
    radius_fraction: pd.DataFrame,
) -> None:
    scalar = closure[closure["model"] == "single_scalar_activity"].iloc[0]
    radius = closure[closure["model"] == "radius_binned_labp_v1"].iloc[0]
    fixed_slope = _radius_slope(radius_response).set_index("model").loc["fixed_distribution", "median_radius_frequency_slope"]
    full_slope = _radius_slope(radius_response).set_index("model").loc["full", "median_radius_frequency_slope"]
    fixed_mae = radius_fraction[radius_fraction["ablation"] == "fixed_distribution"]["radius_state_fraction_mae"].iloc[0]
    notes = [
        "# Figure 6 Notes",
        "",
        "Draft caption: Internal validation and mechanism ablations for LABP v1.",
        "Panels A-B compare observable prediction and correlation-structure recovery across state-resolved LABP, radius-binned LABP, no-state direct prediction, and a one-dimensional activity bottleneck.",
        "Panels C-F summarize latent reconstruction and mechanism ablations for shielding and dynamic radius distributions.",
        "",
        "Key values:",
        f"- Radius-binned LABP test observable log10 MAE mean: {radius['obs_log10_mae_mean']:.3f}.",
        f"- Single-scalar activity test observable log10 MAE mean: {scalar['obs_log10_mae_mean']:.3f}.",
        f"- Full radius-frequency slope: {full_slope:.3f}; fixed-distribution slope: {fixed_slope:.3f}.",
        f"- Fixed-distribution radius-state MAE vs full: {fixed_mae:.4f}.",
        "",
    ]
    path.write_text("\n".join(notes), encoding="utf-8")


if __name__ == "__main__":
    main()

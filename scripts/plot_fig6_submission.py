"""Build submission-oriented Figure 6.

The original Figure 6 v3 collected many diagnostics in one dense panel. This
submission version emphasizes the reviewer-facing logic:

1. direct predictors versus population models versus state-resolved LABP;
2. single-scalar bottlenecks as information-loss controls;
3. grouped / out-of-prior validation rather than only random held-out worlds;
4. a compact mechanism-ablation summary.
"""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    outdir = ROOT / "results/figures/fig6_internal_validation_submission"
    outdir.mkdir(parents=True, exist_ok=True)
    figure_png = ROOT / "figures/draft/Fig6_internal_validation_submission.png"
    figure_pdf = ROOT / "figures/draft/Fig6_internal_validation_submission.pdf"
    figure_png.parent.mkdir(parents=True, exist_ok=True)

    model_summary = build_model_summary()
    latent_summary = build_latent_summary(model_summary)
    scalar_summary = build_scalar_summary()
    grouped = pd.read_csv(ROOT / "results/labp/grouped_validation/grouped_validation_summary.csv")
    grouped_summary = summarize_grouped(grouped)
    mechanism = build_mechanism_summary()

    model_summary.to_csv(outdir / "panel_a_model_family_summary.csv", index=False)
    latent_summary.to_csv(outdir / "panel_b_latent_error_summary.csv", index=False)
    scalar_summary.to_csv(outdir / "panel_c_scalar_bottleneck_summary.csv", index=False)
    grouped.to_csv(outdir / "panel_d_grouped_validation_folds.csv", index=False)
    grouped_summary.to_csv(outdir / "panel_d_e_grouped_validation_summary.csv", index=False)
    mechanism.to_csv(outdir / "panel_f_mechanism_summary.csv", index=False)

    plot_figure(
        model_summary=model_summary,
        latent_summary=latent_summary,
        scalar_summary=scalar_summary,
        grouped=grouped,
        grouped_summary=grouped_summary,
        mechanism=mechanism,
        path_png=figure_png,
        path_pdf=figure_pdf,
    )
    write_notes(outdir / "caption_and_notes.md", model_summary, grouped_summary, mechanism)
    print(f"Wrote {figure_png}")
    print(f"Wrote {figure_pdf}")
    print(f"Wrote {outdir}")


def build_model_summary() -> pd.DataFrame:
    baselines = pd.read_csv(ROOT / "results/baselines/summary.csv")
    major = pd.read_csv(ROOT / "results/ablations/major_revision_baselines/summary.csv")
    integrated = pd.read_csv(ROOT / "results/labp/labp_integrated_head_v1/comparison_to_joint_v1.csv")
    int_row = integrated[integrated["model"].eq("integrated_head_v1")].iloc[0]

    rows = []
    rows.append(row_from_baseline(baselines, "direct_mlp", "Direct\nMLP", "direct predictor", "Direct"))
    rows.append(row_from_baseline(baselines, "hgb_pi_like", "Dim.-group\ntree", "direct predictor", "Direct"))
    rows.append(row_from_baseline(baselines, "single_bubble_representative", "Rep.\nbubble", "single-bubble", "Single bubble"))
    radius_no_state = major[major["model"].eq("Radius no-state")].iloc[0]
    rows.append(
        {
            "model_id": "radius_no_state",
            "label": "Radius-only\nno-state",
            "family": "population without states",
            "family_short": "Population no-state",
            "obs_log10_mae_mean": float(radius_no_state["obs_log10_mae_mean"]),
            "observable_corr_distance": float(radius_no_state["observable_corr_distance"]),
            "has_state_decomposition": False,
            "note": "12 radius bins but collapsed state dimension",
        }
    )
    rows.append(row_from_baseline(baselines, "radius_binned_labp_v1", "LABP\nR-state", "state-resolved LABP", "State LABP"))
    rows.append(
        {
            "model_id": "integrated_head_v1",
            "label": "Integrated\nhead",
            "family": "state-resolved LABP",
            "family_short": "State LABP",
            "obs_log10_mae_mean": float(int_row["obs_log10_mae_mean"]),
            "observable_corr_distance": float(int_row["observable_corr_distance"]),
            "has_state_decomposition": True,
            "note": "observables computed from predicted radius-state fractions",
        }
    )
    return pd.DataFrame(rows)


def row_from_baseline(
    baselines: pd.DataFrame,
    model_id: str,
    label: str,
    family: str,
    family_short: str,
) -> dict:
    row = baselines[baselines["model"].eq(model_id)].iloc[0]
    return {
        "model_id": model_id,
        "label": label,
        "family": family,
        "family_short": family_short,
        "obs_log10_mae_mean": float(row["obs_log10_mae_mean"]),
        "observable_corr_distance": float(row["corr_frobenius_distance"]),
        "has_state_decomposition": bool(row["has_latent_decomposition"]),
        "note": row["notes"],
    }


def build_latent_summary(model_summary: pd.DataFrame) -> pd.DataFrame:
    joint = pd.read_csv(ROOT / "results/labp/labp_closure_v1_radius/metrics.csv")
    joint_test = joint[joint["split"].eq("test")].iloc[0]
    integrated = pd.read_csv(ROOT / "results/labp/labp_integrated_head_v1/metrics.csv")
    int_test = integrated[integrated["split"].eq("test")].iloc[0]
    radius_no_state = pd.read_csv(ROOT / "results/ablations/radius_no_state/labp_closure_v1_radius/metrics.csv")
    radius_test = radius_no_state[radius_no_state["split"].eq("test")].iloc[0]
    rows = [
        {
            "model": "Radius-only no-state",
            "metric": "radius fraction MAE",
            "value": float(radius_test["radius_fraction_mae_mean"]),
        },
        {
            "model": "LABP radius-state",
            "metric": "state fraction MAE",
            "value": float(joint_test["state_fraction_mae_mean"]),
        },
        {
            "model": "LABP radius-state",
            "metric": "radius-state MAE",
            "value": float(joint_test["radius_state_fraction_mae_mean"]),
        },
        {
            "model": "Integrated-head prototype",
            "metric": "state fraction MAE",
            "value": float(int_test["state_fraction_mae_mean"]),
        },
        {
            "model": "Integrated-head prototype",
            "metric": "radius-state MAE",
            "value": float(int_test["radius_state_fraction_mae_mean"]),
        },
    ]
    return pd.DataFrame(rows)


def build_scalar_summary() -> pd.DataFrame:
    major = pd.read_csv(ROOT / "results/ablations/major_revision_baselines/summary.csv")
    rows = []
    for model, label in [
        ("LABP radius-state", "LABP"),
        ("Scalar linear decoder", "Scalar\nlinear"),
        ("Scalar flexible decoder", "Scalar\nnonlinear"),
        ("Oracle PCA scalar", "Oracle\nPCA"),
    ]:
        row = major[major["model"].eq(model)].iloc[0]
        rows.append(
            {
                "model": model,
                "label": label,
                "obs_log10_mae_mean": float(row["obs_log10_mae_mean"]),
                "observable_corr_distance": float(row["observable_corr_distance"]),
                "kind": row["kind"],
            }
        )
    return pd.DataFrame(rows)


def summarize_grouped(grouped: pd.DataFrame) -> pd.DataFrame:
    labels = {
        "leave_frequency": "Leave frequency",
        "leave_reactor": "Leave reactor",
        "leave_nuclei": "Leave nuclei",
    }
    rows = []
    for fold_type, group in grouped.groupby("fold_type", sort=False):
        rows.append(
            {
                "fold_type": fold_type,
                "label": labels.get(fold_type, fold_type),
                "folds": int(len(group)),
                "test_rows_total": int(group["test_rows"].sum()),
                "obs_log10_mae_mean": float(group["obs_log10_mae_mean"].mean()),
                "obs_log10_mae_median": float(group["obs_log10_mae_mean"].median()),
                "obs_log10_mae_min": float(group["obs_log10_mae_mean"].min()),
                "obs_log10_mae_max": float(group["obs_log10_mae_mean"].max()),
                "state_fraction_mae_mean": float(group["state_fraction_mae_mean"].mean()),
                "radius_state_fraction_mae_mean": float(group["radius_state_fraction_mae_mean"].mean()),
                "observable_corr_distance_mean": float(group["observable_corr_distance"].mean()),
            }
        )
    return pd.DataFrame(rows)


def build_mechanism_summary() -> pd.DataFrame:
    source = ROOT / "results/figures/fig6_internal_validation_ablation_v3/internal_validation_summary_table.csv"
    if not source.exists():
        subprocess.run([sys.executable, str(ROOT / "scripts/plot_fig6_internal_validation.py")], check=True)
    full = pd.read_csv(source)
    entries = [
        "No shielding",
        "Fixed distribution",
        "No energy cap",
        "Threshold gate",
    ]
    selected = full[full["entry"].isin(entries)].copy()
    rows = []
    for _, row in selected.iterrows():
        primary_value = float(row["primary_value"])
        state_mae = np.nan
        radius_mae = np.nan
        if row["entry"] in {"No shielding", "Fixed distribution"}:
            secondary = str(row["secondary_value"]).split("/")
            if len(secondary) == 2:
                state_mae = float(secondary[0].strip())
                radius_mae = float(secondary[1].strip())
        else:
            state_mae = float(row.get("state_fraction_mae", np.nan))
            radius_mae = float(row.get("radius_state_fraction_mae", np.nan))
        rows.append(
            {
                "entry": row["entry"],
                "primary_metric": row["primary_metric"],
                "primary_value": primary_value,
                "state_fraction_mae": state_mae,
                "radius_state_fraction_mae": radius_mae,
                "interpretation": row["interpretation"],
            }
        )
    return pd.DataFrame(rows)


def plot_figure(
    *,
    model_summary: pd.DataFrame,
    latent_summary: pd.DataFrame,
    scalar_summary: pd.DataFrame,
    grouped: pd.DataFrame,
    grouped_summary: pd.DataFrame,
    mechanism: pd.DataFrame,
    path_png: Path,
    path_pdf: Path,
) -> None:
    plt.rcParams.update(
        {
            "font.size": 9,
            "axes.titlesize": 10,
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 8,
        }
    )
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 8.4), constrained_layout=True)
    palette = {
        "direct predictor": "#6b8fc7",
        "single-bubble": "#8c8c8c",
        "population without states": "#c58b3a",
        "state-resolved LABP": "#4f9a63",
        "scalar": "#b45a5a",
        "grouped": "#8064a2",
        "mechanism": "#5f7f8f",
    }
    panel_model_families(axes[0, 0], model_summary, palette)
    panel_latent_errors(axes[0, 1], latent_summary)
    panel_scalar_controls(axes[0, 2], scalar_summary, palette)
    panel_grouped_observable(axes[1, 0], grouped, grouped_summary)
    panel_grouped_latent(axes[1, 1], grouped_summary)
    panel_mechanisms(axes[1, 2], mechanism)
    fig.suptitle("Internal validation, grouped holdouts and key ablations", fontsize=13)
    fig.savefig(path_png, dpi=300, bbox_inches="tight", pad_inches=0.08)
    fig.savefig(path_pdf, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


def panel_model_families(ax, frame: pd.DataFrame, palette: dict) -> None:
    x = np.arange(len(frame))
    colors = [palette[row["family"]] for _, row in frame.iterrows()]
    ax.bar(x, frame["obs_log10_mae_mean"], color=colors, width=0.72)
    ax.set_xticks(x)
    ax.set_xticklabels(frame["label"], rotation=28, ha="right")
    ax.set_ylabel("log10 MAE")
    ax.set_title("A  Predictors grouped by role", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.set_ylim(0, float(frame["obs_log10_mae_mean"].max()) * 1.18)
    for i, value in enumerate(frame["obs_log10_mae_mean"]):
        ax.text(i, value + 0.035, f"{value:.3g}", ha="center", va="bottom", fontsize=7.5)
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=palette[key])
        for key in ["direct predictor", "single-bubble", "population without states", "state-resolved LABP"]
    ]
    ax.legend(
        handles,
        ["Direct", "Single bubble", "Population no-state", "State LABP"],
        frameon=False,
        loc="upper left",
    )


def panel_latent_errors(ax, frame: pd.DataFrame) -> None:
    colors = {
        "radius fraction MAE": "#c58b3a",
        "state fraction MAE": "#6b8fc7",
        "radius-state MAE": "#4f9a63",
    }
    labels = [
        "R-only\nradius",
        "LABP\nstate",
        "LABP\nR-state",
        "Integrated\nstate",
        "Integrated\nR-state",
    ]
    values = []
    bar_colors = []
    for _, row in frame.iterrows():
        values.append(float(row["value"]))
        bar_colors.append(colors[row["metric"]])
    x = np.arange(len(values))
    ax.bar(x, values, color=bar_colors, width=0.72)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("fraction MAE")
    ax.set_title("B  Latent decomposition errors", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.set_ylim(0, max(values) * 1.28)
    for i, value in enumerate(values):
        ax.text(i, value + max(values) * 0.03, f"{value:.4f}", ha="center", va="bottom", fontsize=7.5)
    handles = [plt.Rectangle((0, 0), 1, 1, color=colors[key]) for key in colors]
    ax.legend(handles, list(colors.keys()), frameon=False, loc="upper right", fontsize=7)


def panel_scalar_controls(ax, frame: pd.DataFrame, palette: dict) -> None:
    x = np.arange(len(frame))
    colors = ["#4f9a63"] + ["#b45a5a"] * (len(frame) - 1)
    ax.bar(x, frame["obs_log10_mae_mean"], color=colors, width=0.72)
    ax.set_xticks(x)
    ax.set_xticklabels(frame["label"])
    ax.set_ylabel("log10 MAE")
    ax.set_title("C  Scalar bottleneck controls", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.set_ylim(0, float(frame["obs_log10_mae_mean"].max()) * 1.18)
    for i, value in enumerate(frame["obs_log10_mae_mean"]):
        ax.text(i, value + 0.035, f"{value:.3g}", ha="center", va="bottom", fontsize=7.5)
    ax2 = ax.twinx()
    ax2.plot(x, frame["observable_corr_distance"], color="black", marker="o", linewidth=1.2)
    ax2.set_ylabel("corr. distance")
    ax2.tick_params(axis="y", labelsize=8)


def panel_grouped_observable(ax, grouped: pd.DataFrame, summary: pd.DataFrame) -> None:
    order = ["leave_frequency", "leave_reactor", "leave_nuclei"]
    labels = ["Leave\nfrequency", "Leave\nreactor", "Leave\nnuclei"]
    colors = ["#8064a2", "#9a7ab7", "#b39acb"]
    x = np.arange(len(order))
    means = [float(summary[summary["fold_type"].eq(kind)]["obs_log10_mae_mean"].iloc[0]) for kind in order]
    ax.bar(x, means, color=colors, width=0.58, alpha=0.85)
    rng = np.random.default_rng(20260513)
    for idx, kind in enumerate(order):
        values = grouped[grouped["fold_type"].eq(kind)]["obs_log10_mae_mean"].to_numpy(dtype=float)
        jitter = rng.uniform(-0.12, 0.12, size=len(values))
        ax.scatter(np.full(len(values), idx) + jitter, values, color="#2d2140", s=24, alpha=0.8, zorder=3)
    random_ref = float(pd.read_csv(ROOT / "results/labp/labp_closure_v1_radius/metrics.csv").query("split == 'test'")["obs_log10_mae_mean"].iloc[0])
    ax.axhline(random_ref, color="black", linestyle="--", linewidth=1, alpha=0.7)
    ax.text(0.02, random_ref + 0.05, "random split LABP", fontsize=7.5, ha="left", va="bottom")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("log10 MAE")
    ax.set_title("D  Block-split observable generalization", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.set_ylim(0, max(max(means), float(grouped["obs_log10_mae_mean"].max())) * 1.18)
    for i, value in enumerate(means):
        ax.text(i, value + 0.08, f"{value:.2f}", ha="center", va="bottom", fontsize=7.5)


def panel_grouped_latent(ax, summary: pd.DataFrame) -> None:
    order = ["leave_frequency", "leave_reactor", "leave_nuclei"]
    labels = ["Leave\nfrequency", "Leave\nreactor", "Leave\nnuclei"]
    x = np.arange(len(order))
    state = [float(summary[summary["fold_type"].eq(kind)]["state_fraction_mae_mean"].iloc[0]) for kind in order]
    radius = [float(summary[summary["fold_type"].eq(kind)]["radius_state_fraction_mae_mean"].iloc[0]) for kind in order]
    width = 0.34
    ax.bar(x - width / 2, state, width=width, color="#6b8fc7", label="state MAE")
    ax.bar(x + width / 2, radius, width=width, color="#4f9a63", label="radius-state MAE")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("fraction MAE")
    ax.set_title("E  Block-split latent generalization", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False)
    for i, value in enumerate(state):
        ax.text(i - width / 2, value + 0.0015, f"{value:.3f}", ha="center", va="bottom", fontsize=7.5)
    for i, value in enumerate(radius):
        ax.text(i + width / 2, value + 0.0015, f"{value:.3f}", ha="center", va="bottom", fontsize=7.5)


def panel_mechanisms(ax, mechanism: pd.DataFrame) -> None:
    labels = ["No\nshield", "Fixed\nR", "No\nenergy", "Threshold\ngate"]
    x = np.arange(len(labels))
    state = mechanism["state_fraction_mae"].to_numpy(dtype=float)
    radius = mechanism["radius_state_fraction_mae"].to_numpy(dtype=float)
    width = 0.34
    ax.bar(x - width / 2, state, width=width, color="#6b8fc7", label="state MAE")
    ax.bar(x + width / 2, radius, width=width, color="#4f9a63", label="radius-state MAE")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("fraction MAE")
    ax.set_title("F  Mechanism ablation summary", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, loc="lower left")
    primary_labels = []
    for _, row in mechanism.iterrows():
        if "fraction" in str(row["primary_metric"]):
            primary_labels.append(f"active\n{float(row['primary_value']):.2f}")
        else:
            primary_labels.append(f"obs\n{float(row['primary_value']):.2f}")
    ymax = max(float(np.nanmax(state)), float(np.nanmax(radius))) * 1.25
    ax.set_ylim(0, ymax)
    for i, label in enumerate(primary_labels):
        ax.text(i, ymax * 0.94, label, ha="center", va="top", fontsize=7.5)


def write_notes(path: Path, model_summary: pd.DataFrame, grouped_summary: pd.DataFrame, mechanism: pd.DataFrame) -> None:
    lines = [
        "# Figure 6 Submission Notes",
        "",
        "Figure 6 submission version separates predictive baselines, latent errors, scalar bottlenecks, grouped holdouts and mechanism diagnostics.",
        "",
        "## Panel A Model Families",
        "",
        model_summary.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Panel D/E Grouped Validation",
        "",
        grouped_summary.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Panel F Mechanism Summary",
        "",
        mechanism.to_markdown(index=False, floatfmt=".4g"),
        "",
        "Interpretation: random held-out virtual-world performance is an interpolation check. Leave-frequency, leave-reactor and leave-nuclei folds are out-of-prior/block-split diagnostics and are intentionally harder.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

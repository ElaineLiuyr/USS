"""Build submission-readability versions of the main diagnostic figures.

This script does not rerun simulations or training. It reads frozen tables and
creates simplified, larger-font figure variants for manuscript submission:

- Fig2: compact single-bubble feature phase maps.
- Fig3: compact state-partition maps.
- Fig6: baseline/grouped-holdout summary, with mechanism ablation moved to SI.
- Fig7: concise external consistency checks, with SCL proxy sensitivity moved to SI.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "figures" / "draft"
OUT_DIR = ROOT / "results" / "figures" / "submission_readability_v2"

STATE_NAMES = [
    "s0_low_activity",
    "s1_interfacial_ros",
    "s2_radical_producing",
    "s3_sl_active",
    "s4_over_hot_consuming",
]
STATE_LABELS = ["s0 low", "s1 interface", "s2 radical", "s3 SL", "s4 overheated"]
STATE_COLORS = ["#6c757d", "#1f9e89", "#e6ab02", "#386cb0", "#d95f02"]
STATE_TO_INDEX = {name: idx for idx, name in enumerate(STATE_NAMES)}


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    set_style()

    phase = pd.read_csv(ROOT / "data/single_bubble/phase_maps_multifrequency.csv")
    state_summary = pd.read_csv(ROOT / "results/states/phase_maps_multifrequency_state_counts.csv")
    plot_fig2_phase_maps(phase)
    plot_fig3_state_partition(phase, state_summary)
    plot_fig6_main()
    plot_fig6_mechanism_si()
    plot_fig7_main()
    plot_fig7_scl_sensitivity_si()
    write_notes()


def set_style() -> None:
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.titlesize": 11,
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 8.5,
            "figure.titlesize": 13,
            "axes.linewidth": 0.8,
        }
    )


def plot_fig2_phase_maps(phase: pd.DataFrame) -> None:
    features = [
        ("Tmax_K", "Tmax (K)", False, "magma"),
        ("Phi_OH_low", "log10 OH proxy", True, "viridis"),
        ("Phi_SL_low", "log10 SL proxy", True, "viridis"),
    ]
    freqs = sorted(phase["frequency_Hz"].unique())
    r0 = sorted(phase["R0_m"].unique())
    pressure = sorted(phase["pressure_amplitude_Pa"].unique())
    x_edges = log_edges(np.asarray(r0, dtype=float) * 1e6)
    y_edges = linear_edges(np.asarray(pressure, dtype=float) / 1e6)

    fig, axes = plt.subplots(
        len(freqs),
        len(features),
        figsize=(8.4, 10.4),
        constrained_layout=True,
        sharex=True,
        sharey=True,
    )
    images = []
    for col, (key, title, use_log, cmap) in enumerate(features):
        values = feature_values(phase[key].to_numpy(dtype=float), use_log)
        finite = values[np.isfinite(values)]
        norm = mcolors.Normalize(vmin=float(np.nanpercentile(finite, 1)), vmax=float(np.nanpercentile(finite, 99)))
        last = None
        for row, freq in enumerate(freqs):
            ax = axes[row, col]
            subset = phase[phase["frequency_Hz"].eq(freq)]
            grid = feature_grid(subset, r0, pressure, key, use_log)
            last = ax.pcolormesh(x_edges, y_edges, grid, shading="auto", cmap=cmap, norm=norm)
            ax.set_xscale("log")
            ax.set_xlim(x_edges[0], x_edges[-1])
            ax.set_ylim(y_edges[0], y_edges[-1])
            if row == 0:
                ax.set_title(title)
            if col == 0:
                ax.set_ylabel(f"{freq / 1e3:g} kHz\n$P_a$ (MPa)")
            if row == len(freqs) - 1:
                ax.set_xlabel("$R_0$ (um)")
            ax.tick_params(length=3)
        images.append(last)

    for col, image in enumerate(images):
        cbar = fig.colorbar(image, ax=axes[:, col], shrink=0.88, pad=0.012)
        cbar.ax.tick_params(labelsize=8)

    fig.suptitle("Single-bubble feature maps used for state-prior construction")
    save(fig, "Fig2_phase_maps_submission_v2")


def plot_fig3_state_partition(phase: pd.DataFrame, state_summary: pd.DataFrame) -> None:
    freqs = sorted(phase["frequency_Hz"].unique())
    r0 = sorted(phase["R0_m"].unique())
    pressure = sorted(phase["pressure_amplitude_Pa"].unique())
    x_edges = log_edges(np.asarray(r0, dtype=float) * 1e6)
    y_edges = linear_edges(np.asarray(pressure, dtype=float) / 1e6)

    fig, axes = plt.subplots(2, 3, figsize=(10.8, 6.9), constrained_layout=True)
    cmap = mcolors.ListedColormap(STATE_COLORS)
    norm = mcolors.BoundaryNorm(np.arange(-0.5, 5.5, 1.0), cmap.N)
    image = None
    for ax, freq in zip(axes.flat[: len(freqs)], freqs):
        subset = phase[phase["frequency_Hz"].eq(freq)]
        grid = state_grid(subset, r0, pressure)
        image = ax.pcolormesh(x_edges, y_edges, grid, shading="auto", cmap=cmap, norm=norm)
        ax.set_xscale("log")
        ax.set_title(f"{freq / 1e3:g} kHz")
        ax.set_xlabel("$R_0$ (um)")
        ax.set_ylabel("$P_a$ (MPa)")

    ax = axes.flat[-1]
    x = np.arange(len(freqs))
    bottom = np.zeros(len(freqs), dtype=float)
    for idx, state in enumerate(STATE_NAMES):
        values = (
            state_summary[state_summary["state"].eq(state)]
            .set_index("frequency_Hz")
            .reindex(freqs)["fraction"]
            .fillna(0.0)
            .to_numpy(dtype=float)
        )
        ax.bar(x, values, bottom=bottom, color=STATE_COLORS[idx], label=STATE_LABELS[idx], width=0.72)
        bottom += values
    ax.set_xticks(x)
    ax.set_xticklabels([f"{freq / 1e3:g}" for freq in freqs])
    ax.set_xlabel("frequency (kHz)")
    ax.set_ylabel("dominant-state fraction")
    ax.set_ylim(0, 1.0)
    ax.set_title("State fractions")
    ax.legend(frameon=False, loc="center left", bbox_to_anchor=(1.02, 0.5))
    ax.grid(axis="y", alpha=0.25)

    fig.suptitle("Physics-defined dominant activity states")
    save(fig, "Fig3_state_partition_submission_v2")


def plot_fig6_main() -> None:
    src = ROOT / "results/figures/fig6_internal_validation_submission"
    model = pd.read_csv(src / "panel_a_model_family_summary.csv")
    model = model[~model["model_id"].eq("integrated_head_v1")].copy()
    scalar = pd.read_csv(src / "panel_c_scalar_bottleneck_summary.csv")
    grouped = pd.read_csv(src / "panel_d_grouped_validation_folds.csv")
    grouped_summary = pd.read_csv(src / "panel_d_e_grouped_validation_summary.csv")

    fig, axes = plt.subplots(2, 2, figsize=(10.8, 7.4), constrained_layout=True)
    plot_model_family_panel(axes[0, 0], model)
    plot_scalar_panel(axes[0, 1], scalar)
    plot_grouped_obs_panel(axes[1, 0], grouped, grouped_summary)
    plot_grouped_latent_panel(axes[1, 1], grouped_summary)
    fig.suptitle("Internal synthetic checks and out-of-prior diagnostics")
    save(fig, "Fig6_internal_validation_submission_v2")


def plot_fig6_mechanism_si() -> None:
    src = ROOT / "results/figures/fig6_internal_validation_submission"
    mechanism = pd.read_csv(src / "panel_f_mechanism_summary.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.8), constrained_layout=True)
    labels = ["No\nshield", "Fixed\nR", "No\nenergy", "Threshold\ngate"]
    x = np.arange(len(labels))

    axes[0].bar(x, mechanism["primary_value"].astype(float), color="#6d8299", width=0.68)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels)
    axes[0].set_ylabel("primary diagnostic value")
    axes[0].set_title("A  Mechanism-specific diagnostics", loc="left", fontweight="bold")
    axes[0].grid(axis="y", alpha=0.25)
    for i, row in mechanism.iterrows():
        axes[0].text(i, float(row["primary_value"]) * 1.04, f"{float(row['primary_value']):.2f}", ha="center")

    width = 0.34
    axes[1].bar(x - width / 2, mechanism["state_fraction_mae"].astype(float), width, color="#6b8fc7", label="state MAE")
    axes[1].bar(
        x + width / 2,
        mechanism["radius_state_fraction_mae"].astype(float),
        width,
        color="#4f9a63",
        label="radius-state MAE",
    )
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels)
    axes[1].set_ylabel("fraction MAE")
    axes[1].set_title("B  Latent-distribution shifts", loc="left", fontweight="bold")
    axes[1].legend(frameon=False)
    axes[1].grid(axis="y", alpha=0.25)
    fig.suptitle("Supplementary mechanism-ablation summary")
    save(fig, "FigS_mechanism_ablation_submission_v2")


def plot_fig7_main() -> None:
    stability = pd.read_csv(ROOT / "results/literature/kanthale_mapping_sensitivity/kanthale_mapping_sensitivity_stability.csv")
    flow = pd.read_csv(ROOT / "results/literature/juretic/juretic_fig6_flow_points.csv")
    reported = pd.read_csv(ROOT / "results/literature/rsc_2025/reported_Spearman_rho_matrix.csv", index_col=0)
    model = pd.read_csv(ROOT / "results/literature/rsc_2025/model_Spearman_rho_matrix.csv", index_col=0)

    fig, axes = plt.subplots(2, 2, figsize=(10.8, 8.2), constrained_layout=True)
    plot_kanthale_sensitivity_panel(axes[0, 0], stability)
    plot_juretic_flow_panel(axes[0, 1], flow)
    plot_corr_heatmap(axes[1, 0], reported, "C  Zhu et al. reported Spearman")
    plot_corr_heatmap(axes[1, 1], model, "D  LABP proxy Spearman")
    fig.suptitle("Qualitative external consistency checks")
    save(fig, "Fig7_external_literature_checks_submission_v2")


def plot_fig7_scl_sensitivity_si() -> None:
    sensitivity = pd.read_csv(ROOT / "results/literature/rsc_2025/scl_proxy_sensitivity.csv")
    spearman = sensitivity[sensitivity["correlation_type"].eq("Spearman_rho")].copy()
    spearman = spearman.sort_values("pair_mae")
    fig, ax = plt.subplots(figsize=(8.6, 4.2), constrained_layout=True)
    x = np.arange(len(spearman))
    labels = [str(value).replace("_", "\n") for value in spearman["scl_variant"]]
    ax.bar(x, spearman["pair_mae"], color="#6b84a6", width=0.72)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=0)
    ax.set_ylabel("Spearman pair MAE")
    ax.set_title("Supplementary SCL proxy sensitivity", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    save(fig, "FigS_rsc_scl_proxy_sensitivity_submission_v2")


def plot_model_family_panel(ax, frame: pd.DataFrame) -> None:
    palette = {
        "direct predictor": "#6b8fc7",
        "single-bubble": "#8c8c8c",
        "population without states": "#c58b3a",
        "state-resolved LABP": "#4f9a63",
    }
    x = np.arange(len(frame))
    colors = [palette.get(row["family"], "#999999") for _, row in frame.iterrows()]
    ax.bar(x, frame["obs_log10_mae_mean"], color=colors, width=0.68)
    ax.set_xticks(x)
    ax.set_xticklabels(frame["label"], rotation=25, ha="right")
    ax.set_ylabel("virtual observable log10 MAE")
    ax.set_title("A  Baselines and LABP variants", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    for i, value in enumerate(frame["obs_log10_mae_mean"]):
        ax.text(i, value + 0.06, f"{value:.3g}", ha="center", va="bottom", fontsize=8.5)
    handles = [plt.Rectangle((0, 0), 1, 1, color=palette[key]) for key in palette]
    ax.legend(handles, ["Direct", "Single bubble", "Radius-only", "State LABP"], frameon=False, loc="upper left")


def plot_scalar_panel(ax, frame: pd.DataFrame) -> None:
    x = np.arange(len(frame))
    colors = ["#4f9a63"] + ["#b45a5a"] * (len(frame) - 1)
    ax.bar(x, frame["obs_log10_mae_mean"], color=colors, width=0.68)
    ax.set_xticks(x)
    ax.set_xticklabels(frame["label"])
    ax.set_ylabel("virtual observable log10 MAE")
    ax.set_title("B  Scalar bottleneck controls", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    for i, value in enumerate(frame["obs_log10_mae_mean"]):
        ax.text(i, value + 0.045, f"{value:.3g}", ha="center", va="bottom", fontsize=8.5)
    ax2 = ax.twinx()
    ax2.plot(x, frame["observable_corr_distance"], color="black", marker="o", linewidth=1.3)
    ax2.set_ylabel("correlation distance")
    ax2.tick_params(labelsize=9)


def plot_grouped_obs_panel(ax, grouped: pd.DataFrame, summary: pd.DataFrame) -> None:
    order = ["leave_frequency", "leave_reactor", "leave_nuclei"]
    labels = ["Leave\nfrequency", "Leave\nreactor", "Leave\nnuclei"]
    x = np.arange(len(order))
    means = [float(summary.loc[summary["fold_type"].eq(kind), "obs_log10_mae_mean"].iloc[0]) for kind in order]
    colors = ["#8064a2", "#9a7ab7", "#b39acb"]
    ax.bar(x, means, color=colors, width=0.62, alpha=0.88)
    rng = np.random.default_rng(20260514)
    for i, kind in enumerate(order):
        vals = grouped.loc[grouped["fold_type"].eq(kind), "obs_log10_mae_mean"].to_numpy(dtype=float)
        ax.scatter(np.full(len(vals), i) + rng.uniform(-0.09, 0.09, len(vals)), vals, color="#2d2140", s=30, alpha=0.85)
    random_ref = float(pd.read_csv(ROOT / "results/labp/labp_closure_v1_radius/metrics.csv").query("split == 'test'")["obs_log10_mae_mean"].iloc[0])
    ax.axhline(random_ref, color="black", linestyle="--", linewidth=1)
    ax.text(0.02, random_ref + 0.05, "random split", fontsize=8.5, ha="left", va="bottom")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("virtual observable log10 MAE")
    ax.set_title("C  Grouped holdouts", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    for i, value in enumerate(means):
        ax.text(i, value + 0.08, f"{value:.2f}", ha="center", va="bottom", fontsize=8.5)


def plot_grouped_latent_panel(ax, summary: pd.DataFrame) -> None:
    order = ["leave_frequency", "leave_reactor", "leave_nuclei"]
    labels = ["Leave\nfrequency", "Leave\nreactor", "Leave\nnuclei"]
    x = np.arange(len(order))
    state = [float(summary.loc[summary["fold_type"].eq(kind), "state_fraction_mae_mean"].iloc[0]) for kind in order]
    radius = [
        float(summary.loc[summary["fold_type"].eq(kind), "radius_state_fraction_mae_mean"].iloc[0]) for kind in order
    ]
    width = 0.34
    ax.bar(x - width / 2, state, width, color="#6b8fc7", label="state MAE")
    ax.bar(x + width / 2, radius, width, color="#4f9a63", label="radius-state MAE")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("fraction MAE")
    ax.set_title("D  Latent errors in grouped holdouts", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False)
    for i, value in enumerate(state):
        ax.text(i - width / 2, value + 0.0012, f"{value:.3f}", ha="center", va="bottom", fontsize=8.5)
    for i, value in enumerate(radius):
        ax.text(i + width / 2, value + 0.0012, f"{value:.3f}", ha="center", va="bottom", fontsize=8.5)


def plot_kanthale_sensitivity_panel(ax, stability: pd.DataFrame) -> None:
    subset = stability[
        stability["metric"].isin(["global_spearman", "within_spearman_mean"])
        & stability["observable"].isin(["SL", "H2O2"])
    ].copy()
    labels = []
    medians = []
    lower = []
    upper = []
    for observable, metric in [("SL", "global_spearman"), ("SL", "within_spearman_mean"), ("H2O2", "global_spearman"), ("H2O2", "within_spearman_mean")]:
        row = subset[(subset["observable"].eq(observable)) & (subset["metric"].eq(metric))].iloc[0]
        labels.append(f"{observable}\n{'global' if metric == 'global_spearman' else 'within'}")
        med = float(row["median"])
        medians.append(med)
        lower.append(med - float(row["min"]))
        upper.append(float(row["max"]) - med)
    x = np.arange(len(labels))
    ax.errorbar(x, medians, yerr=[lower, upper], fmt="o", color="#335c81", capsize=5, markersize=6)
    baseline = [
        float(
            subset[
                (subset["observable"].eq(observable)) & (subset["metric"].eq(metric))
            ]["baseline"].iloc[0]
        )
        for observable, metric in [("SL", "global_spearman"), ("SL", "within_spearman_mean"), ("H2O2", "global_spearman"), ("H2O2", "within_spearman_mean")]
    ]
    ax.scatter(x, baseline, marker="s", color="#bf6f3f", label="baseline mapping", zorder=3)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Spearman rho")
    ax.set_ylim(0.45, 1.02)
    ax.set_title("A  Kanthale mapping sensitivity", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, loc="lower left")


def plot_juretic_flow_panel(ax, flow: pd.DataFrame) -> None:
    for amplitude, group in flow.groupby("amplitude_um"):
        group = group.sort_values("residence_proxy_min_per_L")
        ax.plot(
            group["residence_proxy_min_per_L"],
            group["OH_TA_raw"],
            marker="o",
            linewidth=1.5,
            label=f"{amplitude:g} um",
        )
    ax.set_xscale("log")
    ax.set_xlabel("residence proxy, 1 / flow rate (min/L)")
    ax.set_ylabel("2-HTA / OH signal (nmol/L)")
    ax.set_title("B  Juretic residence ordering", loc="left", fontweight="bold")
    ax.text(0.04, 0.94, "higher proxy = longer residence", transform=ax.transAxes, ha="left", va="top")
    ax.grid(True, alpha=0.25)
    ax.legend(title="amplitude", frameon=False, loc="lower left")


def plot_corr_heatmap(ax, matrix: pd.DataFrame, title: str) -> None:
    labels = ["SL", "SCL", "I3", "H2O2", "ROS"]
    arr = matrix.to_numpy(dtype=float)
    im = ax.imshow(arr, vmin=-1, vmax=1, cmap="coolwarm")
    ax.set_xticks(np.arange(len(labels)))
    ax.set_xticklabels(labels, rotation=35, ha="right")
    ax.set_yticks(np.arange(len(labels)))
    ax.set_yticklabels(labels)
    ax.set_title(title, loc="left", fontweight="bold")
    for i in range(arr.shape[0]):
        for j in range(arr.shape[1]):
            ax.text(j, i, f"{arr[i, j]:.2f}", ha="center", va="center", fontsize=7.5)
    cbar = plt.colorbar(im, ax=ax, shrink=0.86)
    cbar.ax.tick_params(labelsize=8)


def feature_grid(df: pd.DataFrame, r0_values: list[float], pressure_values: list[float], key: str, use_log: bool) -> np.ndarray:
    grid = np.full((len(pressure_values), len(r0_values)), np.nan)
    r0_index = {value: idx for idx, value in enumerate(r0_values)}
    p_index = {value: idx for idx, value in enumerate(pressure_values)}
    for row in df.itertuples(index=False):
        value = getattr(row, key)
        grid[p_index[row.pressure_amplitude_Pa], r0_index[row.R0_m]] = value
    return feature_values(grid, use_log)


def feature_values(values: np.ndarray, use_log: bool) -> np.ndarray:
    if use_log:
        return np.log10(np.maximum(values, 1.0e-300))
    return values


def state_grid(df: pd.DataFrame, r0_values: list[float], pressure_values: list[float]) -> np.ndarray:
    grid = np.full((len(pressure_values), len(r0_values)), np.nan)
    r0_index = {value: idx for idx, value in enumerate(r0_values)}
    p_index = {value: idx for idx, value in enumerate(pressure_values)}
    for row in df.itertuples(index=False):
        grid[p_index[row.pressure_amplitude_Pa], r0_index[row.R0_m]] = STATE_TO_INDEX[row.pi_phys_dominant_state]
    return grid


def log_edges(values: np.ndarray) -> np.ndarray:
    logv = np.log(values)
    mids = 0.5 * (logv[1:] + logv[:-1])
    first = logv[0] - (mids[0] - logv[0])
    last = logv[-1] + (logv[-1] - mids[-1])
    return np.exp(np.concatenate([[first], mids, [last]]))


def linear_edges(values: np.ndarray) -> np.ndarray:
    mids = 0.5 * (values[1:] + values[:-1])
    first = values[0] - (mids[0] - values[0])
    last = values[-1] + (values[-1] - mids[-1])
    return np.concatenate([[first], mids, [last]])


def save(fig: plt.Figure, stem: str) -> None:
    png = FIG_DIR / f"{stem}.png"
    pdf = FIG_DIR / f"{stem}.pdf"
    fig.savefig(png, dpi=300, bbox_inches="tight", pad_inches=0.08)
    fig.savefig(pdf, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    print(f"Wrote {png}")
    print(f"Wrote {pdf}")


def write_notes() -> None:
    lines = [
        "# Submission Readability Figure Notes",
        "",
        "- `Fig2_phase_maps_submission_v2`: reduced from four to three feature columns; H2O2 remains in the older full phase-map output and corrected-map sensitivity output.",
        "- `Fig3_state_partition_submission_v2`: larger state maps and stacked state-fraction summary.",
        "- `Fig6_internal_validation_submission_v2`: main figure keeps model families, scalar controls and grouped holdouts; mechanism ablations moved to `FigS_mechanism_ablation_submission_v2`.",
        "- `Fig7_external_literature_checks_submission_v2`: main figure keeps Kanthale mapping sensitivity, Juretic residence ordering and Zhu et al. correlation matrices; SCL proxy sensitivity moved to `FigS_rsc_scl_proxy_sensitivity_submission_v2`.",
        "- These figures are redrawn from frozen CSV artifacts and do not rerun simulations or model training.",
        "",
    ]
    (OUT_DIR / "caption_and_notes.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

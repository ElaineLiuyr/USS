"""Build Figure 5: observable decomposition by latent activity state."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

STATE_ORDER = [
    "s0_low_activity",
    "s1_interfacial_ros",
    "s2_radical_producing",
    "s3_sl_active",
    "s4_over_hot_consuming",
]
STATE_LABELS = {
    "s0_low_activity": "s0 low",
    "s1_interfacial_ros": "s1 interface",
    "s2_radical_producing": "s2 radical",
    "s3_sl_active": "s3 SL",
    "s4_over_hot_consuming": "s4 over-hot",
}
STATE_COLORS = {
    "s0_low_activity": "#8f98a3",
    "s1_interfacial_ros": "#2f8f5b",
    "s2_radical_producing": "#3267a8",
    "s3_sl_active": "#b37a2a",
    "s4_over_hot_consuming": "#8e4f9e",
}

CORE_OBSERVABLES = [
    ("SL", "SL_contribution_proxy", "SL"),
    ("OH", "OH_contribution_proxy", "OH"),
    ("H2O2", "H2O2_contribution_proxy", "H2O2"),
    ("KI", "KI_contribution_proxy", "KI"),
]
ALL_OBSERVABLE_LABELS = ["SL", "OH", "H2O2", "KI", "SCL*"]
KEY_STATE_GROUPS = {
    "SL": ["s3_sl_active", "s4_over_hot_consuming"],
    "OH": ["s1_interfacial_ros", "s2_radical_producing"],
    "H2O2": ["s1_interfacial_ros", "s2_radical_producing"],
    "KI": ["s1_interfacial_ros", "s2_radical_producing"],
}


def main() -> None:
    outdir = ROOT / "results/figures/fig5_observable_decomposition_v1"
    fig_png = ROOT / "figures/draft/Fig5_observable_decomposition_v1.png"
    fig_pdf = ROOT / "figures/draft/Fig5_observable_decomposition_v1.pdf"
    outdir.mkdir(parents=True, exist_ok=True)
    fig_png.parent.mkdir(parents=True, exist_ok=True)

    states = pd.read_csv(ROOT / "data/virtual_worlds/population_prior_v1_2k/latent_state_decomposition.csv")

    global_contrib = _global_contribution_fractions(states)
    per_world = _per_world_contribution_fractions(states)
    frequency = _frequency_contribution_fractions(states)
    population = _global_population_fractions(states)
    enrichment = _enrichment(global_contrib, population)

    global_contrib.to_csv(outdir / "panel_a_global_state_contribution_fractions.csv", index=False)
    _panel_b_matrix(global_contrib).to_csv(outdir / "panel_b_contribution_matrix.csv")
    frequency.to_csv(outdir / "panel_c_frequency_state_contribution_fractions.csv", index=False)
    population.to_csv(outdir / "global_population_fractions.csv", index=False)
    enrichment.to_csv(outdir / "panel_d_enrichment_matrix.csv")
    per_world.to_csv(outdir / "per_world_state_contribution_fractions.csv", index=False)

    _plot_figure(global_contrib, frequency, population, enrichment, fig_png, fig_pdf)
    _write_notes(outdir / "caption_and_notes.md", global_contrib, population, enrichment)

    print(f"Wrote {fig_png}")
    print(f"Wrote {fig_pdf}")
    print(f"Wrote {outdir}")


def _global_contribution_fractions(states: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for observable, column, label in CORE_OBSERVABLES:
        totals = states.groupby("state")[column].sum().reindex(STATE_ORDER).fillna(0.0)
        total = float(totals.sum())
        fractions = totals / total if total > 0.0 else totals
        for state, fraction in fractions.items():
            rows.append(
                {
                    "observable": observable,
                    "observable_label": label,
                    "state": state,
                    "state_label": STATE_LABELS[state],
                    "global_fraction": float(fraction),
                    "global_contribution": float(totals.loc[state]),
                    "source": "observable_head_proxy",
                }
            )
    for state in STATE_ORDER:
        rows.append(
            {
                "observable": "SCL",
                "observable_label": "SCL*",
                "state": state,
                "state_label": STATE_LABELS[state],
                "global_fraction": 1.0 if state == "s1_interfacial_ros" else 0.0,
                "global_contribution": 1.0 if state == "s1_interfacial_ros" else 0.0,
                "source": "correlation_only_interface_contrast_v2",
            }
        )
    return pd.DataFrame(rows)


def _per_world_contribution_fractions(states: pd.DataFrame) -> pd.DataFrame:
    keys = ["condition_id", "world_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]
    rows = []
    for observable, column, label in CORE_OBSERVABLES:
        totals = states.groupby(keys)[column].sum().rename("total").reset_index()
        work = states[keys + ["state", column]].merge(totals, on=keys, how="left")
        work = work[work["total"] > 0.0].copy()
        work["fraction"] = work[column] / work["total"]
        for _, row in work.iterrows():
            rows.append(
                {
                    **{key: row[key] for key in keys},
                    "observable": observable,
                    "observable_label": label,
                    "state": row["state"],
                    "state_label": STATE_LABELS[row["state"]],
                    "fraction": float(row["fraction"]),
                }
            )
    return pd.DataFrame(rows)


def _frequency_contribution_fractions(states: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for observable, column, label in CORE_OBSERVABLES:
        grouped = states.groupby(["frequency_Hz", "state"])[column].sum().reset_index()
        totals = grouped.groupby("frequency_Hz")[column].sum().rename("total").reset_index()
        grouped = grouped.merge(totals, on="frequency_Hz", how="left")
        grouped["fraction"] = np.where(grouped["total"] > 0.0, grouped[column] / grouped["total"], np.nan)
        for _, row in grouped.iterrows():
            rows.append(
                {
                    "observable": observable,
                    "observable_label": label,
                    "frequency_Hz": float(row["frequency_Hz"]),
                    "frequency_kHz": float(row["frequency_Hz"]) / 1000.0,
                    "state": row["state"],
                    "state_label": STATE_LABELS[row["state"]],
                    "fraction": float(row["fraction"]),
                    "contribution": float(row[column]),
                }
            )
    return pd.DataFrame(rows)


def _global_population_fractions(states: pd.DataFrame) -> pd.DataFrame:
    population = states.groupby("state")["population_contribution"].sum().reindex(STATE_ORDER).fillna(0.0)
    total = float(population.sum())
    fractions = population / total if total > 0.0 else population
    return pd.DataFrame(
        {
            "state": STATE_ORDER,
            "state_label": [STATE_LABELS[state] for state in STATE_ORDER],
            "population_fraction": [float(fractions.loc[state]) for state in STATE_ORDER],
            "population_contribution": [float(population.loc[state]) for state in STATE_ORDER],
        }
    )


def _panel_b_matrix(global_contrib: pd.DataFrame) -> pd.DataFrame:
    return (
        global_contrib.pivot(index="state_label", columns="observable_label", values="global_fraction")
        .reindex([STATE_LABELS[state] for state in STATE_ORDER])
        .reindex(columns=ALL_OBSERVABLE_LABELS)
    )


def _enrichment(global_contrib: pd.DataFrame, population: pd.DataFrame) -> pd.DataFrame:
    merged = global_contrib.merge(population[["state", "population_fraction"]], on="state", how="left")
    merged["log10_enrichment"] = np.log10(
        (merged["global_fraction"].clip(lower=1.0e-8)) / (merged["population_fraction"].clip(lower=1.0e-8))
    )
    return (
        merged.pivot(index="state_label", columns="observable_label", values="log10_enrichment")
        .reindex([STATE_LABELS[state] for state in STATE_ORDER])
        .reindex(columns=ALL_OBSERVABLE_LABELS)
    )


def _plot_figure(
    global_contrib: pd.DataFrame,
    frequency: pd.DataFrame,
    population: pd.DataFrame,
    enrichment: pd.DataFrame,
    fig_png: Path,
    fig_pdf: Path,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.4), constrained_layout=True)
    _stacked_global_panel(axes[0, 0], global_contrib)
    _contribution_heatmap_panel(axes[0, 1], _panel_b_matrix(global_contrib))
    _frequency_panel(axes[1, 0], frequency)
    _enrichment_panel(axes[1, 1], enrichment)
    fig.suptitle("Observable decomposition across latent active bubble states", fontsize=14)
    fig.savefig(fig_png, dpi=220)
    fig.savefig(fig_pdf)
    plt.close(fig)


def _stacked_global_panel(ax: plt.Axes, global_contrib: pd.DataFrame) -> None:
    labels = ALL_OBSERVABLE_LABELS
    bottoms = np.zeros(len(labels))
    for state in STATE_ORDER:
        values = []
        for label in labels:
            match = global_contrib[(global_contrib["observable_label"] == label) & (global_contrib["state"] == state)]
            values.append(float(match["global_fraction"].iloc[0]) if not match.empty else 0.0)
        ax.bar(
            labels,
            values,
            bottom=bottoms,
            color=STATE_COLORS[state],
            edgecolor="white",
            linewidth=0.6,
            label=STATE_LABELS[state],
        )
        bottoms += np.asarray(values)
    ax.set_title("A  Global contribution fractions")
    ax.set_ylabel("fraction of observable proxy")
    ax.set_ylim(0.0, 1.0)
    ax.text(4, 1.03, "correlation-only", ha="center", va="bottom", fontsize=8)
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8, frameon=False)
    ax.grid(axis="y", alpha=0.25)


def _contribution_heatmap_panel(ax: plt.Axes, matrix: pd.DataFrame) -> None:
    values = matrix.to_numpy(dtype=float)
    image = ax.imshow(values, vmin=0.0, vmax=1.0, cmap="YlGnBu", aspect="auto")
    ax.set_title("B  State-observable matrix")
    ax.set_xticks(np.arange(len(matrix.columns)), matrix.columns)
    ax.set_yticks(np.arange(len(matrix.index)), matrix.index)
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            ax.text(j, i, f"{values[i, j]:.2f}", ha="center", va="center", fontsize=8)
    plt.colorbar(image, ax=ax, fraction=0.046, pad=0.04, label="fraction")


def _frequency_panel(ax: plt.Axes, frequency: pd.DataFrame) -> None:
    colors = {"SL": "#b37a2a", "OH": "#3267a8", "H2O2": "#2f8f5b", "KI": "#8e4f9e"}
    for observable, group_states in KEY_STATE_GROUPS.items():
        subset = frequency[(frequency["observable"] == observable) & (frequency["state"].isin(group_states))]
        grouped = subset.groupby("frequency_kHz")["fraction"].sum(min_count=1).reset_index()
        ax.plot(
            grouped["frequency_kHz"],
            grouped["fraction"],
            marker="o",
            linewidth=2.0,
            color=colors[observable],
            label=f"{observable}: {'+'.join(s.split('_', 1)[0] for s in group_states)}",
        )
    ax.set_title("C  Key-state fraction vs frequency")
    ax.set_xlabel("frequency (kHz)")
    ax.set_ylabel("fraction from mechanism-relevant states")
    ax.set_xscale("log")
    ax.set_ylim(0.0, 1.05)
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8, frameon=False)


def _enrichment_panel(ax: plt.Axes, enrichment: pd.DataFrame) -> None:
    values = enrichment.to_numpy(dtype=float)
    limit = 2.0
    image = ax.imshow(values, vmin=-limit, vmax=limit, cmap="coolwarm", aspect="auto")
    ax.set_title("D  Enrichment over population share")
    ax.set_xticks(np.arange(len(enrichment.columns)), enrichment.columns)
    ax.set_yticks(np.arange(len(enrichment.index)), enrichment.index)
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            ax.text(j, i, f"{values[i, j]:.1f}", ha="center", va="center", fontsize=8)
    plt.colorbar(image, ax=ax, fraction=0.046, pad=0.04, label="log10(obs fraction / population fraction)")


def _write_notes(path: Path, global_contrib: pd.DataFrame, population: pd.DataFrame, enrichment: pd.DataFrame) -> None:
    matrix = _panel_b_matrix(global_contrib)
    lines = [
        "# Figure 5 Observable Decomposition v1",
        "",
        "## Inputs",
        "",
        "- `data/virtual_worlds/population_prior_v1_2k/latent_state_decomposition.csv`",
        "",
        "## Outputs",
        "",
        "- `figures/draft/Fig5_observable_decomposition_v1.png`",
        "- `figures/draft/Fig5_observable_decomposition_v1.pdf`",
        "- panel CSV files in `results/figures/fig5_observable_decomposition_v1/`",
        "",
        "## Main Global Fractions",
        "",
        matrix.to_markdown(),
        "",
        "## Population Fractions",
        "",
        population.to_markdown(index=False),
        "",
        "## Notes",
        "",
        "- SL/OH/H2O2/KI use state contribution proxies from the virtual observable heads.",
        "- `SCL*` is not a trained quantitative target. It is shown as a correlation-only interfacial response tied to `s1_interfacial_ros`.",
        "- Enrichment is `log10(observable fraction / population fraction)` and highlights states that contribute disproportionately to an observable.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

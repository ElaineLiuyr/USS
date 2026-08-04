#!/usr/bin/env python3
"""Plot the five-seed state-free primary-model comparison.

The figure is intentionally limited to the primary population-integral model
and its direct observable control.  Both paths use state-free targets and are
trained without generator-factor labels.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from plot_style import (
    ACADEMIC_PALETTE,
    DOUBLE_COLUMN,
    add_panel_label,
    apply_academic_style,
    clean_axes,
    save_figure,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESULTS = ROOT / "results/labp/statefree_primary_comparison"
DEFAULT_STEM = "Fig_statefree_primary_comparison"

MODEL_ORDER = ["population_integral", "direct_capacity_matched"]
MODEL_LABELS = ["Population-integral", "Parameter-matched direct control"]
MODEL_COLORS = {
    "population_integral": ACADEMIC_PALETTE[0],
    "direct_capacity_matched": ACADEMIC_PALETTE[1],
}
MODEL_MARKERS = {"population_integral": "o", "direct_capacity_matched": "s"}

OBSERVABLE_ORDER = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]
OBSERVABLE_LABELS = ["SL", "OH", "H$_2$O$_2$", "KI"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=DEFAULT_RESULTS,
        help="Directory containing seed_metrics.csv and observable_seed_metrics.csv.",
    )
    parser.add_argument(
        "--manuscript-dir",
        type=Path,
        default=ROOT / "manuscript_short/figures",
        help="Destination for manuscript-ready PDF and PNG files.",
    )
    parser.add_argument(
        "--draft-dir",
        type=Path,
        default=ROOT / "figures/draft",
        help="Second destination for draft PDF and PNG files.",
    )
    parser.add_argument("--stem", default=DEFAULT_STEM, help="Output filename stem.")
    return parser.parse_args()


def require_columns(frame: pd.DataFrame, columns: set[str], source: Path) -> None:
    missing = sorted(columns.difference(frame.columns))
    if missing:
        raise ValueError(f"{source} is missing required columns: {missing}")


def load_results(results_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    seed_path = results_dir / "seed_metrics.csv"
    observable_path = results_dir / "observable_seed_metrics.csv"
    seeds = pd.read_csv(seed_path)
    observables = pd.read_csv(observable_path)

    require_columns(seeds, {"seed", "model", "test_log10_mae"}, seed_path)
    require_columns(
        observables,
        {"seed", "model", "observable", "test_log10_mae"},
        observable_path,
    )

    unexpected_models = sorted(set(seeds["model"]) - set(MODEL_ORDER))
    if unexpected_models:
        raise ValueError(f"Unexpected model labels in {seed_path}: {unexpected_models}")

    seed_pairs = seeds.pivot(index="seed", columns="model", values="test_log10_mae")
    if list(seed_pairs.columns.intersection(MODEL_ORDER)) != MODEL_ORDER:
        seed_pairs = seed_pairs.reindex(columns=MODEL_ORDER)
    if seed_pairs[MODEL_ORDER].isna().any().any():
        raise ValueError("Every seed must contain both integral and direct results.")

    expected_observable_rows = pd.MultiIndex.from_product(
        [seed_pairs.index, MODEL_ORDER, OBSERVABLE_ORDER],
        names=["seed", "model", "observable"],
    )
    observed_rows = pd.MultiIndex.from_frame(
        observables[["seed", "model", "observable"]]
    )
    if not expected_observable_rows.isin(observed_rows).all():
        raise ValueError("Observable metrics are incomplete for one or more seed/model pairs.")

    return seeds, observables


def plot_seed_pairs(axis: plt.Axes, frame: pd.DataFrame) -> None:
    paired = (
        frame.pivot(index="seed", columns="model", values="test_log10_mae")
        .sort_index()
        .reindex(columns=MODEL_ORDER)
    )
    x = np.arange(len(MODEL_ORDER), dtype=float)

    for _, row in paired.iterrows():
        axis.plot(
            x,
            row.to_numpy(dtype=float),
            color="#9aa0a6",
            linewidth=0.9,
            alpha=0.78,
            zorder=1,
        )

    for index, model in enumerate(MODEL_ORDER):
        values = paired[model].to_numpy(dtype=float)
        axis.scatter(
            np.full(values.size, index),
            values,
            s=25,
            marker=MODEL_MARKERS[model],
            facecolor=MODEL_COLORS[model],
            edgecolor="white",
            linewidth=0.55,
            zorder=3,
        )
        axis.errorbar(
            index,
            values.mean(),
            yerr=values.std(ddof=1),
            marker="D",
            markersize=4.6,
            markerfacecolor="white",
            markeredgecolor="#202124",
            color="#202124",
            linewidth=0.9,
            capsize=3,
            zorder=4,
        )

    paired_difference = paired["direct_capacity_matched"] - paired["population_integral"]
    axis.text(
        0.035,
        0.965,
        (
            f"Integral lower in {int((paired_difference > 0).sum())}/{len(paired)} seeds\n"
            f"Mean paired difference (direct $-$ integral) = {paired_difference.mean():+.3f}"
        ),
        transform=axis.transAxes,
        ha="left",
        va="top",
        fontsize=6.7,
        color="#3c4043",
    )
    axis.set_xlim(-0.28, 1.28)
    axis.set_xticks(x, MODEL_LABELS)
    axis.set_ylabel("Test MAE in log$_{10}$ proxy space")
    axis.set_title("Paired error across five condition splits")
    clean_axes(axis, grid="y")


def plot_observable_summary(axis: plt.Axes, frame: pd.DataFrame) -> None:
    x = np.arange(len(OBSERVABLE_ORDER), dtype=float)
    group_offset = {
        "population_integral": -0.15,
        "direct_capacity_matched": 0.15,
    }
    seed_offsets = np.linspace(-0.035, 0.035, frame["seed"].nunique())

    for model in MODEL_ORDER:
        model_frame = frame.loc[frame["model"].eq(model)]
        for observable_index, observable in enumerate(OBSERVABLE_ORDER):
            values = (
                model_frame.loc[model_frame["observable"].eq(observable)]
                .sort_values("seed")["test_log10_mae"]
                .to_numpy(dtype=float)
            )
            xpos = x[observable_index] + group_offset[model]
            axis.scatter(
                xpos + seed_offsets,
                values,
                s=12,
                marker=MODEL_MARKERS[model],
                facecolor=MODEL_COLORS[model],
                edgecolor="white",
                linewidth=0.35,
                alpha=0.62,
                zorder=2,
            )
            axis.errorbar(
                xpos,
                values.mean(),
                yerr=values.std(ddof=1),
                marker=MODEL_MARKERS[model],
                markersize=5.0,
                markerfacecolor=MODEL_COLORS[model],
                markeredgecolor="#202124",
                markeredgewidth=0.45,
                color=MODEL_COLORS[model],
                linewidth=1.1,
                capsize=3,
                zorder=4,
            )

    handles = [
        plt.Line2D(
            [],
            [],
            linestyle="none",
            marker=MODEL_MARKERS[model],
            markersize=5,
            markerfacecolor=MODEL_COLORS[model],
            markeredgecolor="#202124",
            markeredgewidth=0.45,
            label=label,
        )
        for model, label in zip(MODEL_ORDER, MODEL_LABELS)
    ]
    axis.legend(handles=handles, loc="upper right")
    axis.set_xticks(x, OBSERVABLE_LABELS)
    axis.set_ylabel("Test MAE in log$_{10}$ proxy space")
    axis.set_title("Observable-wise error (mean $\pm$ SD over seeds)")
    clean_axes(axis, grid="y")


def main() -> None:
    args = parse_args()
    seed_metrics, observable_metrics = load_results(args.results_dir.resolve())

    apply_academic_style(1.0)
    fig, axes = plt.subplots(
        1,
        2,
        figsize=(DOUBLE_COLUMN, 0.43 * DOUBLE_COLUMN),
        constrained_layout=True,
    )
    plot_seed_pairs(axes[0], seed_metrics)
    plot_observable_summary(axes[1], observable_metrics)
    for label, axis in zip("ab", axes):
        add_panel_label(axis, label)
    fig.suptitle(
        "State-free targets; radius-only integral without generator-factor labels",
        y=1.015,
        fontsize=8.2,
        fontweight="semibold",
        color="#202124",
    )

    for destination in (args.manuscript_dir.resolve(), args.draft_dir.resolve()):
        output = destination / args.stem
        save_figure(fig, output.with_suffix(".png"), output.with_suffix(".pdf"), dpi=600)
    plt.close(fig)


if __name__ == "__main__":
    main()

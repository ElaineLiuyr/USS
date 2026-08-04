#!/usr/bin/env python3
"""Create the supplementary LABP response-proxy distribution figure."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OBSERVABLES = ("Y_SL", "Y_OH", "Y_H2O2", "Y_KI")
LABELS = ("SL", "OH", r"H$_2$O$_2$", "KI")
COLORS = ("#0072B2", "#009E73", "#D55E00", "#CC79A7")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--macro",
        default="data/virtual_worlds/population_prior_v3_statefree/macro_observables.csv",
    )
    parser.add_argument("--stem", default="FigS_response_proxy_distributions")
    args = parser.parse_args()

    macro = pd.read_csv(ROOT / args.macro, usecols=list(OBSERVABLES))

    plt.rcParams.update(
        {
            "font.size": 8.0,
            "axes.titlesize": 9.0,
            "axes.labelsize": 8.5,
            "xtick.labelsize": 7.5,
            "ytick.labelsize": 7.5,
            "legend.fontsize": 7.5,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
    fig, ax_distribution = plt.subplots(figsize=(5.2, 4.1), constrained_layout=True)

    _plot_target_distributions(ax_distribution, macro)

    for directory in (ROOT / "manuscript_short/figures", ROOT / "figures/draft"):
        directory.mkdir(parents=True, exist_ok=True)
        fig.savefig(directory / f"{args.stem}.pdf", bbox_inches="tight")
        fig.savefig(directory / f"{args.stem}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def _plot_target_distributions(axis: plt.Axes, macro: pd.DataFrame) -> None:
    positive_logs = [
        np.log10(macro.loc[macro[column] > 0.0, column].to_numpy(dtype=float))
        for column in OBSERVABLES
    ]
    violins = axis.violinplot(
        positive_logs,
        positions=np.arange(1, len(OBSERVABLES) + 1),
        widths=0.72,
        showmeans=False,
        showmedians=False,
        showextrema=False,
        bw_method=0.18,
    )
    for body, color in zip(violins["bodies"], COLORS):
        body.set_facecolor(color)
        body.set_edgecolor("#303030")
        body.set_linewidth(0.55)
        body.set_alpha(0.66)
    for position, (column, values, color) in enumerate(
        zip(OBSERVABLES, positive_logs, COLORS), start=1
    ):
        quartiles = np.quantile(values, [0.25, 0.50, 0.75])
        axis.vlines(position, quartiles[0], quartiles[2], color="#202020", linewidth=2.5)
        axis.scatter(position, quartiles[1], s=13, color="white", edgecolor="#202020", zorder=3)
        zero_count = int((macro[column] == 0.0).sum())
        axis.text(
            position,
            axis.get_ylim()[1] if zero_count else axis.get_ylim()[1],
            f"zeros: {zero_count}",
            ha="center",
            va="bottom",
            fontsize=6.8,
            color="#404040",
        )
    axis.margins(y=0.12)
    axis.set_xticks(np.arange(1, len(OBSERVABLES) + 1), LABELS)
    axis.set_ylabel(r"Positive response proxy, $\log_{10}Y_m$")
    axis.grid(axis="y", alpha=0.25, linewidth=0.55)
    axis.spines[["top", "right"]].set_visible(False)


if __name__ == "__main__":
    main()

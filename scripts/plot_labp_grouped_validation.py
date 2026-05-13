"""Plot grouped / out-of-prior LABP validation diagnostics."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--summary",
        default="results/labp/grouped_validation/grouped_validation_summary.csv",
    )
    parser.add_argument(
        "--output",
        default="figures/draft/grouped_validation/grouped_validation_summary.png",
    )
    args = parser.parse_args()

    summary = pd.read_csv(ROOT / args.summary)
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    _plot_summary(summary, output)
    print(f"Wrote {output}")


def _plot_summary(summary: pd.DataFrame, output: Path) -> None:
    data = summary.copy()
    data["fold_label"] = data["fold_id"].map(_short_label)
    data["fold_type_label"] = data["fold_type"].map(
        {
            "leave_frequency": "frequency",
            "leave_reactor": "reactor",
            "leave_nuclei": "nuclei",
        }
    )
    colors = {
        "leave_frequency": "#2a6fbb",
        "leave_reactor": "#b34d2e",
        "leave_nuclei": "#3f8f59",
    }
    bar_colors = [colors.get(value, "#666666") for value in data["fold_type"]]

    metrics = [
        ("obs_log10_mae_mean", "Observable log10 MAE"),
        ("state_fraction_mae_mean", "State-fraction MAE"),
        ("radius_state_fraction_mae_mean", "Radius-state MAE"),
        ("observable_corr_distance", "Observable correlation distance"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 7.2), constrained_layout=True)
    x = range(len(data))
    for ax, (column, ylabel) in zip(axes.ravel(), metrics):
        ax.bar(x, data[column], color=bar_colors, edgecolor="black", linewidth=0.35)
        ax.set_ylabel(ylabel)
        ax.set_xticks(list(x))
        ax.set_xticklabels(data["fold_label"], rotation=55, ha="right", fontsize=8)
        ax.grid(axis="y", alpha=0.25, linewidth=0.6)
        ax.set_axisbelow(True)
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=color, ec="black", lw=0.35)
        for color in colors.values()
    ]
    fig.legend(
        handles,
        ["leave frequency", "leave reactor", "leave nuclei"],
        loc="upper center",
        ncol=3,
        frameon=False,
    )
    fig.suptitle("Grouped LABP validation on held-out frequency, reactor and nuclei families", y=1.03)
    fig.savefig(output, dpi=300)
    plt.close(fig)


def _short_label(fold_id: str) -> str:
    prefix_map = {
        "leave_frequency_": "f=",
        "leave_reactor_": "R=",
        "leave_nuclei_": "N=",
    }
    label = fold_id
    for prefix, replacement in prefix_map.items():
        if label.startswith(prefix):
            label = replacement + label[len(prefix) :]
            break
    return label.replace("_kHz", " kHz").replace("_", " ")


if __name__ == "__main__":
    main()

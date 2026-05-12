"""Apply physics-defined state priors to a low-fidelity single-bubble table."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models import STATE_NAMES, append_state_priors


STATE_COLORS = {
    "s0_low_activity": "#6c757d",
    "s1_interfacial_ros": "#1f9e89",
    "s2_radical_producing": "#e6ab02",
    "s3_sl_active": "#386cb0",
    "s4_over_hot_consuming": "#d95f02",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/single_bubble/low_fidelity_preview.csv")
    parser.add_argument("--output", default="data/single_bubble/low_fidelity_preview_with_states.csv")
    parser.add_argument("--summary", default="results/states/state_prior_preview_summary.csv")
    parser.add_argument("--figure", default="figures/draft/Fig3_state_partition_preview.png")
    args = parser.parse_args()

    input_path = ROOT / args.input
    output_path = ROOT / args.output
    summary_path = ROOT / args.summary
    figure_path = ROOT / args.figure

    df = pd.read_csv(input_path)
    with_states = append_state_priors(df)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with_states.to_csv(output_path, index=False)

    summary = _summarize(with_states)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(summary_path, index=False)

    figure_path.parent.mkdir(parents=True, exist_ok=True)
    _plot_state_preview(with_states, summary, figure_path)

    print(f"Wrote {output_path}")
    print(f"Wrote {summary_path}")
    print(f"Wrote {figure_path}")
    print(summary.to_string(index=False))


def _summarize(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for state in STATE_NAMES:
        subset = df[df["pi_phys_dominant_state"] == state]
        rows.append(
            {
                "state": state,
                "count": int(len(subset)),
                "fraction": float(len(subset) / len(df)) if len(df) else 0.0,
                "mean_dominant_probability": float(
                    subset["pi_phys_dominant_probability"].mean()
                )
                if len(subset)
                else 0.0,
                "median_Tmax_K": float(subset["Tmax_K"].median()) if len(subset) else 0.0,
                "median_Rmax_over_R0": float(subset["Rmax_over_R0"].median()) if len(subset) else 0.0,
            }
        )
    return pd.DataFrame(rows)


def _plot_state_preview(df: pd.DataFrame, summary: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.5))
    ax = axes[0]
    for state in STATE_NAMES:
        subset = df[df["pi_phys_dominant_state"] == state]
        if subset.empty:
            continue
        ax.scatter(
            subset["R0_m"] * 1e6,
            subset["pressure_amplitude_Pa"] / 1e6,
            s=35 + 85 * subset["pi_phys_dominant_probability"],
            c=STATE_COLORS[state],
            label=state.replace("_", " "),
            alpha=0.78,
            edgecolors="white",
            linewidths=0.4,
        )
    ax.set_xscale("log")
    ax.set_xlabel("R0 (um)")
    ax.set_ylabel("Pa (MPa)")
    ax.set_title("Preview state partition")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend(fontsize=7, frameon=False, loc="best")

    ax = axes[1]
    labels = [state.replace("s", "s ", 1).replace("_", "\n") for state in summary["state"]]
    ax.bar(labels, summary["count"], color=[STATE_COLORS[state] for state in summary["state"]])
    ax.set_ylabel("count")
    ax.set_title("Dominant state counts")
    ax.tick_params(axis="x", labelsize=7)
    ax.grid(True, axis="y", alpha=0.2)

    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()

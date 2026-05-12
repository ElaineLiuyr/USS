"""Analyze the no-RTD ablation for Juretic Fig. 6 flow OH data."""

from __future__ import annotations

import argparse
from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--juretic-csv", default="data/literature/juretic_2015.csv")
    parser.add_argument("--outdir", default="results/ablations/no_rtd")
    parser.add_argument("--figdir", default="figures/draft")
    args = parser.parse_args()

    outdir = ROOT / args.outdir
    figdir = ROOT / args.figdir
    outdir.mkdir(parents=True, exist_ok=True)
    figdir.mkdir(parents=True, exist_ok=True)

    points = load_fig6_points(ROOT / args.juretic_csv)
    metrics, pair_rows = analyze(points)

    points.to_csv(outdir / "juretic_fig6_points_with_scores.csv", index=False)
    metrics.to_csv(outdir / "no_rtd_metrics.csv", index=False)
    pair_rows.to_csv(outdir / "same_amplitude_pair_ordering.csv", index=False)
    write_summary(outdir / "summary.md", metrics, pair_rows)
    plot(points, metrics, figdir / "no_rtd_flow_oh_ablation_v1.png", figdir / "no_rtd_flow_oh_ablation_v1.pdf")

    print(f"Wrote {outdir / 'summary.md'}")
    print(f"Wrote {figdir / 'no_rtd_flow_oh_ablation_v1.png'}")


def load_fig6_points(path: Path) -> pd.DataFrame:
    data = pd.read_csv(path)
    for column in ["amplitude_um", "flow_rate_L_min", "residence_time_s", "OH_TA_raw"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    points = data[
        data["figure"].eq("Fig. 6")
        & data["amplitude_um"].notna()
        & data["flow_rate_L_min"].notna()
        & data["OH_TA_raw"].notna()
    ].copy()
    if points.empty:
        raise ValueError("No Juretic Fig. 6 points found.")
    points["residence_proxy_min_per_L"] = 1.0 / points["flow_rate_L_min"].clip(lower=1.0e-300)
    points["score_no_rtd_amplitude_only"] = points["amplitude_um"]
    points["score_rtd_residence_only"] = points["residence_proxy_min_per_L"]
    points["score_rtd_amplitude_x_residence"] = points["amplitude_um"] * points["residence_proxy_min_per_L"]
    return points.sort_values(["amplitude_um", "flow_rate_L_min"]).reset_index(drop=True)


def analyze(points: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = [
        metric_row("rows", len(points)),
        metric_row("spearman_no_rtd_amplitude_only_vs_OH", spearman(points["score_no_rtd_amplitude_only"], points["OH_TA_raw"])),
        metric_row("spearman_rtd_residence_only_vs_OH", spearman(points["score_rtd_residence_only"], points["OH_TA_raw"])),
        metric_row("spearman_rtd_amplitude_x_residence_vs_OH", spearman(points["score_rtd_amplitude_x_residence"], points["OH_TA_raw"])),
    ]

    pair_rows = []
    for amplitude, group in points.groupby("amplitude_um"):
        group = group.sort_values("flow_rate_L_min")
        for (_, low_flow), (_, high_flow) in combinations(group.iterrows(), 2):
            observed_low_flow_higher = bool(low_flow["OH_TA_raw"] > high_flow["OH_TA_raw"])
            no_rtd_tie = np.isclose(low_flow["score_no_rtd_amplitude_only"], high_flow["score_no_rtd_amplitude_only"])
            rtd_predicts_low_flow_higher = bool(low_flow["score_rtd_residence_only"] > high_flow["score_rtd_residence_only"])
            pair_rows.append(
                {
                    "amplitude_um": float(amplitude),
                    "low_flow_L_min": float(low_flow["flow_rate_L_min"]),
                    "high_flow_L_min": float(high_flow["flow_rate_L_min"]),
                    "low_flow_OH_TA": float(low_flow["OH_TA_raw"]),
                    "high_flow_OH_TA": float(high_flow["OH_TA_raw"]),
                    "observed_low_flow_higher": observed_low_flow_higher,
                    "rtd_predicts_low_flow_higher": rtd_predicts_low_flow_higher,
                    "no_rtd_predicts_tie": bool(no_rtd_tie),
                    "rtd_strict_correct": observed_low_flow_higher == rtd_predicts_low_flow_higher,
                    "no_rtd_strict_correct": False if no_rtd_tie else np.nan,
                    "no_rtd_tie_aware_score": 0.5 if no_rtd_tie else np.nan,
                }
            )
    pairs = pd.DataFrame(pair_rows)
    rows.extend(
        [
            metric_row("same_amplitude_pair_count", len(pairs)),
            metric_row("observed_low_flow_higher_fraction", pairs["observed_low_flow_higher"].mean()),
            metric_row("rtd_same_amplitude_strict_accuracy", pairs["rtd_strict_correct"].mean()),
            metric_row("no_rtd_same_amplitude_strict_accuracy", pairs["no_rtd_strict_correct"].mean()),
            metric_row("no_rtd_same_amplitude_tie_aware_score", pairs["no_rtd_tie_aware_score"].mean()),
        ]
    )
    return pd.DataFrame(rows), pairs


def metric_row(metric: str, value: object) -> dict[str, object]:
    return {"metric": metric, "value": value}


def spearman(x: pd.Series, y: pd.Series) -> float:
    result = spearmanr(x, y, nan_policy="omit")
    return float(result.statistic) if np.isfinite(result.statistic) else np.nan


def write_summary(path: Path, metrics: pd.DataFrame, pairs: pd.DataFrame) -> None:
    lookup = metrics.set_index("metric")["value"]
    lines = [
        "# No-RTD Flow OH Ablation",
        "",
        "This ablation uses the digitized Juretic Fig. 6 continuous-flow points. The no-RTD proxy is amplitude-only, so points at the same amplitude but different flow rates receive identical predictions.",
        "",
        "## Key Result",
        "",
        f"- Same-amplitude pair count: {int(float(lookup['same_amplitude_pair_count']))}.",
        f"- RTD/residence proxy strict ordering accuracy: {float(lookup['rtd_same_amplitude_strict_accuracy']):.3f}.",
        f"- No-RTD strict ordering accuracy: {float(lookup['no_rtd_same_amplitude_strict_accuracy']):.3f}; tie-aware score: {float(lookup['no_rtd_same_amplitude_tie_aware_score']):.3f}.",
        f"- Spearman(no-RTD amplitude-only, OH): {float(lookup['spearman_no_rtd_amplitude_only_vs_OH']):.3f}.",
        f"- Spearman(residence proxy, OH): {float(lookup['spearman_rtd_residence_only_vs_OH']):.3f}.",
        "",
        "## Metrics",
        "",
        metrics.to_markdown(index=False),
        "",
        "## Same-Amplitude Pair Ordering",
        "",
        pairs.to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "Ignoring residence/flow cannot distinguish the core Juretic Fig. 6 trend within fixed-amplitude groups. This supports keeping a flow/RTD term for OH/TA validation, while still treating it as a proxy because full RTD measurements are unavailable.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def plot(points: pd.DataFrame, metrics: pd.DataFrame, path_png: Path, path_pdf: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.0), constrained_layout=True)
    flow_rates = sorted(points["flow_rate_L_min"].unique())
    colors = plt.cm.viridis(np.linspace(0.15, 0.85, len(flow_rates)))
    for color, flow in zip(colors, flow_rates, strict=True):
        group = points[points["flow_rate_L_min"] == flow].sort_values("amplitude_um")
        axes[0].plot(group["amplitude_um"], group["OH_TA_raw"], marker="o", linewidth=1.6, label=f"{flow:g} L/min", color=color)
    axes[0].set_title("Juretic Fig. 6 OH")
    axes[0].set_xlabel("amplitude (um)")
    axes[0].set_ylabel("2-HTA (nmol/L)")
    axes[0].grid(True, alpha=0.25)
    axes[0].legend(frameon=False, fontsize=8)

    lookup = metrics.set_index("metric")["value"].astype(float)
    bar_values = [
        lookup["rtd_same_amplitude_strict_accuracy"],
        lookup["no_rtd_same_amplitude_strict_accuracy"],
        lookup["no_rtd_same_amplitude_tie_aware_score"],
    ]
    labels = ["RTD strict", "no-RTD strict", "no-RTD tie-aware"]
    axes[1].bar(labels, bar_values, color=["#4C78A8", "#F58518", "#ECA34C"])
    axes[1].set_ylim(0, 1.05)
    axes[1].set_ylabel("same-amplitude ordering score")
    axes[1].set_title("RTD term ablation")
    axes[1].grid(True, axis="y", alpha=0.25)
    axes[1].tick_params(axis="x", rotation=20)

    fig.savefig(path_png, dpi=220)
    fig.savefig(path_pdf)
    plt.close(fig)


if __name__ == "__main__":
    main()

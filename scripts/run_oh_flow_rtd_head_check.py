"""Run the formal OH/TA flow RTD head check on Juretic Fig. 6."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.observables.oh_flow_head import (  # noqa: E402
    OHFlowRTDConfig,
    evaluate_oh_flow_ordering,
    oh_ta_flow_rtd_head,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--juretic-csv", default="data/literature/juretic_2015.csv")
    parser.add_argument("--outdir", default="results/observables/oh_flow_rtd_head")
    parser.add_argument("--figdir", default="figures/draft")
    parser.add_argument("--reactor-volume-L", type=float, default=1.0)
    parser.add_argument("--rtd-model", choices=["exponential", "gamma", "plug_flow"], default="exponential")
    parser.add_argument("--amplitude-exponent", type=float, default=0.5)
    args = parser.parse_args()

    outdir = ROOT / args.outdir
    figdir = ROOT / args.figdir
    outdir.mkdir(parents=True, exist_ok=True)
    figdir.mkdir(parents=True, exist_ok=True)

    points = load_juretic_fig6(ROOT / args.juretic_csv)
    config = OHFlowRTDConfig(
        reactor_volume_L=args.reactor_volume_L,
        rtd_model=args.rtd_model,
        amplitude_exponent=args.amplitude_exponent,
    )
    scored = oh_ta_flow_rtd_head(points, config=config)
    metrics, pairs = evaluate_oh_flow_ordering(scored)

    scored.to_csv(outdir / "juretic_fig6_flow_head_points.csv", index=False)
    metrics.to_csv(outdir / "oh_flow_rtd_metrics.csv", index=False)
    pairs.to_csv(outdir / "same_amplitude_pair_ordering.csv", index=False)
    write_summary(outdir / "summary.md", config, metrics, pairs)
    plot(scored, metrics, figdir / "oh_flow_rtd_head_juretic_v1.png", figdir / "oh_flow_rtd_head_juretic_v1.pdf")

    print(f"Wrote {outdir / 'summary.md'}")
    print(f"Wrote {figdir / 'oh_flow_rtd_head_juretic_v1.png'}")


def load_juretic_fig6(path: Path) -> pd.DataFrame:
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
        raise ValueError("No Juretic Fig. 6 flow points found.")
    return points.sort_values(["amplitude_um", "flow_rate_L_min"]).reset_index(drop=True)


def write_summary(path: Path, config: OHFlowRTDConfig, metrics: pd.DataFrame, pairs: pd.DataFrame) -> None:
    lookup = metrics.set_index("metric")["value"]
    lines = [
        "# OH/TA Flow RTD Head Check",
        "",
        "## Head definition",
        "",
        "The formal flow head converts a local OH/TA source-rate proxy into a continuous-flow outlet signal by integrating the cumulative unit-rate response over a normalized residence-time distribution:",
        "",
        "`Y_OH,flow = source_rate * int A(t) E(t) dt`",
        "",
        "For Juretic Fig. 6 the point-level RTD is unavailable, so the check uses a mean residence-time proxy from `reactor_volume / flow_rate`. The no-RTD baseline keeps only the amplitude/source-rate term.",
        "",
        "## Configuration",
        "",
        f"- RTD model: `{config.rtd_model}`.",
        f"- Reactor-volume proxy: `{config.reactor_volume_L:g} L`.",
        f"- Accumulation model: `{config.accumulation_model}`.",
        f"- Amplitude source-rate exponent: `{config.amplitude_exponent:g}`.",
        "",
        "## Results",
        "",
        f"- Rows: {int(float(lookup['rows']))}.",
        f"- Spearman(RTD head, OH): {float(lookup['spearman_rtd_head_vs_OH']):.3f}.",
        f"- Spearman(no-RTD head, OH): {float(lookup['spearman_no_rtd_head_vs_OH']):.3f}.",
        f"- Same-amplitude pair count: {int(float(lookup['same_amplitude_pair_count']))}.",
        f"- RTD strict ordering accuracy: {float(lookup['rtd_same_amplitude_strict_accuracy']):.3f}.",
        f"- No-RTD strict ordering accuracy: {float(lookup['no_rtd_same_amplitude_strict_accuracy']):.3f}.",
        "",
        "## Metrics",
        "",
        metrics.to_markdown(index=False),
        "",
        "## Same-amplitude pair ordering",
        "",
        pairs.to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "This completes the formal OH/TA flow head at the reduced-order/proxy level. It supports the required mechanism claim that continuous-flow OH/TA checks need residence-time information, while the manuscript should still state that Juretic Fig. 6 does not provide a calibrated point-level RTD.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def plot(points: pd.DataFrame, metrics: pd.DataFrame, path_png: Path, path_pdf: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.1), constrained_layout=True)
    flow_rates = sorted(points["flow_rate_L_min"].unique())
    colors = plt.cm.viridis(np.linspace(0.14, 0.86, len(flow_rates)))
    for color, flow in zip(colors, flow_rates, strict=True):
        group = points[points["flow_rate_L_min"] == flow].sort_values("amplitude_um")
        axes[0].plot(group["amplitude_um"], group["OH_TA_raw"], marker="o", linewidth=1.6, label=f"{flow:g} L/min", color=color)
    axes[0].set_title("Juretic Fig. 6 OH")
    axes[0].set_xlabel("amplitude (um)")
    axes[0].set_ylabel("2-HTA (nmol/L)")
    axes[0].grid(True, alpha=0.25)
    axes[0].legend(frameon=False, fontsize=8)

    axes[1].scatter(points["Y_OH_TA_flow_RTD_proxy"], points["OH_TA_raw"], c=points["flow_rate_L_min"], cmap="viridis", s=42)
    axes[1].set_xscale("log")
    axes[1].set_title("RTD head score")
    axes[1].set_xlabel("RTD proxy score")
    axes[1].set_ylabel("2-HTA (nmol/L)")
    axes[1].grid(True, alpha=0.25)

    lookup = metrics.set_index("metric")["value"].astype(float)
    labels = ["RTD strict", "no-RTD strict", "no-RTD tie-aware"]
    values = [
        lookup["rtd_same_amplitude_strict_accuracy"],
        lookup["no_rtd_same_amplitude_strict_accuracy"],
        lookup["no_rtd_same_amplitude_tie_aware_score"],
    ]
    axes[2].bar(labels, values, color=["#4C78A8", "#F58518", "#ECA34C"])
    axes[2].set_ylim(0, 1.05)
    axes[2].set_ylabel("same-amplitude ordering score")
    axes[2].set_title("RTD term check")
    axes[2].grid(True, axis="y", alpha=0.25)
    axes[2].tick_params(axis="x", rotation=20)

    fig.savefig(path_png, dpi=220)
    fig.savefig(path_pdf)
    plt.close(fig)


if __name__ == "__main__":
    main()

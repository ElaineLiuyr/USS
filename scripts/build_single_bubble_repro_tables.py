"""Build SI-ready tables for single-bubble reproducibility details."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--metrics-by-target",
        default="results/surrogate/surrogate_v1_moe_mlp_baseline/metrics_by_target.csv",
    )
    parser.add_argument(
        "--split-summary",
        default="data/single_bubble/surrogate_v1/summary.csv",
    )
    parser.add_argument(
        "--outdir",
        default="manuscript/supplementary_tables",
    )
    args = parser.parse_args()

    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)

    metrics = pd.read_csv(ROOT / args.metrics_by_target)
    metrics = metrics[
        ["split", "target", "log10_mae", "log10_rmse", "r2_log10"]
    ].copy()
    metrics.to_csv(outdir / "single_bubble_surrogate_errors_v1.csv", index=False)

    test_metrics = metrics[metrics["split"].eq("test")].copy()
    split_summary = pd.read_csv(ROOT / args.split_summary)
    split_summary.to_csv(outdir / "single_bubble_surrogate_split_summary_v1.csv", index=False)

    lines = [
        "# Single-Bubble Surrogate Error Tables",
        "",
        "## Test Split Per-Target Errors",
        "",
        test_metrics.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## All Splits Per-Target Errors",
        "",
        metrics.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Regression Split and Failure Summary",
        "",
        split_summary.to_markdown(index=False, floatfmt=".4g"),
        "",
    ]
    (outdir / "single_bubble_surrogate_errors_v1.md").write_text(
        "\n".join(lines),
        encoding="utf-8",
    )
    print(f"Wrote {outdir / 'single_bubble_surrogate_errors_v1.md'}")


if __name__ == "__main__":
    main()

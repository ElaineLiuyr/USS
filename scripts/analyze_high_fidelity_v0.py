"""Summarize reduced air-chemistry v0 sensitivity behavior."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/single_bubble/high_fidelity_v0.csv")
    parser.add_argument("--outdir", default="results/high_fidelity")
    parser.add_argument("--figdir", default="figures/draft")
    args = parser.parse_args()

    input_path = ROOT / args.input
    outdir = ROOT / args.outdir
    figdir = ROOT / args.figdir
    outdir.mkdir(parents=True, exist_ok=True)
    figdir.mkdir(parents=True, exist_ok=True)

    data = pd.read_csv(input_path)
    data = add_log_columns(data)
    summary = summarize(data)
    summary.to_csv(outdir / "mechanism_sensitivity.csv", index=False)
    write_markdown(outdir / "mechanism_sensitivity.md", data, summary)
    plot(data, figdir / "high_fidelity_v0_sensitivity.png", figdir / "high_fidelity_v0_sensitivity.pdf")

    print(f"Wrote {outdir / 'mechanism_sensitivity.md'}")
    print(f"Wrote {figdir / 'high_fidelity_v0_sensitivity.png'}")


def add_log_columns(data: pd.DataFrame) -> pd.DataFrame:
    data = data.copy()
    for name in ["OH", "H2O2"]:
        low = np.log10(np.clip(pd.to_numeric(data[f"Phi_{name}_low"], errors="coerce"), 1.0e-300, None))
        high = np.log10(np.clip(pd.to_numeric(data[f"Phi_{name}_high"], errors="coerce"), 1.0e-300, None))
        data[f"log10_{name}_low"] = low
        data[f"log10_{name}_high"] = high
        data[f"delta_log10_{name}_high_minus_low"] = high - low
    data["log10_NOx_high"] = np.log10(np.clip(pd.to_numeric(data["Phi_NOx_high"], errors="coerce"), 1.0e-300, None))
    return data


def summarize(data: pd.DataFrame) -> pd.DataFrame:
    rows = [summary_row(data, "overall", "all")]
    for stratum, group in data.groupby("hf_stratum", dropna=False):
        rows.append(summary_row(group, "stratum", stratum))
    for state, group in data.groupby("pi_phys_dominant_state", dropna=False):
        rows.append(summary_row(group, "dominant_state", state))
    return pd.DataFrame(rows)


def summary_row(group: pd.DataFrame, summary_type: str, label: str) -> dict[str, object]:
    finite = group[~group["hf_failure_flag"].astype(bool)].copy()
    return {
        "summary_type": summary_type,
        "label": label,
        "count": int(len(group)),
        "hf_failures": int(group["hf_failure_flag"].sum()),
        "hf_failure_fraction": float(group["hf_failure_flag"].mean()),
        "inactive_fraction": float(group["hf_failure_reason"].eq("inactive_temperature_window").mean()),
        "median_Tmax_K": float(group["Tmax_K"].median()),
        "median_hf_Tmax_window_K": float(finite["hf_Tmax_window_K"].median(skipna=True)),
        "median_delta_log10_OH": float(finite["delta_log10_OH_high_minus_low"].median(skipna=True)),
        "p10_delta_log10_OH": float(finite["delta_log10_OH_high_minus_low"].quantile(0.1)),
        "p90_delta_log10_OH": float(finite["delta_log10_OH_high_minus_low"].quantile(0.9)),
        "median_delta_log10_H2O2": float(finite["delta_log10_H2O2_high_minus_low"].median(skipna=True)),
        "p10_delta_log10_H2O2": float(finite["delta_log10_H2O2_high_minus_low"].quantile(0.1)),
        "p90_delta_log10_H2O2": float(finite["delta_log10_H2O2_high_minus_low"].quantile(0.9)),
        "spearman_low_vs_high_OH": spearman(finite["log10_OH_low"], finite["log10_OH_high"]),
        "spearman_low_vs_high_H2O2": spearman(finite["log10_H2O2_low"], finite["log10_H2O2_high"]),
        "median_log10_NOx_high": float(finite["log10_NOx_high"].median(skipna=True)),
    }


def spearman(x: pd.Series, y: pd.Series) -> float:
    result = spearmanr(x, y, nan_policy="omit")
    return float(result.statistic) if np.isfinite(result.statistic) else np.nan


def write_markdown(path: Path, data: pd.DataFrame, summary: pd.DataFrame) -> None:
    overall = summary[(summary["summary_type"] == "overall") & (summary["label"] == "all")].iloc[0]
    lines = [
        "# Reduced Air-Chemistry v0 Mechanism Sensitivity",
        "",
        "This analysis compares the reduced air-chemistry sensitivity targets against the low-fidelity thermal proxies on the representative point set. The reduced-chemistry v0 mechanism is a correction target generator, not a calibrated absolute yield model.",
        "",
        "## Overall",
        "",
        f"- Rows: {int(overall['count'])}.",
        f"- HF failure fraction: {overall['hf_failure_fraction']:.4f}.",
        f"- Inactive chemistry-window fraction: {overall['inactive_fraction']:.4f}.",
        f"- Median `Delta_log10_OH_high_minus_low`: {overall['median_delta_log10_OH']:.3f}.",
        f"- Median `Delta_log10_H2O2_high_minus_low`: {overall['median_delta_log10_H2O2']:.3f}.",
        f"- Spearman low-vs-high OH: {overall['spearman_low_vs_high_OH']:.3f}.",
        f"- Spearman low-vs-high H2O2: {overall['spearman_low_vs_high_H2O2']:.3f}.",
        "",
        "## By Reduced-Chemistry Stratum",
        "",
        summary[summary["summary_type"] == "stratum"].to_markdown(index=False),
        "",
        "## By Physics-Dominant State",
        "",
        summary[summary["summary_type"] == "dominant_state"].to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "- The reduced chemistry changes OH/H2O2 magnitudes by many orders of magnitude relative to the smooth low-fidelity proxies; this is expected for an uncalibrated stiff mechanism and motivates residual correction rather than direct replacement.",
        "- High-temperature and over-hot strata produce the largest positive reduced-chemistry excursions, while many control/low-temperature points remain inactive.",
        "- Solver failures are rare in this v0 run and are written to `data/single_bubble/high_fidelity_failures.csv`.",
        "- Do not use these values as absolute sonochemical yields. Use them as mechanism-sensitivity and residual-correction targets.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def plot(data: pd.DataFrame, path_png: Path, path_pdf: Path) -> None:
    path_png.parent.mkdir(parents=True, exist_ok=True)
    finite = data[~data["hf_failure_flag"].astype(bool)].copy()
    fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.0), constrained_layout=True)

    axes[0].scatter(finite["log10_OH_low"], finite["log10_OH_high"], s=10, alpha=0.45)
    axes[0].set_xlabel("log10 Phi_OH_low")
    axes[0].set_ylabel("log10 Phi_OH_high")
    axes[0].set_title("OH low vs high")
    axes[0].grid(True, alpha=0.25)

    axes[1].scatter(finite["log10_H2O2_low"], finite["log10_H2O2_high"], s=10, alpha=0.45, color="#F58518")
    axes[1].set_xlabel("log10 Phi_H2O2_low")
    axes[1].set_ylabel("log10 Phi_H2O2_high")
    axes[1].set_title("H2O2 low vs high")
    axes[1].grid(True, alpha=0.25)

    order = (
        finite.groupby("hf_stratum")["delta_log10_OH_high_minus_low"]
        .median()
        .sort_values()
        .index
        .tolist()
    )
    values = [finite.loc[finite["hf_stratum"].eq(name), "delta_log10_OH_high_minus_low"].dropna().to_numpy() for name in order]
    axes[2].boxplot(values, labels=order, vert=True, showfliers=False)
    axes[2].set_ylabel("Delta log10 OH high-low")
    axes[2].set_title("Correction by stratum")
    axes[2].tick_params(axis="x", rotation=35, labelsize=8)
    axes[2].grid(True, axis="y", alpha=0.25)

    fig.savefig(path_png, dpi=220)
    fig.savefig(path_pdf)
    plt.close(fig)


if __name__ == "__main__":
    main()

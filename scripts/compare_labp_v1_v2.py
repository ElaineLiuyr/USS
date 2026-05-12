"""Compare v1 radius LABP with v2 corrected/formal LABP."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]
STATE_NAMES = [
    "s0_low_activity",
    "s1_interfacial_ros",
    "s2_radical_producing",
    "s3_sl_active",
    "s4_over_hot_consuming",
]
LOG_FLOOR = 1.0e-300


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--v1-results", default="results/labp/labp_closure_v1_radius")
    parser.add_argument("--v2-results", default="results/labp/labp_closure_v2_formal")
    parser.add_argument("--v1-worlds", default="data/virtual_worlds/population_prior_v1_2k/macro_observables.csv")
    parser.add_argument("--v2-worlds", default="data/virtual_worlds/population_prior_v2_corrected/macro_observables.csv")
    parser.add_argument("--v2-dataset", default="data/virtual_worlds/labp_closure_v2_formal")
    parser.add_argument("--outdir", default="results/labp/v1_v2_comparison")
    parser.add_argument("--figure", default="figures/draft/labp_v1_v2_comparison.png")
    parser.add_argument("--figure-pdf", default="figures/draft/labp_v1_v2_comparison.pdf")
    args = parser.parse_args()

    v1_results = ROOT / args.v1_results
    v2_results = ROOT / args.v2_results
    outdir = ROOT / args.outdir
    figure = ROOT / args.figure
    figure_pdf = ROOT / args.figure_pdf
    outdir.mkdir(parents=True, exist_ok=True)
    figure.parent.mkdir(parents=True, exist_ok=True)

    model_metrics = build_model_metric_comparison(v1_results, v2_results)
    observable_metrics = build_observable_comparison(v1_results, v2_results)
    latent_metrics = build_latent_metric_comparison(v1_results, v2_results)
    dynamic_range = build_dynamic_range_comparison(ROOT / args.v1_worlds, ROOT / args.v2_worlds)
    paired_shift, paired_shift_summary = build_paired_observable_shift(ROOT / args.v1_worlds, ROOT / args.v2_worlds)
    residual_shift = build_residual_shift_summary(ROOT / args.v2_worlds)
    state_shift = build_state_prior_shift_summary(ROOT / args.v2_dataset)

    model_metrics.to_csv(outdir / "model_metric_comparison.csv", index=False)
    observable_metrics.to_csv(outdir / "observable_error_comparison.csv", index=False)
    latent_metrics.to_csv(outdir / "latent_metric_comparison.csv", index=False)
    dynamic_range.to_csv(outdir / "oh_ki_dynamic_range_comparison.csv", index=False)
    paired_shift.to_csv(outdir / "paired_observable_log10_shift.csv", index=False)
    paired_shift_summary.to_csv(outdir / "paired_observable_log10_shift_summary.csv", index=False)
    residual_shift.to_csv(outdir / "residual_correction_shift_summary.csv", index=False)
    state_shift.to_csv(outdir / "state_prior_to_corrected_shift_summary.csv", index=False)

    plot_diagnostics(
        observable_metrics,
        latent_metrics,
        dynamic_range,
        paired_shift,
        residual_shift,
        state_shift,
        figure,
        figure_pdf,
    )
    write_summary(
        outdir / "summary.md",
        model_metrics,
        observable_metrics,
        latent_metrics,
        dynamic_range,
        paired_shift_summary,
        residual_shift,
        state_shift,
        figure,
    )
    print(f"Wrote {outdir}")
    print(f"Wrote {figure}")


def build_model_metric_comparison(v1_results: Path, v2_results: Path) -> pd.DataFrame:
    rows = []
    for model, path in [
        ("v1_radius_low_fidelity", v1_results),
        ("v2_formal_corrected", v2_results),
    ]:
        metrics = pd.read_csv(path / "metrics.csv")
        test = metrics[metrics["split"] == "test"].iloc[0].to_dict()
        test["model"] = model
        rows.append(test)
    frame = pd.DataFrame(rows)
    ordered = ["model", "split"] + [col for col in frame.columns if col not in {"model", "split"}]
    return frame[ordered]


def build_observable_comparison(v1_results: Path, v2_results: Path) -> pd.DataFrame:
    rows = []
    for model, path in [
        ("v1_radius_low_fidelity", v1_results),
        ("v2_formal_corrected", v2_results),
    ]:
        frame = pd.read_csv(path / "metrics_by_observable.csv")
        frame = frame[frame["split"] == "test"].copy()
        frame.insert(0, "model", model)
        rows.append(frame)
    return pd.concat(rows, ignore_index=True)


def build_latent_metric_comparison(v1_results: Path, v2_results: Path) -> pd.DataFrame:
    model_metrics = build_model_metric_comparison(v1_results, v2_results)
    rows = []
    for _, row in model_metrics.iterrows():
        rows.extend(
            [
                {
                    "model": row["model"],
                    "metric": "state_fraction_mae_mean",
                    "value": row["state_fraction_mae_mean"],
                },
                {
                    "model": row["model"],
                    "metric": "radius_state_fraction_mae_mean",
                    "value": row["radius_state_fraction_mae_mean"],
                },
                {
                    "model": row["model"],
                    "metric": "state_kl_mean",
                    "value": row["state_kl_mean"],
                },
                {
                    "model": row["model"],
                    "metric": "radius_state_kl_mean",
                    "value": row["radius_state_kl_mean"],
                },
            ]
        )
    return pd.DataFrame(rows)


def build_dynamic_range_comparison(v1_worlds_path: Path, v2_worlds_path: Path) -> pd.DataFrame:
    rows = []
    for model, path in [
        ("v1_radius_low_fidelity", v1_worlds_path),
        ("v2_formal_corrected", v2_worlds_path),
    ]:
        frame = pd.read_csv(path)
        for observable in ["Y_OH", "Y_KI"]:
            values = frame[observable].to_numpy(dtype=float)
            log_values = _log10_with_positive_floor(values)
            rows.append(
                {
                    "model": model,
                    "observable": observable,
                    "rows": int(len(values)),
                    "log10_min": float(np.min(log_values)),
                    "log10_q05": float(np.quantile(log_values, 0.05)),
                    "log10_q10": float(np.quantile(log_values, 0.10)),
                    "log10_median": float(np.quantile(log_values, 0.50)),
                    "log10_q90": float(np.quantile(log_values, 0.90)),
                    "log10_q95": float(np.quantile(log_values, 0.95)),
                    "log10_max": float(np.max(log_values)),
                    "robust_range_q95_q05": float(np.quantile(log_values, 0.95) - np.quantile(log_values, 0.05)),
                    "robust_range_q90_q10": float(np.quantile(log_values, 0.90) - np.quantile(log_values, 0.10)),
                }
            )
    return pd.DataFrame(rows)


def build_paired_observable_shift(v1_worlds_path: Path, v2_worlds_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    v1 = pd.read_csv(v1_worlds_path)
    v2 = pd.read_csv(v2_worlds_path)
    keys = [
        "world_id",
        "condition_id",
        "reactor_type",
        "frequency_Hz",
        "pressure_Pa",
        "nuclei_mode",
    ]
    merged = v1[keys + OBSERVABLES].merge(
        v2[keys + OBSERVABLES],
        on=keys,
        suffixes=("_v1", "_v2"),
        how="inner",
    )
    rows = []
    for observable in OBSERVABLES:
        log_v1 = _log10_with_positive_floor(merged[f"{observable}_v1"].to_numpy(dtype=float))
        log_v2 = _log10_with_positive_floor(merged[f"{observable}_v2"].to_numpy(dtype=float))
        delta = log_v2 - log_v1
        for idx, value in enumerate(delta):
            rows.append(
                {
                    "world_id": int(merged.iloc[idx]["world_id"]),
                    "reactor_type": merged.iloc[idx]["reactor_type"],
                    "frequency_Hz": float(merged.iloc[idx]["frequency_Hz"]),
                    "pressure_Pa": float(merged.iloc[idx]["pressure_Pa"]),
                    "observable": observable,
                    "delta_log10_v2_minus_v1": float(value),
                }
            )
    long = pd.DataFrame(rows)
    summary = (
        long.groupby("observable")["delta_log10_v2_minus_v1"]
        .agg(
            rows="count",
            median="median",
            q10=lambda x: float(np.quantile(x, 0.10)),
            q90=lambda x: float(np.quantile(x, 0.90)),
            mean="mean",
            std="std",
        )
        .reset_index()
    )
    return long, summary


def build_residual_shift_summary(v2_worlds_path: Path) -> pd.DataFrame:
    frame = pd.read_csv(v2_worlds_path)
    columns = [
        ("OH", "Delta_log10_OH_residual_pred_mean"),
        ("H2O2", "Delta_log10_H2O2_residual_pred_mean"),
    ]
    rows = []
    for label, column in columns:
        if column not in frame:
            continue
        values = frame[column].to_numpy(dtype=float)
        rows.append(
            {
                "correction_target": label,
                "rows": int(len(values)),
                "mean": float(np.mean(values)),
                "median": float(np.median(values)),
                "q10": float(np.quantile(values, 0.10)),
                "q90": float(np.quantile(values, 0.90)),
                "min": float(np.min(values)),
                "max": float(np.max(values)),
            }
        )
    return pd.DataFrame(rows)


def build_state_prior_shift_summary(v2_dataset_dir: Path) -> pd.DataFrame:
    rows = []
    for split in ["train", "val", "test"]:
        with np.load(v2_dataset_dir / f"{split}.npz") as data:
            target = data["y_state"].astype(float)
            prior = data["y_state_prior"].astype(float)
        delta = target - prior
        for idx, state in enumerate(STATE_NAMES):
            values = delta[:, idx]
            rows.append(
                {
                    "split": split,
                    "state": state,
                    "rows": int(len(values)),
                    "mean_abs_shift": float(np.mean(np.abs(values))),
                    "median_shift": float(np.median(values)),
                    "q10_shift": float(np.quantile(values, 0.10)),
                    "q90_shift": float(np.quantile(values, 0.90)),
                    "max_abs_shift": float(np.max(np.abs(values))),
                }
            )
    return pd.DataFrame(rows)


def plot_diagnostics(
    observable_metrics: pd.DataFrame,
    latent_metrics: pd.DataFrame,
    dynamic_range: pd.DataFrame,
    paired_shift: pd.DataFrame,
    residual_shift: pd.DataFrame,
    state_shift: pd.DataFrame,
    figure: Path,
    figure_pdf: Path,
) -> None:
    plt.rcParams.update({"font.size": 9})
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.5), constrained_layout=True)
    colors = {
        "v1_radius_low_fidelity": "#3577b8",
        "v2_formal_corrected": "#c8503f",
    }

    ax = axes[0, 0]
    _grouped_bar(
        ax,
        observable_metrics,
        x_col="observable",
        group_col="model",
        value_col="log10_mae",
        colors=colors,
    )
    ax.set_title("A. Observable test error")
    ax.set_ylabel("log10 MAE")
    ax.tick_params(axis="x", rotation=20)
    ax.legend(frameon=False, fontsize=8, loc="upper left")

    ax = axes[0, 1]
    latent_subset = latent_metrics[latent_metrics["metric"].isin(["state_fraction_mae_mean", "radius_state_fraction_mae_mean"])]
    _grouped_bar(
        ax,
        latent_subset,
        x_col="metric",
        group_col="model",
        value_col="value",
        colors=colors,
    )
    ax.set_title("B. Latent decomposition error")
    ax.set_ylabel("MAE")
    ax.set_xticklabels(["state\nfraction", "radius-state\nfraction"])

    ax = axes[0, 2]
    _grouped_bar(
        ax,
        dynamic_range,
        x_col="observable",
        group_col="model",
        value_col="robust_range_q95_q05",
        colors=colors,
    )
    ax.set_title("C. OH/KI target dynamic range")
    ax.set_ylabel("log10 q95-q05 width")

    ax = axes[1, 0]
    observables = OBSERVABLES
    box_data = [
        paired_shift[paired_shift["observable"] == observable]["delta_log10_v2_minus_v1"].to_numpy(dtype=float)
        for observable in observables
    ]
    ax.boxplot(box_data, tick_labels=observables, showfliers=False)
    ax.axhline(0.0, color="black", linewidth=1, alpha=0.6)
    ax.set_title("D. Paired observable shift")
    ax.set_ylabel("log10(v2) - log10(v1)")
    ax.tick_params(axis="x", rotation=20)

    ax = axes[1, 1]
    ax.bar(
        residual_shift["correction_target"],
        residual_shift["median"],
        yerr=[
            residual_shift["median"] - residual_shift["q10"],
            residual_shift["q90"] - residual_shift["median"],
        ],
        color="#7a5ca8",
        alpha=0.85,
        capsize=4,
    )
    ax.axhline(0.0, color="black", linewidth=1, alpha=0.6)
    ax.set_title("E. Residual correction shift")
    ax.set_ylabel("weighted mean Delta log10")

    ax = axes[1, 2]
    test_shift = state_shift[state_shift["split"] == "test"].copy()
    labels = [state.split("_", 1)[0] for state in test_shift["state"]]
    ax.bar(labels, test_shift["mean_abs_shift"], color="#579b6e", alpha=0.85)
    ax.set_title("F. Corrected target vs pi_phys")
    ax.set_ylabel("test mean abs state shift")
    ax.set_ylim(bottom=0.0)

    fig.savefig(figure, dpi=180, bbox_inches="tight")
    fig.savefig(figure_pdf, bbox_inches="tight")
    plt.close(fig)


def write_summary(
    path: Path,
    model_metrics: pd.DataFrame,
    observable_metrics: pd.DataFrame,
    latent_metrics: pd.DataFrame,
    dynamic_range: pd.DataFrame,
    paired_shift_summary: pd.DataFrame,
    residual_shift: pd.DataFrame,
    state_shift: pd.DataFrame,
    figure: Path,
) -> None:
    v1 = model_metrics[model_metrics["model"] == "v1_radius_low_fidelity"].iloc[0]
    v2 = model_metrics[model_metrics["model"] == "v2_formal_corrected"].iloc[0]
    lines = [
        "# LABP v1 vs v2 Comparison",
        "",
        f"- Diagnostic figure: `{figure.relative_to(ROOT)}`.",
        "- v1 is the radius-binned low-fidelity LABP closure.",
        "- v2 is the residual-corrected, formal state-correction LABP closure.",
        "",
        "## Key Interpretation",
        "",
        (
            f"v2 increases the test observable log10 MAE from {v1['obs_log10_mae_mean']:.3f} "
            f"to {v2['obs_log10_mae_mean']:.3f}, while keeping state-fraction MAE low "
            f"({v2['state_fraction_mae_mean']:.5f}) and radius-state MAE low "
            f"({v2['radius_state_fraction_mae_mean']:.5f})."
        ),
        "This supports treating v2 as a high-fidelity residual-correction sensitivity/stress test rather than replacing v1 as the main predictive closure.",
        "",
        "## Model-Level Test Metrics",
        "",
        model_metrics.to_markdown(index=False),
        "",
        "## Observable Error",
        "",
        observable_metrics.to_markdown(index=False),
        "",
        "## Latent Metrics",
        "",
        latent_metrics.to_markdown(index=False),
        "",
        "## OH/KI Dynamic Range",
        "",
        dynamic_range.to_markdown(index=False),
        "",
        "## Paired Observable Shift",
        "",
        paired_shift_summary.to_markdown(index=False),
        "",
        "## Residual Correction Shift",
        "",
        residual_shift.to_markdown(index=False),
        "",
        "## State Prior to Corrected Target Shift",
        "",
        state_shift.to_markdown(index=False),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _grouped_bar(
    ax: plt.Axes,
    frame: pd.DataFrame,
    *,
    x_col: str,
    group_col: str,
    value_col: str,
    colors: dict[str, str],
) -> None:
    x_values = list(frame[x_col].drop_duplicates())
    groups = list(frame[group_col].drop_duplicates())
    x = np.arange(len(x_values), dtype=float)
    width = min(0.8 / max(len(groups), 1), 0.35)
    for idx, group in enumerate(groups):
        subset = frame[frame[group_col] == group].set_index(x_col)
        values = [float(subset.loc[x_value, value_col]) for x_value in x_values]
        ax.bar(
            x + (idx - (len(groups) - 1) / 2) * width,
            values,
            width=width,
            color=colors.get(group),
            alpha=0.88,
            label=group,
        )
    ax.set_xticks(x)
    ax.set_xticklabels(x_values)
    ax.grid(True, alpha=0.25, axis="y")


def _log10_with_positive_floor(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    positive = values[np.isfinite(values) & (values > 0.0)]
    if len(positive) == 0:
        floor = LOG_FLOOR
    else:
        floor = max(float(np.min(positive)) * 0.1, LOG_FLOOR)
    return np.log10(np.clip(values, floor, None))


if __name__ == "__main__":
    main()

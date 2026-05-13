"""Check whether predicted LABP latent fractions can reconstruct observables.

The current radius-binned LABP v1 model predicts macroscopic observables and
latent radius-state fractions in parallel. This diagnostic substitutes the
predicted radius-state fractions into fixed observable-head contribution
coefficients from the virtual-world generator. It is therefore an audit of
latent-to-observable consistency, not a replacement for a fully differentiable
latent-integrated LABP training graph.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--predictions",
        default="results/labp/labp_closure_v1_radius/predictions_all_splits.csv",
    )
    parser.add_argument(
        "--macro",
        default="data/virtual_worlds/population_prior_v1_2k/macro_observables.csv",
    )
    parser.add_argument(
        "--radius-state-observables",
        default="data/virtual_worlds/population_prior_v1_2k/radius_state_observable_decomposition.csv",
    )
    parser.add_argument(
        "--transforms",
        default="data/virtual_worlds/labp_closure_v1_radius/transforms.json",
    )
    parser.add_argument("--outdir", default="results/labp/latent_head_consistency")
    parser.add_argument("--figure", default="figures/draft/latent_head_consistency_v1.png")
    parser.add_argument("--si-md", default="manuscript/supplementary_tables/latent_head_consistency_v1.md")
    parser.add_argument("--si-csv", default="manuscript/supplementary_tables/latent_head_consistency_v1.csv")
    args = parser.parse_args()

    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    figure = ROOT / args.figure
    figure.parent.mkdir(parents=True, exist_ok=True)

    predictions = pd.read_csv(ROOT / args.predictions)
    macro = pd.read_csv(ROOT / args.macro)
    components = pd.read_csv(ROOT / args.radius_state_observables)
    transforms = json.loads((ROOT / args.transforms).read_text(encoding="utf-8"))
    floors = dict(zip(transforms["observable_targets"], transforms["observable_log10_floor"]))

    recomputed = recompute_from_predicted_latents(predictions, components, macro)
    metrics = metric_table(recomputed, floors)
    by_observable = metric_by_observable(recomputed, floors)
    corr = correlation_distance_table(recomputed)

    metrics.to_csv(outdir / "metrics.csv", index=False)
    by_observable.to_csv(outdir / "metrics_by_observable.csv", index=False)
    corr.to_csv(outdir / "correlation_distance.csv", index=False)
    recomputed.to_csv(outdir / "predictions_recomputed.csv", index=False)

    write_markdown(outdir / "summary.md", metrics, by_observable, corr)
    si_md = ROOT / args.si_md
    si_csv = ROOT / args.si_csv
    si_md.parent.mkdir(parents=True, exist_ok=True)
    si_csv.parent.mkdir(parents=True, exist_ok=True)
    write_markdown(si_md, metrics, by_observable, corr)
    metrics.to_csv(si_csv, index=False)
    plot_summary(by_observable, corr, figure)
    print(f"Wrote {outdir / 'summary.md'}")
    print(f"Wrote {figure}")


def recompute_from_predicted_latents(
    predictions: pd.DataFrame,
    components: pd.DataFrame,
    macro: pd.DataFrame,
) -> pd.DataFrame:
    long_predictions = prediction_radius_state_long(predictions)
    component_coefficients = components.copy()
    for observable in OBSERVABLES:
        contribution = component_coefficients[f"{observable}_contribution_proxy"].to_numpy(dtype=float)
        population_fraction = component_coefficients["population_fraction"].to_numpy(dtype=float)
        coefficient = np.divide(
            contribution,
            population_fraction,
            out=np.zeros_like(contribution, dtype=float),
            where=population_fraction > 1.0e-300,
        )
        component_coefficients[f"{observable}_per_fraction_coeff"] = coefficient
    merged = long_predictions.merge(
        component_coefficients[
            ["world_id", "radius_bin", "state", "population_fraction"]
            + [f"{observable}_per_fraction_coeff" for observable in OBSERVABLES]
        ],
        on=["world_id", "radius_bin", "state"],
        how="left",
    )
    if merged[[f"{observable}_per_fraction_coeff" for observable in OBSERVABLES]].isna().any().any():
        raise RuntimeError("Missing radius-state observable coefficients after merge")

    rows = []
    grouped = merged.groupby(["split", "world_id"], sort=False)
    direct_cols = [f"{observable}_pred_log10" for observable in OBSERVABLES]
    true_cols = [f"{observable}_true_log10" for observable in OBSERVABLES]
    direct_lookup = predictions.set_index(["split", "world_id"])[direct_cols + true_cols]
    macro_lookup = macro.set_index("world_id")[OBSERVABLES]
    for (split, world_id), group in grouped:
        row = {
            "split": split,
            "world_id": int(world_id),
        }
        direct = direct_lookup.loc[(split, world_id)]
        for observable in OBSERVABLES:
            coeff = group[f"{observable}_per_fraction_coeff"].to_numpy(dtype=float)
            pred_fraction = group["pred_fraction"].to_numpy(dtype=float)
            true_fraction = group["true_fraction"].to_numpy(dtype=float)
            row[f"{observable}_true"] = float(macro_lookup.loc[world_id, observable])
            row[f"{observable}_true_log10"] = float(direct[f"{observable}_true_log10"])
            row[f"{observable}_direct_pred_log10"] = float(direct[f"{observable}_pred_log10"])
            row[f"{observable}_latent_recomputed"] = float(np.sum(pred_fraction * coeff))
            row[f"{observable}_true_component_recomputed"] = float(np.sum(true_fraction * coeff))
        rows.append(row)
    return pd.DataFrame(rows)


def prediction_radius_state_long(predictions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    states = [
        "s0_low_activity",
        "s1_interfacial_ros",
        "s2_radical_producing",
        "s3_sl_active",
        "s4_over_hot_consuming",
    ]
    for _, row in predictions.iterrows():
        base = {"split": row["split"], "world_id": int(row["world_id"])}
        for bin_id in range(12):
            for state in states:
                prefix = f"bin{bin_id:02d}_{state}"
                rows.append(
                    {
                        **base,
                        "radius_bin": bin_id,
                        "state": state,
                        "true_fraction": float(row[f"{prefix}_true_fraction"]),
                        "pred_fraction": float(row[f"{prefix}_pred_fraction"]),
                    }
                )
    return pd.DataFrame(rows)


def metric_table(recomputed: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    rows = []
    for split, group in recomputed.groupby("split", sort=False):
        for method in ["direct_pred", "latent_recomputed", "true_component_recomputed"]:
            per_obs = [_metric_values(group, observable, method, floors[observable]) for observable in OBSERVABLES]
            rows.append(
                {
                    "split": split,
                    "method": method,
                    "rows": int(len(group)),
                    "obs_log10_mae_mean": float(np.mean([item["log10_mae"] for item in per_obs])),
                    "obs_log10_rmse_mean": float(np.mean([item["log10_rmse"] for item in per_obs])),
                    "obs_r2_mean": float(np.mean([item["r2_log10"] for item in per_obs])),
                }
            )
    return pd.DataFrame(rows)


def metric_by_observable(recomputed: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    rows = []
    for split, group in recomputed.groupby("split", sort=False):
        for method in ["direct_pred", "latent_recomputed", "true_component_recomputed"]:
            for observable in OBSERVABLES:
                rows.append(
                    {
                        "split": split,
                        "method": method,
                        "observable": observable,
                        **_metric_values(group, observable, method, floors[observable]),
                    }
                )
    return pd.DataFrame(rows)


def _metric_values(group: pd.DataFrame, observable: str, method: str, floor: float) -> dict[str, float]:
    true_log = group[f"{observable}_true_log10"].to_numpy(dtype=float)
    if method == "direct_pred":
        pred_log = group[f"{observable}_direct_pred_log10"].to_numpy(dtype=float)
    else:
        pred_raw = group[f"{observable}_{method}"].to_numpy(dtype=float)
        pred_log = np.log10(np.maximum(pred_raw, floor))
    diff = pred_log - true_log
    return {
        "log10_mae": float(np.mean(np.abs(diff))),
        "log10_rmse": float(np.sqrt(np.mean(diff**2))),
        "r2_log10": float(_r2(true_log, pred_log)),
    }


def _r2(true: np.ndarray, pred: np.ndarray) -> float:
    denom = float(np.sum((true - true.mean()) ** 2))
    if denom <= 0.0:
        return float("nan")
    return 1.0 - float(np.sum((true - pred) ** 2)) / denom


def correlation_distance_table(recomputed: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for split, group in recomputed.groupby("split", sort=False):
        true = group[[f"{observable}_true_log10" for observable in OBSERVABLES]].to_numpy(dtype=float)
        true_corr = np.corrcoef(true, rowvar=False)
        for method in ["direct_pred", "latent_recomputed", "true_component_recomputed"]:
            if method == "direct_pred":
                pred = group[[f"{observable}_direct_pred_log10" for observable in OBSERVABLES]].to_numpy(dtype=float)
            else:
                pred = np.column_stack(
                    [
                        np.log10(
                            np.maximum(
                                group[f"{observable}_{method}"].to_numpy(dtype=float),
                                _positive_floor(group[f"{observable}_{method}"].to_numpy(dtype=float)),
                            )
                        )
                        for observable in OBSERVABLES
                    ]
                )
            pred_corr = np.corrcoef(pred, rowvar=False)
            rows.append(
                {
                    "split": split,
                    "method": method,
                    "observable_corr_distance": float(np.linalg.norm(np.nan_to_num(pred_corr - true_corr), ord="fro")),
                }
            )
    return pd.DataFrame(rows)


def _positive_floor(values: np.ndarray) -> float:
    positive = values[values > 0.0]
    if len(positive) == 0:
        return 1.0e-300
    return max(float(positive.min()) * 0.1, 1.0e-300)


def write_markdown(path: Path, metrics: pd.DataFrame, by_observable: pd.DataFrame, corr: pd.DataFrame) -> None:
    lines = [
        "# Latent-to-Observable Consistency Diagnostic",
        "",
        "This diagnostic distinguishes the current joint amortized LABP v1 implementation from a strictly latent-integrated observable graph. It substitutes predicted radius-state fractions into fixed radius-state observable-head coefficients from the virtual-world generator. The result should be interpreted as an audit of whether the learned latent decomposition carries observable information, not as a calibrated experimental predictor.",
        "",
        "## Summary Metrics",
        "",
        metrics.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Correlation Distances",
        "",
        corr.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Per-Observable Metrics",
        "",
        by_observable.to_markdown(index=False, floatfmt=".4g"),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def plot_summary(by_observable: pd.DataFrame, corr: pd.DataFrame, figure: Path) -> None:
    test = by_observable[by_observable["split"] == "test"].copy()
    methods = ["direct_pred", "latent_recomputed", "true_component_recomputed"]
    colors = {
        "direct_pred": "#2a6fbb",
        "latent_recomputed": "#b34d2e",
        "true_component_recomputed": "#777777",
    }
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True)
    x = np.arange(len(OBSERVABLES))
    width = 0.25
    for idx, method in enumerate(methods):
        subset = test[test["method"] == method].set_index("observable").loc[OBSERVABLES]
        axes[0].bar(x + (idx - 1) * width, subset["log10_mae"], width=width, label=method, color=colors[method])
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(OBSERVABLES)
    axes[0].set_ylabel("test log10 MAE")
    axes[0].set_title("A. Observable reconstruction")
    axes[0].grid(axis="y", alpha=0.25)

    corr_test = corr[corr["split"] == "test"].set_index("method").loc[methods]
    axes[1].bar(
        np.arange(len(methods)),
        corr_test["observable_corr_distance"],
        color=[colors[method] for method in methods],
    )
    axes[1].set_xticks(np.arange(len(methods)))
    axes[1].set_xticklabels(methods, rotation=25, ha="right")
    axes[1].set_ylabel("correlation matrix distance")
    axes[1].set_title("B. Correlation structure")
    axes[1].grid(axis="y", alpha=0.25)
    axes[0].legend(frameon=False, fontsize=8)
    fig.savefig(figure, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()

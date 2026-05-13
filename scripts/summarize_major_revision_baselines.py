"""Summarize stronger scalar and radius no-state baselines for revision."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


RUNS = [
    {
        "model": "LABP radius-state",
        "kind": "state-resolved reference",
        "results_dir": "results/labp/labp_closure_v1_radius",
        "notes": "Radius-binned LABP with s0-s4 state decomposition.",
    },
    {
        "model": "Direct MLP no-states",
        "kind": "predictive no-state",
        "results_dir": "results/ablations/no_states/labp_closure_v1",
        "notes": "Predicts observables directly and has no latent decomposition.",
    },
    {
        "model": "Scalar linear decoder",
        "kind": "single scalar",
        "results_dir": "results/ablations/single_scalar_activity/labp_closure_v1",
        "notes": "Original one-dimensional activity bottleneck with linear observable decoder.",
    },
    {
        "model": "Scalar flexible decoder",
        "kind": "strong single scalar",
        "results_dir": "results/ablations/strong_scalar/flexible_decoder",
        "notes": "One-dimensional activity bottleneck with nonlinear MLP observable decoder.",
    },
    {
        "model": "Oracle PCA scalar",
        "kind": "oracle scalar reconstruction",
        "results_dir": "results/ablations/strong_scalar/pca_oracle",
        "notes": "One-dimensional PCA bottleneck computed from true observables; upper-bound scalar reconstruction diagnostic.",
    },
    {
        "model": "Radius no-state",
        "kind": "capacity-matched no-state population",
        "results_dir": "results/ablations/radius_no_state/labp_closure_v1_radius",
        "notes": "Same radius-binned split and comparable trunk as LABP radius model, but predicts only radius-bin fractions and no activity states.",
    },
]


def main() -> None:
    outdir = ROOT / "results/ablations/major_revision_baselines"
    outdir.mkdir(parents=True, exist_ok=True)
    rows = []
    for run in RUNS:
        result_dir = ROOT / run["results_dir"]
        metrics = pd.read_csv(result_dir / "metrics.csv")
        test = metrics[metrics["split"].eq("test")].iloc[0].to_dict()
        corr = test.get("observable_corr_distance")
        pred_path = result_dir / "predictions_test.csv"
        if pd.isna(corr) and pred_path.exists():
            corr = observable_corr_distance(pd.read_csv(pred_path))
        row = {
            "model": run["model"],
            "kind": run["kind"],
            "test_rows": int(test["rows"]),
            "obs_log10_mae_mean": float(test["obs_log10_mae_mean"]),
            "obs_log10_rmse_mean": float(test["obs_log10_rmse_mean"]),
            "obs_r2_mean": float(test["obs_r2_mean"]),
            "observable_corr_distance": float(corr) if corr is not None and not pd.isna(corr) else np.nan,
            "state_fraction_mae_mean": _as_float(test.get("state_fraction_mae_mean")),
            "radius_state_fraction_mae_mean": _as_float(test.get("radius_state_fraction_mae_mean")),
            "radius_fraction_mae_mean": _as_float(test.get("radius_fraction_mae_mean")),
            "notes": run["notes"],
            "results_dir": run["results_dir"],
        }
        rows.append(row)
    frame = pd.DataFrame(rows)
    frame.to_csv(outdir / "summary.csv", index=False)
    write_markdown(outdir / "summary.md", frame)

    si_dir = ROOT / "manuscript/supplementary_tables"
    si_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(si_dir / "major_revision_baselines_v1.csv", index=False)
    write_markdown(si_dir / "major_revision_baselines_v1.md", frame)
    print(frame.to_string(index=False))
    print(f"Wrote {outdir / 'summary.md'}")


def observable_corr_distance(predictions: pd.DataFrame) -> float:
    true_cols = [col for col in predictions.columns if col.startswith("Y_") and col.endswith("_true_log10")]
    pred_cols = [col.replace("_true_log10", "_pred_log10") for col in true_cols]
    true = predictions[true_cols].to_numpy(dtype=float)
    pred = predictions[pred_cols].to_numpy(dtype=float)
    true_corr = np.corrcoef(true, rowvar=False)
    pred_corr = np.corrcoef(pred, rowvar=False)
    return float(np.linalg.norm(np.nan_to_num(pred_corr - true_corr), ord="fro"))


def _as_float(value) -> float:
    if value is None or pd.isna(value):
        return np.nan
    return float(value)


def write_markdown(path: Path, frame: pd.DataFrame) -> None:
    lines = [
        "# Major Revision Baselines",
        "",
        "This table adds stronger scalar and radius-resolved no-state controls requested during review. The scalar controls test whether a single cavitation activity coordinate can reconstruct the four-observable response. The radius no-state control keeps radius-bin resolution but removes the activity-state dimension.",
        "",
        frame.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Interpretation",
        "",
        "- The flexible scalar decoder remains close to the original scalar bottleneck, so the scalar failure is not caused only by a linear decoder.",
        "- The oracle PCA scalar uses true observables to define the scalar and still has a large correlation-structure distance, supporting the non-equivalent-observable argument.",
        "- The radius no-state model improves over direct no-state prediction and learns radius-bin fractions, but it lacks state decomposition and remains worse than radius-state LABP in observable error.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

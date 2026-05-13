"""Evaluate an oracle one-dimensional scalar activity bottleneck.

This diagnostic fits a one-component PCA on the train split observable vector
and reconstructs SL/OH/H2O2/KI from that single scalar. It is intentionally an
oracle reconstruction baseline because the scalar is computed from the true
observable vector. If this still loses multi-observable structure, a predictive
single-scalar model has little chance of being a sufficient mechanistic
representation.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", default="data/virtual_worlds/labp_closure_v1")
    parser.add_argument("--outdir", default="results/ablations/strong_scalar/pca_oracle")
    args = parser.parse_args()

    dataset_dir = ROOT / args.dataset_dir
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    transforms = json.loads((dataset_dir / "transforms.json").read_text(encoding="utf-8"))
    observables = list(transforms["observable_targets"])

    train = np.load(dataset_dir / "train.npz")
    mean = train["y_obs"].mean(axis=0)
    centered = train["y_obs"] - mean
    _, _, vh = np.linalg.svd(centered, full_matrices=False)
    pc1 = vh[0]
    explained_variance_ratio = float(np.var(centered @ pc1) / np.sum(np.var(centered, axis=0)))

    metrics_rows = []
    obs_rows = []
    prediction_frames = []
    for split in ["train", "val", "test"]:
        data = np.load(dataset_dir / f"{split}.npz")
        y_std = data["y_obs"].astype(float)
        y_log = data["y_obs_log10"].astype(float)
        scalar = (y_std - mean) @ pc1
        pred_std = scalar[:, None] * pc1[None, :] + mean[None, :]
        pred_log = pred_std * np.asarray(transforms["observable_log10_std"]) + np.asarray(
            transforms["observable_log10_mean"]
        )
        err = pred_log - y_log
        mae = np.mean(np.abs(err), axis=0)
        rmse = np.sqrt(np.mean(err**2, axis=0))
        r2 = _r2(y_log, pred_log)
        corr_dist = _corr_distance(y_log, pred_log)
        metrics_rows.append(
            {
                "split": split,
                "rows": int(len(y_log)),
                "obs_log10_mae_mean": float(np.mean(mae)),
                "obs_log10_rmse_mean": float(np.mean(rmse)),
                "obs_r2_mean": float(np.mean(r2)),
                "observable_corr_distance": corr_dist,
                "explained_variance_ratio_train": explained_variance_ratio,
            }
        )
        for idx, observable in enumerate(observables):
            obs_rows.append(
                {
                    "split": split,
                    "observable": observable,
                    "log10_mae": float(mae[idx]),
                    "log10_rmse": float(rmse[idx]),
                    "r2_log10": float(r2[idx]),
                }
            )
        frame = pd.DataFrame({"split": split, "world_id": data["world_id"].astype(int), "activity_scalar": scalar})
        for idx, observable in enumerate(observables):
            frame[f"{observable}_true_log10"] = y_log[:, idx]
            frame[f"{observable}_pred_log10"] = pred_log[:, idx]
        prediction_frames.append(frame)

    metrics = pd.DataFrame(metrics_rows)
    obs = pd.DataFrame(obs_rows)
    predictions = pd.concat(prediction_frames, ignore_index=True)
    metrics.to_csv(outdir / "metrics.csv", index=False)
    obs.to_csv(outdir / "metrics_by_observable.csv", index=False)
    predictions.to_csv(outdir / "predictions_all_splits.csv", index=False)
    predictions[predictions["split"].eq("test")].to_csv(outdir / "predictions_test.csv", index=False)
    write_markdown(outdir / "summary.md", metrics, obs, pc1, observables)
    print(f"Wrote {outdir / 'summary.md'}")
    print(metrics.to_string(index=False))


def _r2(true: np.ndarray, pred: np.ndarray) -> np.ndarray:
    ss_res = np.sum((true - pred) ** 2, axis=0)
    ss_tot = np.sum((true - true.mean(axis=0)) ** 2, axis=0)
    return 1.0 - ss_res / np.clip(ss_tot, 1.0e-30, None)


def _corr_distance(true: np.ndarray, pred: np.ndarray) -> float:
    true_corr = np.corrcoef(true, rowvar=False)
    pred_corr = np.corrcoef(pred, rowvar=False)
    return float(np.linalg.norm(np.nan_to_num(pred_corr - true_corr), ord="fro"))


def write_markdown(path: Path, metrics: pd.DataFrame, obs: pd.DataFrame, pc1: np.ndarray, observables: list[str]) -> None:
    loadings = pd.DataFrame({"observable": observables, "pc1_loading": pc1})
    lines = [
        "# Oracle PCA Scalar Bottleneck",
        "",
        "This diagnostic fits a one-dimensional PCA bottleneck on train-split observable vectors and reconstructs observables from that scalar. The scalar is computed from true observables, so this is an upper-bound reconstruction test rather than a predictive operating-condition model.",
        "",
        "## Split Metrics",
        "",
        metrics.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Test Observable Metrics",
        "",
        obs[obs["split"].eq("test")].to_markdown(index=False, floatfmt=".4g"),
        "",
        "## PC1 Loadings",
        "",
        loadings.to_markdown(index=False, floatfmt=".4g"),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

"""Run grouped / out-of-prior validation for the LABP closure.

This script creates non-random holdout splits from the existing population-prior
worlds, trains the radius-binned LABP closure on the remaining worlds, and
summarizes performance on the held-out group. The goal is to test whether the
closure generalizes across frequencies, reactor types and nuisance families
rather than only across a random world split.
"""

from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-config", default="configs/labp_closure_v1_radius.yaml")
    parser.add_argument("--outdir", default="results/labp/grouped_validation")
    parser.add_argument("--config-dir", default="configs/generated/labp_grouped_validation")
    parser.add_argument("--dataset-root", default="data/virtual_worlds/labp_grouped_validation")
    parser.add_argument("--model-dir", default="models/labp_closure/grouped_validation")
    parser.add_argument("--figure-dir", default="figures/draft/grouped_validation")
    parser.add_argument("--si-md", default="manuscript/supplementary_tables/grouped_validation_v1.md")
    parser.add_argument("--si-csv", default="manuscript/supplementary_tables/grouped_validation_v1.csv")
    parser.add_argument("--folds", default="frequency,reactor,nuclei")
    parser.add_argument("--epochs", type=int, default=450)
    parser.add_argument("--patience", type=int, default=80)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--skip-existing", action="store_true")
    parser.add_argument("--max-folds", type=int, default=0)
    args = parser.parse_args()

    outdir = ROOT / args.outdir
    config_dir = ROOT / args.config_dir
    dataset_root = ROOT / args.dataset_root
    model_dir = ROOT / args.model_dir
    figure_dir = ROOT / args.figure_dir
    for path in [outdir, config_dir, dataset_root, model_dir, figure_dir]:
        path.mkdir(parents=True, exist_ok=True)

    base_cfg = _load_yaml(ROOT / args.base_config)
    macro = pd.read_csv(ROOT / base_cfg["inputs"]["macro_csv"])
    folds = _build_folds(macro, args.folds)
    if args.max_folds and args.max_folds > 0:
        folds = folds[: args.max_folds]

    summary_rows = []
    observable_rows = []
    state_rows = []
    for fold in folds:
        fold_id = fold["fold_id"]
        cfg = _fold_config(
            base_cfg=base_cfg,
            fold=fold,
            dataset_root=dataset_root,
            result_root=outdir,
            model_dir=model_dir,
            figure_dir=figure_dir,
            epochs=args.epochs,
            patience=args.patience,
            device=args.device,
        )
        cfg_path = config_dir / f"{fold_id}.yaml"
        cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
        fold_result_dir = ROOT / cfg["outputs"]["results_dir"]
        if not args.skip_existing or not (fold_result_dir / "metrics.csv").exists():
            _run_step(["scripts/prepare_labp_closure_smoke_data.py", "--config", str(cfg_path.relative_to(ROOT))])
            _run_step(["scripts/train_labp_closure_smoke.py", "--config", str(cfg_path.relative_to(ROOT))])
        summary, obs, states = _collect_fold_metrics(fold, cfg)
        summary_rows.append(summary)
        observable_rows.append(obs)
        state_rows.append(states)

    summary_frame = pd.DataFrame(summary_rows)
    observable_frame = pd.concat(observable_rows, ignore_index=True) if observable_rows else pd.DataFrame()
    state_frame = pd.concat(state_rows, ignore_index=True) if state_rows else pd.DataFrame()
    summary_frame.to_csv(outdir / "grouped_validation_summary.csv", index=False)
    observable_frame.to_csv(outdir / "grouped_validation_observables.csv", index=False)
    state_frame.to_csv(outdir / "grouped_validation_states.csv", index=False)
    write_markdown(outdir / "summary.md", summary_frame, observable_frame)
    si_md = ROOT / args.si_md
    si_csv = ROOT / args.si_csv
    si_md.parent.mkdir(parents=True, exist_ok=True)
    si_csv.parent.mkdir(parents=True, exist_ok=True)
    write_markdown(si_md, summary_frame, observable_frame)
    summary_frame.to_csv(si_csv, index=False)
    print(f"Wrote {outdir / 'summary.md'}")
    print(f"Wrote {si_md}")
    print(summary_frame.to_string(index=False))


def _build_folds(macro: pd.DataFrame, folds_spec: str) -> list[dict]:
    requested = {item.strip() for item in folds_spec.split(",") if item.strip()}
    folds = []
    if "frequency" in requested:
        for value in sorted(macro["frequency_Hz"].unique()):
            folds.append(
                {
                    "fold_type": "leave_frequency",
                    "fold_label": f"{int(round(float(value) / 1000.0))}_kHz",
                    "column": "frequency_Hz",
                    "value": float(value),
                }
            )
    if "reactor" in requested:
        for value in sorted(macro["reactor_type"].unique()):
            folds.append(
                {
                    "fold_type": "leave_reactor",
                    "fold_label": str(value),
                    "column": "reactor_type",
                    "value": str(value),
                }
            )
    if "nuclei" in requested:
        for value in sorted(macro["nuclei_mode"].unique()):
            folds.append(
                {
                    "fold_type": "leave_nuclei",
                    "fold_label": str(value),
                    "column": "nuclei_mode",
                    "value": str(value),
                }
            )
    for fold in folds:
        label = str(fold["fold_label"]).replace(".", "p").replace("/", "_")
        fold["fold_id"] = f"{fold['fold_type']}_{label}"
    return folds


def _fold_config(
    base_cfg: dict,
    fold: dict,
    dataset_root: Path,
    result_root: Path,
    model_dir: Path,
    figure_dir: Path,
    epochs: int,
    patience: int,
    device: str,
) -> dict:
    cfg = copy.deepcopy(base_cfg)
    fold_id = fold["fold_id"]
    cfg["run"]["name"] = f"labp_grouped_{fold_id}"
    cfg["run"]["seed"] = int(base_cfg["run"].get("seed", 20260624)) + _stable_seed_offset(fold_id)
    cfg["outputs"]["dataset_dir"] = str((dataset_root / fold_id).relative_to(ROOT))
    cfg["outputs"]["results_dir"] = str((result_root / fold_id).relative_to(ROOT))
    cfg["outputs"]["model_dir"] = str(model_dir.relative_to(ROOT))
    cfg["outputs"]["figure"] = str((figure_dir / f"{fold_id}.png").relative_to(ROOT))
    cfg["data"]["split_strategy"] = {
        "type": "holdout_column",
        "column": fold["column"],
        "value": fold["value"],
    }
    cfg["training"]["epochs"] = int(epochs)
    cfg["training"]["patience"] = int(patience)
    cfg["training"]["device"] = device
    return cfg


def _stable_seed_offset(text: str) -> int:
    return sum((idx + 1) * ord(char) for idx, char in enumerate(text)) % 10000


def _run_step(command: list[str]) -> None:
    full = [sys.executable, *command]
    print("+", " ".join(full), flush=True)
    subprocess.run(full, cwd=ROOT, check=True)


def _collect_fold_metrics(fold: dict, cfg: dict) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    results_dir = ROOT / cfg["outputs"]["results_dir"]
    metrics = pd.read_csv(results_dir / "metrics.csv")
    obs = pd.read_csv(results_dir / "metrics_by_observable.csv")
    states = pd.read_csv(results_dir / "metrics_by_state.csv")
    predictions = pd.read_csv(results_dir / "predictions_test.csv")
    test = metrics[metrics["split"] == "test"].iloc[0].to_dict()
    corr_distance = _observable_corr_distance(predictions)
    row = {
        "fold_id": fold["fold_id"],
        "fold_type": fold["fold_type"],
        "holdout_column": fold["column"],
        "holdout_value": fold["value"],
        "test_rows": int(test["rows"]),
        "obs_log10_mae_mean": float(test["obs_log10_mae_mean"]),
        "obs_log10_rmse_mean": float(test["obs_log10_rmse_mean"]),
        "obs_r2_mean": float(test["obs_r2_mean"]),
        "state_fraction_mae_mean": float(test["state_fraction_mae_mean"]),
        "radius_state_fraction_mae_mean": float(test["radius_state_fraction_mae_mean"]),
        "observable_corr_distance": corr_distance,
    }
    obs = obs[obs["split"] == "test"].copy()
    states = states[states["split"] == "test"].copy()
    for frame in [obs, states]:
        frame.insert(0, "fold_id", fold["fold_id"])
        frame.insert(1, "fold_type", fold["fold_type"])
        frame.insert(2, "holdout_value", fold["value"])
    return row, obs, states


def _observable_corr_distance(predictions: pd.DataFrame) -> float:
    true_cols = [c for c in predictions.columns if c.startswith("Y_") and c.endswith("_true_log10")]
    pred_cols = [c.replace("_true_log10", "_pred_log10") for c in true_cols]
    if len(true_cols) < 2 or len(predictions) < 3:
        return float("nan")
    true = predictions[true_cols].to_numpy(dtype=float)
    pred = predictions[pred_cols].to_numpy(dtype=float)
    true_corr = np.corrcoef(true, rowvar=False)
    pred_corr = np.corrcoef(pred, rowvar=False)
    return float(np.linalg.norm(np.nan_to_num(pred_corr - true_corr), ord="fro"))


def write_markdown(path: Path, summary: pd.DataFrame, observable: pd.DataFrame) -> None:
    lines = [
        "# LABP Grouped / Out-of-Prior Validation",
        "",
        "These folds train the radius-binned LABP closure on all worlds outside a held-out group and evaluate on the held-out group. This is a stricter diagnostic than the random train/validation/test split because the test set contains an unseen frequency, reactor type or nuclei family.",
        "",
        "## Fold Summary",
        "",
        summary.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Mean By Fold Type",
        "",
        summary.groupby("fold_type")[
            [
                "obs_log10_mae_mean",
                "state_fraction_mae_mean",
                "radius_state_fraction_mae_mean",
                "observable_corr_distance",
            ]
        ]
        .mean()
        .reset_index()
        .to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Observable Metrics",
        "",
    ]
    if observable.empty:
        lines.append("No observable metrics were collected.")
    else:
        lines.append(observable.to_markdown(index=False, floatfmt=".4g"))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


if __name__ == "__main__":
    main()

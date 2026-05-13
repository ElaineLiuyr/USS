"""Train reduced-chemistry residual correction models."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models.residual_correction import (  # noqa: E402
    ResidualCorrectionSpec,
    TARGET_TO_LOW_HIGH,
    build_residual_model,
    evaluate_predictions,
    prepare_features,
    target_frame,
    valid_training_rows,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/residual_correction_v0.yaml")
    args = parser.parse_args()

    cfg = load_yaml(ROOT / args.config)
    seed = int(cfg["run"]["seed"])
    targets = tuple(cfg["training"]["targets"])
    spec = ResidualCorrectionSpec(
        target_clip_min=float(cfg["training"]["target_clip_min"]),
        target_clip_max=float(cfg["training"]["target_clip_max"]),
        random_state=seed,
    )
    data = pd.read_csv(ROOT / cfg["inputs"]["high_fidelity_dataset"])
    mask = valid_training_rows(data, targets)
    data = data[mask].copy()
    features = prepare_features(data)
    targets_frame = target_frame(data, targets, spec)

    results_dir = ROOT / cfg["outputs"]["results_dir"]
    model_path = ROOT / cfg["outputs"]["model_file"]
    results_dir.mkdir(parents=True, exist_ok=True)
    model_path.parent.mkdir(parents=True, exist_ok=True)

    models = {}
    metrics_rows = []
    prediction_frames = []
    for target in targets:
        model = build_residual_model(random_state=seed)
        train_idx = data["hf_split"].eq("train")
        model.fit(features.loc[train_idx], targets_frame.loc[train_idx, target])
        models[target] = model

        split_predictions = []
        for split in ["train", "val", "test"]:
            split_idx = data["hf_split"].eq(split)
            if not split_idx.any():
                continue
            y_true = targets_frame.loc[split_idx, target].to_numpy(dtype=float)
            y_pred = model.predict(features.loc[split_idx])
            low_col, high_col = TARGET_TO_LOW_HIGH[target]
            metrics_rows.append(
                evaluate_predictions(
                    split=split,
                    target=target,
                    y_true_delta=y_true,
                    y_pred_delta=y_pred,
                    low_values=data.loc[split_idx, low_col].to_numpy(dtype=float),
                    high_values=data.loc[split_idx, high_col].to_numpy(dtype=float),
                )
            )
            split_predictions.append(
                pd.DataFrame(
                    {
                        "sample_id": data.loc[split_idx, "sample_id"].to_numpy(),
                        "hf_split": split,
                        "target": target,
                        "delta_true_clipped": y_true,
                        "delta_pred": y_pred,
                    }
                )
            )
        prediction_frames.extend(split_predictions)

    metrics = pd.DataFrame(metrics_rows)
    predictions = pd.concat(prediction_frames, ignore_index=True, sort=False)
    metrics.to_csv(results_dir / "metrics.csv", index=False)
    predictions.to_csv(results_dir / "predictions.csv", index=False)
    write_summary(results_dir / "summary.md", metrics, cfg, len(data), int(mask.sum()))

    artifact = {
        "models": models,
        "config": cfg,
        "targets": targets,
        "target_clip_min": spec.target_clip_min,
        "target_clip_max": spec.target_clip_max,
    }
    joblib.dump(artifact, model_path)
    (results_dir / "run_summary.json").write_text(
        json.dumps(
            {
                "run_name": cfg["run"]["name"],
                "rows_after_filter": int(len(data)),
                "targets": list(targets),
                "model_file": str(model_path.relative_to(ROOT)),
                "results_dir": str(results_dir.relative_to(ROOT)),
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Wrote {results_dir / 'summary.md'}")
    print(f"Wrote {model_path}")
    print(metrics.to_string(index=False))


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def write_summary(path: Path, metrics: pd.DataFrame, cfg: dict, rows: int, valid_rows: int) -> None:
    primary_targets = set(cfg["training"]["primary_targets"])
    primary = metrics[metrics["target"].isin(primary_targets)].copy()
    lines = [
        "# Residual Correction v0",
        "",
        "The residual model learns clipped log-space corrections:",
        "",
        "`log10(q_high + eps) = log10(q_low + eps) + Delta_theta(x)`",
        "",
        f"- Training/evaluation rows after filtering reduced-chemistry failures: {rows}.",
        f"- Valid target rows: {valid_rows}.",
        f"- Target clip range: [{cfg['training']['target_clip_min']}, {cfg['training']['target_clip_max']}].",
        "",
        "## Primary Targets",
        "",
        primary.to_markdown(index=False),
        "",
        "## All Targets",
        "",
        metrics.to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "- This v0 model is a correction target surrogate, not a calibrated chemistry model.",
        "- Corrected phase maps should be interpreted as a mechanism-sensitivity visualization.",
        "- The no-HF paired ablation can now be revisited after corrected maps are generated.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

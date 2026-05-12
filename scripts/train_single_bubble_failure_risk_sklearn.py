"""Train a sklearn failure-risk model for single-bubble solver failures."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/single_bubble_surrogate_v1.yaml")
    parser.add_argument("--run-name", default="surrogate_v1_failure_risk_hgb")
    parser.add_argument("--max-iter", type=int, default=300)
    args = parser.parse_args()

    cfg = _load_yaml(ROOT / args.config)
    data_dir = ROOT / cfg["dataset"]["output_dir"]
    results_dir = ROOT / cfg["outputs"]["results_dir"] / args.run_name
    model_dir = ROOT / cfg["outputs"]["model_dir"]
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "predictions").mkdir(exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)

    train = _load_npz(data_dir / "failure_train.npz")
    model = HistGradientBoostingClassifier(
        max_iter=int(args.max_iter),
        learning_rate=0.05,
        l2_regularization=0.01,
        class_weight="balanced",
        random_state=int(cfg["run"]["seed"]) + 31,
    )
    model.fit(train["X"], train["y"])

    val = _load_npz(data_dir / "failure_val.npz")
    val_prob = model.predict_proba(val["X"])[:, 1]
    threshold_table = _threshold_table(val["y"], val_prob)
    threshold_table.to_csv(results_dir / "threshold_candidates.csv", index=False)
    best_threshold = float(threshold_table.sort_values(["f2", "precision"], ascending=False).iloc[0]["threshold"])

    metrics_rows = []
    topk_rows = []
    for split in ["train", "val", "test", "ood_frequency", "ood_radius"]:
        data = _load_npz(data_dir / f"failure_{split}.npz")
        prob = model.predict_proba(data["X"])[:, 1]
        metrics_rows.append(_metrics(split, data["y"], prob, best_threshold))
        topk_rows.extend(_top_fraction_rows(split, data["y"], prob))
        pd.DataFrame(
            {
                "sample_id": data["sample_id"],
                "failure_true": data["y"].astype(int),
                "failure_probability": prob,
                "failure_pred": (prob >= best_threshold).astype(int),
            }
        ).to_csv(results_dir / "predictions" / f"{split}.csv", index=False)

    metrics = pd.DataFrame(metrics_rows)
    topk = pd.DataFrame(topk_rows)
    metrics.to_csv(results_dir / "metrics.csv", index=False)
    topk.to_csv(results_dir / "top_fraction_recall.csv", index=False)

    model_path = model_dir / f"{args.run_name}.joblib"
    joblib.dump(
        {
            "model": model,
            "threshold": best_threshold,
            "config": cfg,
            "input_transforms": json.loads((data_dir / "transforms.json").read_text(encoding="utf-8")),
        },
        model_path,
    )
    (results_dir / "run_summary.json").write_text(
        json.dumps(
            {
                "run_name": args.run_name,
                "model": "HistGradientBoostingClassifier",
                "checkpoint": str(model_path.relative_to(ROOT)),
                "threshold": best_threshold,
                "max_iter": int(args.max_iter),
                "note": "Use as failure-risk ranking signal; hard threshold is unstable because failures are very rare.",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Wrote {results_dir}")
    print(f"Wrote {model_path}")
    print(metrics.to_string(index=False))
    print(topk.to_string(index=False))


def _threshold_table(y_true: np.ndarray, y_prob: np.ndarray) -> pd.DataFrame:
    precision, recall, thresholds = precision_recall_curve(y_true, y_prob)
    rows = []
    for p, r, threshold in zip(precision[:-1], recall[:-1], thresholds):
        rows.append(
            {
                "threshold": float(threshold),
                "precision": float(p),
                "recall": float(r),
                "f1": _fbeta(p, r, beta=1.0),
                "f2": _fbeta(p, r, beta=2.0),
            }
        )
    return pd.DataFrame(rows)


def _metrics(split: str, y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> dict:
    y_pred = y_prob >= threshold
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0.0, 1.0]).ravel()
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    return {
        "split": split,
        "rows": int(len(y_true)),
        "positives": int(y_true.sum()),
        "positive_fraction": float(y_true.mean()),
        "roc_auc": _roc_auc(y_true, y_prob),
        "average_precision": _average_precision(y_true, y_prob),
        "threshold": threshold,
        "precision_at_threshold": float(precision),
        "recall_at_threshold": float(recall),
        "f1_at_threshold": _fbeta(precision, recall, beta=1.0),
        "f2_at_threshold": _fbeta(precision, recall, beta=2.0),
        "true_positive": int(tp),
        "false_positive": int(fp),
        "false_negative": int(fn),
        "true_negative": int(tn),
    }


def _top_fraction_rows(split: str, y_true: np.ndarray, y_prob: np.ndarray) -> list[dict]:
    order = np.argsort(-y_prob)
    positives = max(int(y_true.sum()), 1)
    rows = []
    for fraction in [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.10]:
        k = max(1, int(round(len(y_true) * fraction)))
        hits = int(y_true[order[:k]].sum())
        rows.append(
            {
                "split": split,
                "top_fraction": fraction,
                "top_k": k,
                "hits": hits,
                "positives": int(y_true.sum()),
                "recall": hits / positives,
            }
        )
    return rows


def _fbeta(precision: float, recall: float, beta: float) -> float:
    if precision <= 0 and recall <= 0:
        return 0.0
    beta2 = beta * beta
    return float((1.0 + beta2) * precision * recall / (beta2 * precision + recall))


def _roc_auc(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    if len(np.unique(y_true)) < 2:
        return float("nan")
    return float(roc_auc_score(y_true, y_prob))


def _average_precision(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    if len(np.unique(y_true)) < 2:
        return float("nan")
    return float(average_precision_score(y_true, y_prob))


def _load_npz(path: Path) -> dict[str, np.ndarray]:
    with np.load(path) as data:
        return {key: data[key] for key in data.files}


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


if __name__ == "__main__":
    main()

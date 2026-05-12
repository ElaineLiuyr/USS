"""Train a classifier for low-fidelity single-bubble solver failures."""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import yaml
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models.single_bubble_surrogate import BinaryMLPClassifier


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/single_bubble_surrogate_v1.yaml")
    parser.add_argument("--run-name", default="surrogate_v1_failure_classifier")
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--device", default=None)
    args = parser.parse_args()

    cfg = _load_yaml(ROOT / args.config)
    classifier_cfg = dict(cfg["failure_classifier"])
    seed = int(cfg["run"]["seed"]) + 17
    _set_seed(seed)

    data_dir = ROOT / cfg["dataset"]["output_dir"]
    transforms = json.loads((data_dir / "transforms.json").read_text(encoding="utf-8"))
    input_dim = len(transforms["input_features"])
    train = _load_npz(data_dir / "failure_train.npz")
    val = _load_npz(data_dir / "failure_val.npz")
    epochs = int(args.epochs or classifier_cfg["epochs"])
    batch_size = int(classifier_cfg["batch_size"])
    device = _select_device(args.device or classifier_cfg.get("device", "auto"))

    model = BinaryMLPClassifier(
        input_dim=input_dim,
        hidden_dims=tuple(int(x) for x in classifier_cfg["hidden_dims"]),
        dropout=float(classifier_cfg.get("dropout", 0.0)),
    ).to(device)

    positives = float(train["y"].sum())
    negatives = float(len(train["y"]) - positives)
    if positives <= 0:
        raise ValueError("No positive failure rows in training split")
    pos_weight = torch.tensor([negatives / positives], dtype=torch.float32, device=device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=float(classifier_cfg["learning_rate"]),
        weight_decay=float(classifier_cfg["weight_decay"]),
    )

    train_loader = _loader(train["X"], train["y"], batch_size, shuffle=True, num_workers=int(classifier_cfg["num_workers"]))
    val_loader = _loader(val["X"], val["y"], batch_size, shuffle=False, num_workers=int(classifier_cfg["num_workers"]))

    results_dir = ROOT / cfg["outputs"]["results_dir"] / args.run_name
    model_dir = ROOT / cfg["outputs"]["model_dir"]
    results_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)

    best_score = -math.inf
    best_epoch = 0
    best_state = None
    patience = int(classifier_cfg["patience"])
    history_rows = []
    start = time.perf_counter()
    for epoch in range(1, epochs + 1):
        train_loss = _train_epoch(model, train_loader, optimizer, criterion, device)
        val_loss, val_prob = _eval_epoch(model, val_loader, criterion, device)
        val_score = _average_precision(val["y"], val_prob)
        elapsed = time.perf_counter() - start
        history_rows.append(
            {
                "epoch": epoch,
                "train_bce": train_loss,
                "val_bce": val_loss,
                "val_average_precision": val_score,
                "elapsed_s": elapsed,
            }
        )
        print(f"epoch={epoch:03d} train_bce={train_loss:.6f} val_bce={val_loss:.6f} val_ap={val_score:.6f}")
        if val_score > best_score:
            best_score = val_score
            best_epoch = epoch
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
        elif epoch - best_epoch >= patience:
            print(f"Early stopping at epoch {epoch}; best epoch {best_epoch}")
            break

    if best_state is not None:
        model.load_state_dict(best_state)

    val_prob = _predict(model, val["X"], batch_size, device)
    threshold_table = _threshold_table(val["y"], val_prob)
    threshold_table.to_csv(results_dir / "threshold_candidates.csv", index=False)
    best_threshold = float(threshold_table.sort_values(["f2", "precision"], ascending=False).iloc[0]["threshold"])

    metrics_rows = []
    predictions_dir = results_dir / "predictions"
    predictions_dir.mkdir(exist_ok=True)
    for split in ["train", "val", "test", "ood_frequency", "ood_radius"]:
        data = _load_npz(data_dir / f"failure_{split}.npz")
        prob = _predict(model, data["X"], batch_size, device)
        metrics_rows.append(_metrics(split, data["y"], prob, best_threshold))
        pd.DataFrame(
            {
                "sample_id": data["sample_id"],
                "failure_true": data["y"].astype(int),
                "failure_probability": prob,
                "failure_pred": (prob >= best_threshold).astype(int),
            }
        ).to_csv(predictions_dir / f"{split}.csv", index=False)

    history = pd.DataFrame(history_rows)
    metrics = pd.DataFrame(metrics_rows)
    history.to_csv(results_dir / "history.csv", index=False)
    metrics.to_csv(results_dir / "metrics.csv", index=False)

    checkpoint_path = model_dir / f"{args.run_name}.pt"
    torch.save(
        {
            "model_type": "failure_classifier_mlp",
            "model_state_dict": model.state_dict(),
            "input_features": transforms["input_features"],
            "input_mean": transforms["input_mean"],
            "input_std": transforms["input_std"],
            "hidden_dims": classifier_cfg["hidden_dims"],
            "dropout": classifier_cfg.get("dropout", 0.0),
            "threshold": best_threshold,
            "best_epoch": best_epoch,
            "best_val_average_precision": best_score,
            "config": cfg,
        },
        checkpoint_path,
    )
    (results_dir / "run_summary.json").write_text(
        json.dumps(
            {
                "run_name": args.run_name,
                "checkpoint": str(checkpoint_path.relative_to(ROOT)),
                "device": str(device),
                "pos_weight": float(pos_weight.detach().cpu().item()),
                "best_epoch": best_epoch,
                "best_val_average_precision": best_score,
                "threshold": best_threshold,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Wrote {results_dir}")
    print(f"Wrote {checkpoint_path}")
    print(metrics.to_string(index=False))


def _train_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    criterion: nn.Module,
    device: torch.device,
) -> float:
    model.train()
    total_loss = 0.0
    total_rows = 0
    for x, y in loader:
        x = x.to(device)
        y = y.to(device)
        optimizer.zero_grad(set_to_none=True)
        loss = criterion(model(x), y)
        loss.backward()
        optimizer.step()
        rows = x.shape[0]
        total_loss += float(loss.detach().cpu()) * rows
        total_rows += rows
    return total_loss / max(total_rows, 1)


@torch.no_grad()
def _eval_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
) -> tuple[float, np.ndarray]:
    model.eval()
    total_loss = 0.0
    total_rows = 0
    probs = []
    for x, y in loader:
        x = x.to(device)
        y = y.to(device)
        logits = model(x)
        loss = criterion(logits, y)
        rows = x.shape[0]
        total_loss += float(loss.detach().cpu()) * rows
        total_rows += rows
        probs.append(torch.sigmoid(logits).detach().cpu().numpy())
    return total_loss / max(total_rows, 1), np.concatenate(probs)


@torch.no_grad()
def _predict(
    model: nn.Module,
    x: np.ndarray,
    batch_size: int,
    device: torch.device,
) -> np.ndarray:
    model.eval()
    loader = DataLoader(TensorDataset(torch.from_numpy(x).float()), batch_size=batch_size, shuffle=False)
    chunks = []
    for (batch_x,) in loader:
        chunks.append(torch.sigmoid(model(batch_x.to(device))).detach().cpu().numpy())
    return np.concatenate(chunks)


def _threshold_table(y_true: np.ndarray, y_prob: np.ndarray) -> pd.DataFrame:
    precision, recall, thresholds = precision_recall_curve(y_true, y_prob)
    rows = []
    for p, r, threshold in zip(precision[:-1], recall[:-1], thresholds):
        f1 = _fbeta(p, r, beta=1.0)
        f2 = _fbeta(p, r, beta=2.0)
        rows.append({"threshold": float(threshold), "precision": float(p), "recall": float(r), "f1": f1, "f2": f2})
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


def _loader(
    x: np.ndarray,
    y: np.ndarray,
    batch_size: int,
    shuffle: bool,
    num_workers: int,
) -> DataLoader:
    return DataLoader(
        TensorDataset(torch.from_numpy(x).float(), torch.from_numpy(y).float()),
        batch_size=batch_size,
        shuffle=shuffle,
        num_workers=num_workers,
    )


def _load_npz(path: Path) -> dict[str, np.ndarray]:
    with np.load(path) as data:
        return {key: data[key] for key in data.files}


def _select_device(name: str | None) -> torch.device:
    if name is None or name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(name)


def _set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


if __name__ == "__main__":
    main()

"""Train MLP and Fourier-feature MLP baselines for S_phi."""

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
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models.single_bubble_surrogate import SurrogateArchitecture, build_surrogate_model


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/single_bubble_surrogate_v1.yaml")
    parser.add_argument("--model-type", choices=["mlp", "fourier_mlp", "moe_mlp"], default="mlp")
    parser.add_argument("--run-name", default=None)
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--device", default=None)
    parser.add_argument("--loss", choices=["mse", "weighted_mse"], default=None)
    parser.add_argument("--ignore-sample-weights", action="store_true")
    args = parser.parse_args()

    cfg = _load_yaml(ROOT / args.config)
    seed = int(cfg["run"]["seed"])
    _set_seed(seed)

    data_dir = ROOT / cfg["dataset"]["output_dir"]
    transforms = json.loads((data_dir / "transforms.json").read_text(encoding="utf-8"))
    input_features = transforms["input_features"]
    target_features = transforms["target_features"]

    train = _load_npz(data_dir / "train.npz")
    val = _load_npz(data_dir / "val.npz")
    if args.ignore_sample_weights:
        train["sample_weight"] = np.ones(len(train["X"]), dtype=np.float32)
        val["sample_weight"] = np.ones(len(val["X"]), dtype=np.float32)

    train_cfg = dict(cfg["training"])
    epochs = int(args.epochs or train_cfg["epochs"])
    batch_size = int(args.batch_size or train_cfg["batch_size"])
    device = _select_device(args.device or train_cfg.get("device", "auto"))
    loss_name = args.loss or train_cfg.get("loss", "mse")

    model_cfg = cfg["models"][args.model_type]
    arch = SurrogateArchitecture(
        input_dim=len(input_features),
        output_dim=len(target_features),
        hidden_dims=tuple(int(x) for x in model_cfg["hidden_dims"]),
        dropout=float(model_cfg.get("dropout", 0.0)),
        fourier_features=int(model_cfg.get("fourier_features", 64)),
        fourier_scale=float(model_cfg.get("fourier_scale", 1.0)),
        num_experts=int(model_cfg.get("num_experts", 4)),
        gate_hidden_dims=tuple(int(x) for x in model_cfg.get("gate_hidden_dims", [128])),
    )
    model = build_surrogate_model(args.model_type, arch, seed=seed).to(device)

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=float(train_cfg["learning_rate"]),
        weight_decay=float(train_cfg["weight_decay"]),
    )
    target_weights = _target_weights(target_features, train_cfg.get("target_weights", {}), device)
    train_loader = _loader(
        train["X"],
        train["y"],
        train.get("sample_weight"),
        batch_size,
        shuffle=True,
        num_workers=int(train_cfg["num_workers"]),
    )
    val_loader = _loader(
        val["X"],
        val["y"],
        val.get("sample_weight"),
        batch_size,
        shuffle=False,
        num_workers=int(train_cfg["num_workers"]),
    )

    run_name = args.run_name or f"{cfg['run']['name']}_{args.model_type}"
    results_dir = ROOT / cfg["outputs"]["results_dir"] / run_name
    model_dir = ROOT / cfg["outputs"]["model_dir"]
    results_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)

    best_state = None
    best_val = math.inf
    best_epoch = 0
    patience = int(train_cfg["patience"])
    history_rows = []
    start = time.perf_counter()

    for epoch in range(1, epochs + 1):
        train_loss = _train_epoch(model, train_loader, optimizer, loss_name, target_weights, device)
        val_loss = _eval_loss(model, val_loader, loss_name, target_weights, device)
        elapsed = time.perf_counter() - start
        history_rows.append(
            {
                "epoch": epoch,
                "train_mse": train_loss,
                "val_mse": val_loss,
                "elapsed_s": elapsed,
            }
        )
        print(f"epoch={epoch:03d} train_mse={train_loss:.6f} val_mse={val_loss:.6f}")
        if val_loss < best_val:
            best_val = val_loss
            best_epoch = epoch
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
        elif epoch - best_epoch >= patience:
            print(f"Early stopping at epoch {epoch}; best epoch {best_epoch}")
            break

    if best_state is not None:
        model.load_state_dict(best_state)

    history = pd.DataFrame(history_rows)
    history.to_csv(results_dir / "history.csv", index=False)

    metrics = []
    per_target_rows = []
    for split in ["val", "test", "ood_frequency", "ood_radius"]:
        data = _load_npz(data_dir / f"{split}.npz")
        prediction_std = _predict(model, data["X"], batch_size, device)
        split_metrics, split_per_target = _metrics(
            split=split,
            prediction_std=prediction_std,
            y_std=data["y"],
            y_log10=data["y_log10"],
            transforms=transforms,
            target_features=target_features,
        )
        metrics.append(split_metrics)
        per_target_rows.extend(split_per_target)

    metrics_frame = pd.DataFrame(metrics)
    per_target_frame = pd.DataFrame(per_target_rows)
    metrics_frame.to_csv(results_dir / "metrics.csv", index=False)
    per_target_frame.to_csv(results_dir / "metrics_by_target.csv", index=False)

    checkpoint_path = model_dir / f"{run_name}.pt"
    torch.save(
        {
            "model_type": args.model_type,
            "model_state_dict": model.state_dict(),
            "architecture": arch.__dict__,
            "transforms": transforms,
            "config": cfg,
            "best_epoch": best_epoch,
            "best_val_mse": best_val,
        },
        checkpoint_path,
    )
    (results_dir / "run_summary.json").write_text(
        json.dumps(
            {
                "run_name": run_name,
                "model_type": args.model_type,
                "loss": loss_name,
                "ignore_sample_weights": bool(args.ignore_sample_weights),
                "device": str(device),
                "best_epoch": best_epoch,
                "best_val_mse": best_val,
                "checkpoint": str(checkpoint_path.relative_to(ROOT)),
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Wrote {results_dir}")
    print(f"Wrote {checkpoint_path}")
    print(metrics_frame.to_string(index=False))


def _train_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    loss_name: str,
    target_weights: torch.Tensor,
    device: torch.device,
) -> float:
    model.train()
    total_loss = 0.0
    total_rows = 0
    for x, y, sample_weight in loader:
        x = x.to(device)
        y = y.to(device)
        sample_weight = sample_weight.to(device)
        optimizer.zero_grad(set_to_none=True)
        loss = _loss(model(x), y, sample_weight, target_weights, loss_name)
        loss.backward()
        optimizer.step()
        rows = x.shape[0]
        total_loss += float(loss.detach().cpu()) * rows
        total_rows += rows
    return total_loss / max(total_rows, 1)


@torch.no_grad()
def _eval_loss(
    model: nn.Module,
    loader: DataLoader,
    loss_name: str,
    target_weights: torch.Tensor,
    device: torch.device,
) -> float:
    model.eval()
    total_loss = 0.0
    total_rows = 0
    for x, y, sample_weight in loader:
        x = x.to(device)
        y = y.to(device)
        sample_weight = sample_weight.to(device)
        loss = _loss(model(x), y, sample_weight, target_weights, loss_name)
        rows = x.shape[0]
        total_loss += float(loss.detach().cpu()) * rows
        total_rows += rows
    return total_loss / max(total_rows, 1)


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
        chunks.append(model(batch_x.to(device)).detach().cpu().numpy())
    return np.concatenate(chunks, axis=0)


def _metrics(
    split: str,
    prediction_std: np.ndarray,
    y_std: np.ndarray,
    y_log10: np.ndarray,
    transforms: dict,
    target_features: list[str],
) -> tuple[dict, list[dict]]:
    mean = np.asarray(transforms["target_log10_mean"], dtype=float)
    std = np.asarray(transforms["target_log10_std"], dtype=float)
    pred_log10 = prediction_std * std + mean
    true_log10 = y_log10
    error = pred_log10 - true_log10
    mae = np.mean(np.abs(error), axis=0)
    rmse = np.sqrt(np.mean(error**2, axis=0))
    r2 = _r2_score(true_log10, pred_log10)

    per_target = []
    for idx, target in enumerate(target_features):
        per_target.append(
            {
                "split": split,
                "target": target,
                "log10_mae": float(mae[idx]),
                "log10_rmse": float(rmse[idx]),
                "r2_log10": float(r2[idx]),
            }
        )
    return (
        {
            "split": split,
            "rows": int(len(y_std)),
            "log10_mae_mean": float(mae.mean()),
            "log10_rmse_mean": float(rmse.mean()),
            "r2_log10_mean": float(np.nanmean(r2)),
        },
        per_target,
    )


def _r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> np.ndarray:
    ss_res = np.sum((y_true - y_pred) ** 2, axis=0)
    centered = y_true - np.mean(y_true, axis=0, keepdims=True)
    ss_tot = np.sum(centered**2, axis=0)
    return np.where(ss_tot > 0, 1.0 - ss_res / ss_tot, np.nan)


def _loader(
    x: np.ndarray,
    y: np.ndarray,
    sample_weight: np.ndarray | None,
    batch_size: int,
    shuffle: bool,
    num_workers: int,
) -> DataLoader:
    if sample_weight is None:
        sample_weight = np.ones(len(x), dtype=np.float32)
    dataset = TensorDataset(
        torch.from_numpy(x).float(),
        torch.from_numpy(y).float(),
        torch.from_numpy(sample_weight).float(),
    )
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle, num_workers=num_workers)


def _loss(
    prediction: torch.Tensor,
    target: torch.Tensor,
    sample_weight: torch.Tensor,
    target_weights: torch.Tensor,
    loss_name: str,
) -> torch.Tensor:
    squared_error = (prediction - target) ** 2
    if loss_name == "mse":
        return squared_error.mean()
    if loss_name == "weighted_mse":
        per_sample = (squared_error * target_weights.view(1, -1)).mean(dim=1)
        denominator = torch.clamp(sample_weight.sum(), min=1.0e-12)
        return (per_sample * sample_weight).sum() / denominator
    raise ValueError(f"Unsupported loss: {loss_name}")


def _target_weights(
    target_features: list[str],
    cfg: dict,
    device: torch.device,
) -> torch.Tensor:
    default = float(cfg.get("default", 1.0)) if cfg else 1.0
    values = np.array([float(cfg.get(name, default)) if cfg else default for name in target_features], dtype=np.float32)
    mean = float(values.mean())
    if mean > 0:
        values = values / mean
    return torch.tensor(values, dtype=torch.float32, device=device)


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

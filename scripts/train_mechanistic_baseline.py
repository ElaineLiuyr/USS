"""Train leakage-safe baselines on a prepared mechanistic LABP dataset.

The script deliberately consumes the exact NPZ splits used by the strict
four-state model.  Checkpoint selection is based on validation observable MSE
for every baseline so the predictive comparison does not privilege an
architecture-specific auxiliary loss.
"""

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
import torch.nn.functional as F
import yaml
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.losses.labp_smoke_loss import state_fraction_kl, state_fraction_reverse_kl
from src.models.labp_closure import (
    LABPClosureArchitecture,
    LatentBottleneckFlexibleDecoderClosureMLP,
    ObservableOnlyClosureMLP,
    ObservableFlexibleDecoderMLP,
    RadiusNoStateClosureMLP,
    SingleScalarFlexibleDecoderClosureMLP,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/labp_mechanistic_integrated_v2_condition_4state.yaml")
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument(
        "--model",
        choices=["direct", "direct_matched", "radius_no_state", "scalar", "latent_bottleneck"],
        required=True,
    )
    parser.add_argument("--latent-dim", type=int, default=1)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--max-epochs", type=int, default=None)
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()

    cfg = load_yaml(ROOT / args.config)
    set_seed(args.seed)
    data_dir = ROOT / args.data_dir
    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    transforms = json.loads((data_dir / "transforms.json").read_text(encoding="utf-8"))
    datasets = {split: load_split(data_dir / f"{split}.npz") for split in ["train", "val", "test"]}
    observables = list(transforms["observable_targets"])
    states = list(transforms["state_targets"])
    n_bins = len(transforms["radius_bins"])
    n_cells = len(transforms["radius_state_targets"])
    if n_cells != n_bins * len(states):
        raise ValueError("Expected a complete radius-bin x state target grid")

    train_cfg = cfg["training"]
    arch = LABPClosureArchitecture(
        input_dim=len(transforms["input_features"]),
        observable_dim=len(observables),
        state_dim=len(states),
        radius_state_dim=n_cells,
        hidden_dims=tuple(int(value) for value in cfg["model"]["hidden_dims"]),
        dropout=float(cfg["model"].get("dropout", 0.0)),
    )
    if args.model == "direct":
        model = ObservableOnlyClosureMLP(arch)
        graph = "descriptors -> direct observable head"
    elif args.model == "direct_matched":
        decoder_dims = tuple(int(value) for value in cfg["model"].get("direct_decoder_hidden_dims", [256, 87]))
        model = ObservableFlexibleDecoderMLP(arch, decoder_hidden_dims=decoder_dims)
        graph = "descriptors -> capacity-matched nonlinear direct observable head"
    elif args.model == "radius_no_state":
        model = RadiusNoStateClosureMLP(arch, radius_dim=n_bins)
        graph = "descriptors -> direct observable head + auxiliary radius-only population head"
    elif args.model == "scalar":
        decoder_dims = tuple(int(value) for value in cfg["model"].get("scalar_decoder_hidden_dims", [32, 32]))
        model = SingleScalarFlexibleDecoderClosureMLP(arch, decoder_hidden_dims=decoder_dims)
        graph = "descriptors -> one scalar -> nonlinear observable decoder"
    else:
        decoder_dims = tuple(int(value) for value in cfg["model"].get("scalar_decoder_hidden_dims", [32, 32]))
        model = LatentBottleneckFlexibleDecoderClosureMLP(
            arch,
            latent_dim=args.latent_dim,
            decoder_hidden_dims=decoder_dims,
        )
        graph = f"descriptors -> {args.latent_dim}-dimensional bottleneck -> nonlinear observable decoder"
    device = select_device(args.device or train_cfg.get("device", "auto"))
    model = model.double().to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=float(train_cfg["learning_rate"]),
        weight_decay=float(train_cfg["weight_decay"]),
    )
    batch_size = int(train_cfg["batch_size"])
    loaders = {
        split: make_loader(
            data,
            n_bins,
            len(states),
            batch_size,
            shuffle=split == "train",
            num_workers=int(train_cfg.get("num_workers", 0)),
        )
        for split, data in datasets.items()
    }
    radius_weight = float(train_cfg.get("radius_state_loss_weight", 0.0))
    radius_reverse_weight = float(train_cfg.get("radius_state_reverse_kl_weight", 0.0))
    gradient_clip = float(train_cfg.get("gradient_clip_norm", 0.0))
    patience = int(train_cfg["patience"])
    epoch_limit = int(args.max_epochs if args.max_epochs is not None else train_cfg["epochs"])

    best_state: dict[str, torch.Tensor] | None = None
    best_epoch = 0
    best_val_observable = math.inf
    history: list[dict] = []
    started = time.perf_counter()
    for epoch in range(1, epoch_limit + 1):
        train_metrics = run_epoch(
            model,
            loaders["train"],
            optimizer,
            args.model,
            radius_weight,
            radius_reverse_weight,
            gradient_clip,
            device,
        )
        val_metrics = run_epoch(
            model,
            loaders["val"],
            None,
            args.model,
            radius_weight,
            radius_reverse_weight,
            0.0,
            device,
        )
        history.append(
            {
                "epoch": epoch,
                **{f"train_{key}": value for key, value in train_metrics.items()},
                **{f"val_{key}": value for key, value in val_metrics.items()},
                "elapsed_s": time.perf_counter() - started,
            }
        )
        if epoch == 1 or epoch % 25 == 0:
            print(
                f"model={args.model} epoch={epoch:04d} train={train_metrics['total']:.5f} "
                f"val={val_metrics['total']:.5f} val_obs={val_metrics['observable_mse']:.5f}"
            )
        selection_value = val_metrics["observable_mse"]
        if selection_value < best_val_observable:
            best_val_observable = selection_value
            best_epoch = epoch
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
        elif epoch - best_epoch >= patience:
            print(f"Early stopping at epoch {epoch}; best epoch {best_epoch}")
            break
    if best_state is None:
        raise RuntimeError("Training did not produce a finite validation checkpoint")
    model.load_state_dict(best_state)
    pd.DataFrame(history).to_csv(output_dir / "history.csv", index=False)

    metric_rows: list[dict] = []
    observable_rows: list[dict] = []
    prediction_frames: list[pd.DataFrame] = []
    for split, data in datasets.items():
        evaluation_loader = make_loader(
            data,
            n_bins,
            len(states),
            batch_size,
            shuffle=False,
            num_workers=int(train_cfg.get("num_workers", 0)),
        )
        prediction = predict(model, evaluation_loader, args.model, device)
        metric, by_observable, frame = evaluate(
            split,
            data,
            prediction,
            transforms,
            observables,
            n_bins,
            len(states),
        )
        metric_rows.append(metric)
        observable_rows.extend(by_observable)
        prediction_frames.append(frame)
    metrics = pd.DataFrame(metric_rows)
    metrics_by_observable = pd.DataFrame(observable_rows)
    predictions = pd.concat(prediction_frames, ignore_index=True)
    metrics.to_csv(output_dir / "metrics.csv", index=False)
    metrics_by_observable.to_csv(output_dir / "metrics_by_observable.csv", index=False)
    predictions.to_csv(output_dir / "predictions_all_splits.csv", index=False)
    predictions[predictions["split"].eq("test")].to_csv(output_dir / "predictions_test.csv", index=False)

    parameter_count = int(sum(parameter.numel() for parameter in model.parameters()))
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "architecture": arch.__dict__,
            "model": args.model,
            "graph": graph,
            "seed": args.seed,
            "parameter_count": parameter_count,
            "latent_dim": int(args.latent_dim if args.model == "latent_bottleneck" else (1 if args.model == "scalar" else 0)),
            "selection_metric": "observable_mse",
        },
        output_dir / "model.pt",
    )
    summary = {
        "model": args.model,
        "seed": args.seed,
        "graph": graph,
        "parameter_count": parameter_count,
        "latent_dim": int(args.latent_dim if args.model == "latent_bottleneck" else (1 if args.model == "scalar" else 0)),
        "best_epoch": best_epoch,
        "best_val_observable_mse": best_val_observable,
        "selection_metric": "observable_mse",
        "data_dir": str(data_dir.relative_to(ROOT)),
        "split_strategy": transforms["split_strategy"],
        "hidden_dims": list(arch.hidden_dims),
        "dropout": arch.dropout,
        "learning_rate": float(train_cfg["learning_rate"]),
        "weight_decay": float(train_cfg["weight_decay"]),
        "batch_size": batch_size,
        "epoch_limit": epoch_limit,
        "patience": patience,
    }
    (output_dir / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    test = metrics[metrics["split"].eq("test")].iloc[0]
    (output_dir / "summary.md").write_text(
        "\n".join(
            [
                f"# {args.model} condition-split baseline",
                "",
                f"- Graph: {graph}.",
                f"- Parameters: `{parameter_count}`; best epoch: `{best_epoch}`.",
                "- Checkpoint selection: validation observable MSE.",
                f"- Test mean log10 MAE: `{test['obs_log10_mae_mean']:.5f}`; mean R2: `{test['obs_r2_mean']:.5f}`.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    print(metrics.to_string(index=False))


def run_epoch(
    model: torch.nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer | None,
    model_name: str,
    radius_weight: float,
    radius_reverse_weight: float,
    gradient_clip: float,
    device: torch.device,
) -> dict[str, float]:
    training = optimizer is not None
    model.train(training)
    total_sum = observable_sum = radius_sum = 0.0
    rows = 0
    context = torch.enable_grad() if training else torch.no_grad()
    with context:
        for x, y_obs, y_radius in loader:
            x, y_obs, y_radius = x.to(device), y_obs.to(device), y_radius.to(device)
            if training:
                optimizer.zero_grad(set_to_none=True)
            pred_obs, radius_logits, _activity = forward_model(model, x, model_name)
            observable_mse = F.mse_loss(pred_obs, y_obs)
            radius_loss = torch.zeros((), dtype=x.dtype, device=device)
            if radius_logits is not None:
                radius_loss = state_fraction_kl(radius_logits, y_radius)
                if radius_reverse_weight > 0.0:
                    radius_loss = radius_loss + radius_reverse_weight * state_fraction_reverse_kl(
                        radius_logits, y_radius
                    )
            total = observable_mse + radius_weight * radius_loss
            if not torch.isfinite(total):
                raise RuntimeError("Non-finite baseline loss")
            if training:
                total.backward()
                if gradient_clip > 0.0:
                    torch.nn.utils.clip_grad_norm_(model.parameters(), gradient_clip)
                optimizer.step()
            batch_rows = int(x.shape[0])
            total_sum += float(total.detach().cpu()) * batch_rows
            observable_sum += float(observable_mse.detach().cpu()) * batch_rows
            radius_sum += float(radius_loss.detach().cpu()) * batch_rows
            rows += batch_rows
    return {
        "total": total_sum / max(rows, 1),
        "observable_mse": observable_sum / max(rows, 1),
        "radius_loss": radius_sum / max(rows, 1),
    }


def forward_model(
    model: torch.nn.Module,
    x: torch.Tensor,
    model_name: str,
) -> tuple[torch.Tensor, torch.Tensor | None, torch.Tensor | None]:
    if model_name in {"direct", "direct_matched"}:
        return model(x), None, None
    if model_name == "radius_no_state":
        observable, radius = model(x)
        return observable, radius, None
    observable, activity = model(x)
    return observable, None, activity


@torch.no_grad()
def predict(
    model: torch.nn.Module,
    loader: DataLoader,
    model_name: str,
    device: torch.device,
) -> dict[str, np.ndarray]:
    model.eval()
    observable_chunks: list[np.ndarray] = []
    radius_chunks: list[np.ndarray] = []
    activity_chunks: list[np.ndarray] = []
    for x, _y_obs, _y_radius in loader:
        observable, radius, activity = forward_model(model, x.to(device), model_name)
        observable_chunks.append(observable.detach().cpu().numpy())
        if radius is not None:
            radius_chunks.append(radius.detach().cpu().numpy())
        if activity is not None:
            activity_chunks.append(activity.detach().cpu().numpy())
    result = {"observable_std": np.concatenate(observable_chunks, axis=0)}
    if radius_chunks:
        result["radius_logits"] = np.concatenate(radius_chunks, axis=0)
    if activity_chunks:
        result["activity"] = np.concatenate(activity_chunks, axis=0)
    return result


def evaluate(
    split: str,
    data: dict[str, np.ndarray],
    prediction: dict[str, np.ndarray],
    transforms: dict,
    observables: list[str],
    n_bins: int,
    n_states: int,
) -> tuple[dict, list[dict], pd.DataFrame]:
    mean = np.asarray(transforms["observable_log10_mean"], dtype=float)
    std = np.asarray(transforms["observable_log10_std"], dtype=float)
    pred = prediction["observable_std"] * std + mean
    true = data["y_obs_log10"].astype(float)
    error = pred - true
    mae = np.mean(np.abs(error), axis=0)
    rmse = np.sqrt(np.mean(error**2, axis=0))
    r2 = r2_score(true, pred)
    radius_mae = np.nan
    if "radius_logits" in prediction:
        radius_pred = softmax_np(prediction["radius_logits"])
        radius_true = data["y_radius_state"].reshape(-1, n_bins, n_states).sum(axis=2)
        radius_mae = float(np.mean(np.abs(radius_pred - radius_true)))
    metric = {
        "split": split,
        "rows": len(true),
        "conditions": len(np.unique(data["condition_id"])),
        "obs_log10_mae_mean": float(mae.mean()),
        "obs_log10_rmse_mean": float(rmse.mean()),
        "obs_r2_mean": float(np.nanmean(r2)),
        "radius_fraction_mae_mean": radius_mae,
    }
    by_observable = [
        {
            "split": split,
            "observable": observable,
            "log10_mae": float(mae[index]),
            "log10_rmse": float(rmse[index]),
            "r2_log10": float(r2[index]),
        }
        for index, observable in enumerate(observables)
    ]
    columns: dict[str, np.ndarray] = {
        "split": np.full(len(true), split, dtype=object),
        "world_id": data["world_id"].astype(int),
        "condition_id": data["condition_id"].astype(int),
    }
    for index, observable in enumerate(observables):
        columns[f"{observable}_true_log10"] = true[:, index]
        columns[f"{observable}_pred_log10"] = pred[:, index]
    if "activity" in prediction:
        latent = np.asarray(prediction["activity"])
        if latent.ndim == 1 or latent.shape[1] == 1:
            columns["activity_scalar"] = latent.reshape(-1)
        else:
            for index in range(latent.shape[1]):
                columns[f"activity_latent_{index + 1}"] = latent[:, index]
    return metric, by_observable, pd.DataFrame(columns)


def make_loader(
    data: dict[str, np.ndarray],
    n_bins: int,
    n_states: int,
    batch_size: int,
    shuffle: bool,
    num_workers: int,
) -> DataLoader:
    radius = data["y_radius_state"].reshape(-1, n_bins, n_states).sum(axis=2)
    dataset = TensorDataset(
        torch.tensor(data["X"], dtype=torch.float64),
        torch.tensor(data["y_obs"], dtype=torch.float64),
        torch.tensor(radius, dtype=torch.float64),
    )
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle, num_workers=num_workers)


def load_split(path: Path) -> dict[str, np.ndarray]:
    with np.load(path) as loaded:
        return {key: loaded[key] for key in loaded.files}


def r2_score(true: np.ndarray, pred: np.ndarray) -> np.ndarray:
    residual = np.sum((true - pred) ** 2, axis=0)
    total = np.sum((true - true.mean(axis=0)) ** 2, axis=0)
    return 1.0 - np.divide(residual, total, out=np.full_like(total, np.nan), where=total > 0.0)


def softmax_np(values: np.ndarray) -> np.ndarray:
    shifted = values - values.max(axis=-1, keepdims=True)
    exp = np.exp(shifted)
    return exp / exp.sum(axis=-1, keepdims=True)


def select_device(requested: str) -> torch.device:
    if requested == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(requested)


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


if __name__ == "__main__":
    main()

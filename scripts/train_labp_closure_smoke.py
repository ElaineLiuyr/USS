"""Train a small amortized LABP closure smoke model."""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import yaml
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.losses.labp_smoke_loss import (
    labp_formal_loss,
    labp_smoke_loss,
    state_fraction_kl,
    state_fraction_reverse_kl,
)
from src.models.labp_closure import (
    LABPClosureArchitecture,
    LABPClosureRadiusMLP,
    LABPClosureMLP,
    ObservableOnlyClosureMLP,
    RadiusNoStateClosureMLP,
    SingleScalarActivityClosureMLP,
    SingleScalarFlexibleDecoderClosureMLP,
)
from src.models.labp_states import StateCorrectionConfig, corrected_state_probabilities


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/labp_closure_smoke.yaml")
    parser.add_argument("--device", default=None)
    args = parser.parse_args()

    cfg = _load_yaml(ROOT / args.config)
    seed = int(cfg["run"]["seed"])
    _set_seed(seed)
    data_dir = ROOT / cfg["outputs"]["dataset_dir"]
    transforms = json.loads((data_dir / "transforms.json").read_text(encoding="utf-8"))
    input_features = transforms["input_features"]
    observable_targets = transforms["observable_targets"]
    state_targets = transforms["state_targets"]
    radius_state_targets = transforms.get("radius_state_targets", [])

    train = _load_npz(data_dir / "train.npz")
    val = _load_npz(data_dir / "val.npz")
    train_cfg = cfg["training"]
    device = _select_device(args.device or train_cfg.get("device", "auto"))

    arch = LABPClosureArchitecture(
        input_dim=len(input_features),
        observable_dim=len(observable_targets),
        state_dim=len(state_targets),
        radius_state_dim=len(radius_state_targets),
        hidden_dims=tuple(int(x) for x in cfg["model"]["hidden_dims"]),
        dropout=float(cfg["model"].get("dropout", 0.0)),
    )
    model_mode = str(cfg["model"].get("mode", "state_resolved"))
    if model_mode == "state_resolved":
        model = LABPClosureMLP(arch).to(device)
    elif model_mode == "state_resolved_radius":
        model = LABPClosureRadiusMLP(arch).to(device)
    elif model_mode == "no_states":
        model = ObservableOnlyClosureMLP(arch).to(device)
    elif model_mode == "single_scalar_activity":
        model = SingleScalarActivityClosureMLP(arch).to(device)
    elif model_mode == "single_scalar_flexible":
        decoder_dims = tuple(int(x) for x in cfg["model"].get("scalar_decoder_hidden_dims", [32, 32]))
        model = SingleScalarFlexibleDecoderClosureMLP(arch, decoder_hidden_dims=decoder_dims).to(device)
    elif model_mode == "radius_no_state":
        if len(radius_state_targets) <= 0:
            raise ValueError("radius_no_state mode requires radius_state_targets from radius_state_csv")
        radius_dim = _radius_bin_count(radius_state_targets)
        model = RadiusNoStateClosureMLP(arch, radius_dim=radius_dim).to(device)
    else:
        raise ValueError(f"Unsupported LABP closure model mode: {model_mode}")
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=float(train_cfg["learning_rate"]),
        weight_decay=float(train_cfg["weight_decay"]),
    )
    batch_size = int(train_cfg["batch_size"])
    state_loss_weight = float(train_cfg["state_loss_weight"])
    state_reverse_kl_weight = float(train_cfg.get("state_reverse_kl_weight", 0.0))
    radius_state_loss_weight = float(train_cfg.get("radius_state_loss_weight", 0.0))
    radius_state_reverse_kl_weight = float(train_cfg.get("radius_state_reverse_kl_weight", 0.0))
    formal_cfg = dict(train_cfg.get("formal_state_correction", {}))
    formal_cfg.setdefault("enabled", False)
    transforms["formal_state_correction"] = formal_cfg
    train_loader = _loader(train, batch_size, shuffle=True, num_workers=int(train_cfg["num_workers"]))
    val_loader = _loader(val, batch_size, shuffle=False, num_workers=int(train_cfg["num_workers"]))

    results_dir = ROOT / cfg["outputs"]["results_dir"]
    model_dir = ROOT / cfg["outputs"]["model_dir"]
    figure_path = ROOT / cfg["outputs"]["figure"]
    results_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)
    figure_path.parent.mkdir(parents=True, exist_ok=True)

    best_state = None
    best_val = math.inf
    best_epoch = 0
    patience = int(train_cfg["patience"])
    history_rows = []
    start = time.perf_counter()
    for epoch in range(1, int(train_cfg["epochs"]) + 1):
        train_loss, train_obs, train_state = _train_epoch(
            model,
            train_loader,
            optimizer,
            state_loss_weight,
            state_reverse_kl_weight,
            radius_state_loss_weight,
            radius_state_reverse_kl_weight,
            formal_cfg,
            model_mode,
            device,
        )
        val_loss, val_obs, val_state = _eval_loss(
            model,
            val_loader,
            state_loss_weight,
            state_reverse_kl_weight,
            radius_state_loss_weight,
            radius_state_reverse_kl_weight,
            formal_cfg,
            model_mode,
            device,
        )
        history_rows.append(
            {
                "epoch": epoch,
                "train_total": train_loss,
                "train_obs_mse": train_obs,
                "train_state_kl": train_state,
                "val_total": val_loss,
                "val_obs_mse": val_obs,
                "val_state_kl": val_state,
                "elapsed_s": time.perf_counter() - start,
            }
        )
        if epoch == 1 or epoch % 25 == 0:
            print(
                f"epoch={epoch:03d} train={train_loss:.5f} val={val_loss:.5f} "
                f"val_obs={val_obs:.5f} val_state_kl={val_state:.5f}"
            )
        if val_loss < best_val:
            best_val = val_loss
            best_epoch = epoch
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
        elif epoch - best_epoch >= patience:
            print(f"Early stopping at epoch {epoch}; best epoch {best_epoch}")
            break

    if best_state is not None:
        model.load_state_dict(best_state)

    pd.DataFrame(history_rows).to_csv(results_dir / "history.csv", index=False)
    split_metrics = []
    observable_rows = []
    state_rows = []
    prediction_frames = []
    for split in ["train", "val", "test"]:
        data = _load_npz(data_dir / f"{split}.npz")
        prediction = _predict(model, data, batch_size, model_mode, device)
        if len(prediction) == 3:
            obs_pred_std, state_logits, radius_state_logits = prediction
        else:
            obs_pred_std, state_logits = prediction
            radius_state_logits = None
        metrics, obs_detail, state_detail, pred_frame = _metrics(
            split=split,
            obs_pred_std=obs_pred_std,
            state_logits=state_logits,
            radius_state_logits=radius_state_logits,
            data=data,
            transforms=transforms,
            observable_targets=observable_targets,
            state_targets=state_targets,
            radius_state_targets=radius_state_targets,
        )
        split_metrics.append(metrics)
        observable_rows.extend(obs_detail)
        state_rows.extend(state_detail)
        prediction_frames.append(pred_frame)

    metrics_frame = pd.DataFrame(split_metrics)
    observable_frame = pd.DataFrame(observable_rows)
    state_frame = pd.DataFrame(state_rows)
    predictions = pd.concat(prediction_frames, ignore_index=True)
    metrics_frame.to_csv(results_dir / "metrics.csv", index=False)
    observable_frame.to_csv(results_dir / "metrics_by_observable.csv", index=False)
    state_frame.to_csv(results_dir / "metrics_by_state.csv", index=False)
    predictions.to_csv(results_dir / "predictions_all_splits.csv", index=False)
    predictions[predictions["split"] == "test"].to_csv(results_dir / "predictions_test.csv", index=False)

    checkpoint_path = model_dir / f"{cfg['run']['name']}.pt"
    torch.save(
        {
            "model_state_dict": model.state_dict(),
        "architecture": arch.__dict__,
            "model_mode": model_mode,
            "transforms": transforms,
            "config": cfg,
            "best_epoch": best_epoch,
            "best_val_loss": best_val,
        },
        checkpoint_path,
    )
    _plot_predictions(predictions[predictions["split"] == "test"], observable_targets, state_targets, figure_path)
    _write_eval_markdown(results_dir / "eval.md", metrics_frame, observable_frame, state_frame, checkpoint_path)
    (results_dir / "run_summary.json").write_text(
        json.dumps(
            {
                "run_name": cfg["run"]["name"],
                "model_mode": model_mode,
                "device": str(device),
                "best_epoch": int(best_epoch),
                "best_val_loss": float(best_val),
                "checkpoint": str(checkpoint_path.relative_to(ROOT)),
                "figure": str(figure_path.relative_to(ROOT)),
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Wrote {results_dir}")
    print(f"Wrote {checkpoint_path}")
    print(metrics_frame.to_string(index=False))


def _train_epoch(
    model: torch.nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    state_loss_weight: float,
    state_reverse_kl_weight: float,
    radius_state_loss_weight: float,
    radius_state_reverse_kl_weight: float,
    formal_cfg: dict,
    model_mode: str,
    device: torch.device,
) -> tuple[float, float, float]:
    model.train()
    totals = np.zeros(3, dtype=float)
    rows = 0
    for x, y_obs, y_state, y_state_prior, y_radius_state in loader:
        x = x.to(device)
        y_obs = y_obs.to(device)
        y_state = y_state.to(device)
        y_state_prior = y_state_prior.to(device)
        y_radius_state = y_radius_state.to(device)
        optimizer.zero_grad(set_to_none=True)
        obs_pred, state_logits, radius_state_logits = _forward_model(model, x, model_mode)
        total, obs_loss, state_loss = _closure_loss(
            obs_pred,
            y_obs,
            state_logits,
            y_state,
            y_state_prior,
            radius_state_logits,
            y_radius_state,
            state_loss_weight,
            state_reverse_kl_weight,
            radius_state_loss_weight,
            radius_state_reverse_kl_weight,
            formal_cfg,
        )
        total.backward()
        optimizer.step()
        batch_rows = x.shape[0]
        totals += np.array([float(total.detach().cpu()), float(obs_loss.detach().cpu()), float(state_loss.detach().cpu())]) * batch_rows
        rows += batch_rows
    return tuple((totals / max(rows, 1)).tolist())


@torch.no_grad()
def _eval_loss(
    model: torch.nn.Module,
    loader: DataLoader,
    state_loss_weight: float,
    state_reverse_kl_weight: float,
    radius_state_loss_weight: float,
    radius_state_reverse_kl_weight: float,
    formal_cfg: dict,
    model_mode: str,
    device: torch.device,
) -> tuple[float, float, float]:
    model.eval()
    totals = np.zeros(3, dtype=float)
    rows = 0
    for x, y_obs, y_state, y_state_prior, y_radius_state in loader:
        x = x.to(device)
        y_obs = y_obs.to(device)
        y_state = y_state.to(device)
        y_state_prior = y_state_prior.to(device)
        y_radius_state = y_radius_state.to(device)
        obs_pred, state_logits, radius_state_logits = _forward_model(model, x, model_mode)
        total, obs_loss, state_loss = _closure_loss(
            obs_pred,
            y_obs,
            state_logits,
            y_state,
            y_state_prior,
            radius_state_logits,
            y_radius_state,
            state_loss_weight,
            state_reverse_kl_weight,
            radius_state_loss_weight,
            radius_state_reverse_kl_weight,
            formal_cfg,
        )
        batch_rows = x.shape[0]
        totals += np.array([float(total.detach().cpu()), float(obs_loss.detach().cpu()), float(state_loss.detach().cpu())]) * batch_rows
        rows += batch_rows
    return tuple((totals / max(rows, 1)).tolist())


@torch.no_grad()
def _predict(
    model: torch.nn.Module,
    data: dict[str, np.ndarray],
    batch_size: int,
    model_mode: str,
    device: torch.device,
) -> tuple[np.ndarray, np.ndarray | None] | tuple[np.ndarray, np.ndarray | None, np.ndarray | None]:
    model.eval()
    loader = _loader(data, batch_size, shuffle=False, num_workers=0)
    obs_chunks = []
    state_chunks = []
    radius_state_chunks = []
    for x, _, _, _, _ in loader:
        obs_pred, state_logits, radius_state_logits = _forward_model(model, x.to(device), model_mode)
        obs_chunks.append(obs_pred.detach().cpu().numpy())
        if state_logits is not None:
            state_chunks.append(state_logits.detach().cpu().numpy())
        if radius_state_logits is not None:
            radius_state_chunks.append(radius_state_logits.detach().cpu().numpy())
    state_array = np.concatenate(state_chunks, axis=0) if state_chunks else None
    radius_state_array = np.concatenate(radius_state_chunks, axis=0) if radius_state_chunks else None
    if radius_state_array is not None:
        return np.concatenate(obs_chunks, axis=0), state_array, radius_state_array
    return np.concatenate(obs_chunks, axis=0), state_array


def _forward_model(
    model: torch.nn.Module,
    x: torch.Tensor,
    model_mode: str,
) -> tuple[torch.Tensor, torch.Tensor | None, torch.Tensor | None]:
    if model_mode == "state_resolved":
        obs_pred, state_logits = model(x)
        return obs_pred, state_logits, None
    if model_mode == "state_resolved_radius":
        return model(x)
    if model_mode == "no_states":
        return model(x), None, None
    if model_mode == "single_scalar_activity":
        obs_pred, _activity = model(x)
        return obs_pred, None, None
    if model_mode == "single_scalar_flexible":
        obs_pred, _activity = model(x)
        return obs_pred, None, None
    if model_mode == "radius_no_state":
        obs_pred, radius_logits = model(x)
        return obs_pred, None, radius_logits
    raise ValueError(f"Unsupported LABP closure model mode: {model_mode}")


def _closure_loss(
    obs_pred: torch.Tensor,
    y_obs: torch.Tensor,
    state_logits: torch.Tensor | None,
    y_state: torch.Tensor,
    y_state_prior: torch.Tensor,
    radius_state_logits: torch.Tensor | None,
    y_radius_state: torch.Tensor,
    state_loss_weight: float,
    state_reverse_kl_weight: float,
    radius_state_loss_weight: float,
    radius_state_reverse_kl_weight: float,
    formal_cfg: dict,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    obs_loss = torch.nn.functional.mse_loss(obs_pred, y_obs)
    state_loss = torch.zeros((), device=obs_pred.device)
    total = obs_loss
    if state_logits is not None:
        if bool(formal_cfg.get("enabled", False)):
            pi_theta = corrected_state_probabilities(
                y_state_prior,
                state_logits,
                StateCorrectionConfig(
                    state_dim=y_state_prior.shape[-1],
                    residual_clip=float(formal_cfg.get("residual_clip", 4.0)),
                    eps=float(formal_cfg.get("eps", 1.0e-8)),
                ),
            )
            _total, terms = labp_formal_loss(
                obs_pred,
                y_obs,
                pi_theta,
                y_state,
                y_state_prior,
                observable_weight=float(formal_cfg.get("observable_weight", 1.0)),
                state_supervision_weight=float(formal_cfg.get("state_supervision_weight", state_loss_weight)),
                state_prior_weight=float(formal_cfg.get("state_prior_weight", 0.1)),
            )
            total = _total
            obs_loss = terms["observable_mse"]
            state_loss = terms["state_supervision_kl"] + float(formal_cfg.get("state_prior_weight", 0.1)) * terms[
                "state_prior_kl"
            ]
        else:
            _total, _obs, state_loss = labp_smoke_loss(
                obs_pred,
                y_obs,
                state_logits,
                y_state,
                state_loss_weight,
                state_reverse_kl_weight,
            )
            total = _total
    if radius_state_logits is not None and y_radius_state.shape[1] > 0:
        radius_target = _radius_target_for_logits(y_radius_state, radius_state_logits)
        radius_state_loss = state_fraction_kl(radius_state_logits, radius_target)
        if radius_state_reverse_kl_weight > 0.0:
            radius_state_loss = radius_state_loss + float(radius_state_reverse_kl_weight) * state_fraction_reverse_kl(
                radius_state_logits,
                radius_target,
            )
        total = total + float(radius_state_loss_weight) * radius_state_loss
    return total, obs_loss, state_loss


def _metrics(
    split: str,
    obs_pred_std: np.ndarray,
    state_logits: np.ndarray,
    radius_state_logits: np.ndarray | None,
    data: dict[str, np.ndarray],
    transforms: dict,
    observable_targets: list[str],
    state_targets: list[str],
    radius_state_targets: list[str],
) -> tuple[dict, list[dict], list[dict], pd.DataFrame]:
    obs_mean = np.asarray(transforms["observable_log10_mean"], dtype=float)
    obs_std = np.asarray(transforms["observable_log10_std"], dtype=float)
    obs_pred_log10 = obs_pred_std * obs_std + obs_mean
    obs_true_log10 = data["y_obs_log10"].astype(float)
    obs_error = obs_pred_log10 - obs_true_log10
    obs_mae = np.mean(np.abs(obs_error), axis=0)
    obs_rmse = np.sqrt(np.mean(obs_error**2, axis=0))
    obs_r2 = _r2(obs_true_log10, obs_pred_log10)

    state_true = data["y_state"].astype(float)
    state_prior = data.get("y_state_prior", state_true).astype(float)
    if state_logits is None:
        state_pred = np.full_like(state_true, np.nan)
        state_mae = np.full(len(state_targets), np.nan)
        state_rmse = np.full(len(state_targets), np.nan)
        state_kl = np.full(len(state_true), np.nan)
    else:
        formal_cfg = dict(transforms.get("formal_state_correction", {}))
        if bool(formal_cfg.get("enabled", False)):
            state_pred = _corrected_state_probabilities_np(
                state_prior,
                state_logits,
                residual_clip=float(formal_cfg.get("residual_clip", 4.0)),
                eps=float(formal_cfg.get("eps", 1.0e-8)),
            )
        else:
            state_pred = _softmax_np(state_logits)
        state_error = state_pred - state_true
        state_mae = np.mean(np.abs(state_error), axis=0)
        state_rmse = np.sqrt(np.mean(state_error**2, axis=0))
        state_kl = _kl_np(state_true, state_pred)

    metric_row = {
        "split": split,
        "rows": int(len(obs_true_log10)),
        "obs_log10_mae_mean": float(np.mean(obs_mae)),
        "obs_log10_rmse_mean": float(np.mean(obs_rmse)),
        "obs_r2_mean": float(np.mean(obs_r2)),
        "state_fraction_mae_mean": float(np.nanmean(state_mae)) if np.isfinite(state_mae).any() else np.nan,
        "state_fraction_rmse_mean": float(np.nanmean(state_rmse)) if np.isfinite(state_rmse).any() else np.nan,
        "state_kl_mean": float(np.nanmean(state_kl)) if np.isfinite(state_kl).any() else np.nan,
    }
    if radius_state_logits is not None and data.get("y_radius_state", np.empty((0, 0))).shape[1] > 0:
        radius_pred = _softmax_np(radius_state_logits)
        radius_state_true = data["y_radius_state"].astype(float)
        if radius_pred.shape[1] == radius_state_true.shape[1]:
            radius_true = radius_state_true
            radius_kind = "radius_state"
            radius_error = radius_pred - radius_true
            radius_kl = _kl_np(radius_true, radius_pred)
            metric_row["radius_state_fraction_mae_mean"] = float(np.mean(np.abs(radius_error)))
            metric_row["radius_state_kl_mean"] = float(np.mean(radius_kl))
            metric_row["radius_fraction_mae_mean"] = np.nan
            metric_row["radius_kl_mean"] = np.nan
        else:
            radius_true = _collapse_radius_state_np(radius_state_true, len(state_targets))
            radius_kind = "radius"
            radius_error = radius_pred - radius_true
            radius_kl = _kl_np(radius_true, radius_pred)
            metric_row["radius_state_fraction_mae_mean"] = np.nan
            metric_row["radius_state_kl_mean"] = np.nan
            metric_row["radius_fraction_mae_mean"] = float(np.mean(np.abs(radius_error)))
            metric_row["radius_kl_mean"] = float(np.mean(radius_kl))
    else:
        radius_pred = None
        radius_true = None
        radius_kind = ""
        metric_row["radius_state_fraction_mae_mean"] = np.nan
        metric_row["radius_state_kl_mean"] = np.nan
        metric_row["radius_fraction_mae_mean"] = np.nan
        metric_row["radius_kl_mean"] = np.nan
    observable_rows = [
        {
            "split": split,
            "observable": target,
            "log10_mae": float(obs_mae[idx]),
            "log10_rmse": float(obs_rmse[idx]),
            "r2_log10": float(obs_r2[idx]),
        }
        for idx, target in enumerate(observable_targets)
    ]
    state_rows = [
        {
            "split": split,
            "state": state,
            "fraction_mae": float(state_mae[idx]),
            "fraction_rmse": float(state_rmse[idx]),
            "true_mean_fraction": float(np.mean(state_true[:, idx])),
            "pred_mean_fraction": float(np.mean(state_pred[:, idx])),
            "prior_mean_fraction": float(np.mean(state_prior[:, idx])),
        }
        for idx, state in enumerate(state_targets)
    ]

    pred_cols = {
        "split": np.full(len(obs_true_log10), split, dtype=object),
        "world_id": data["world_id"].astype(int),
    }
    for idx, target in enumerate(observable_targets):
        pred_cols[f"{target}_true_log10"] = obs_true_log10[:, idx]
        pred_cols[f"{target}_pred_log10"] = obs_pred_log10[:, idx]
    for idx, state in enumerate(state_targets):
        pred_cols[f"{state}_true_fraction"] = state_true[:, idx]
        pred_cols[f"{state}_pred_fraction"] = state_pred[:, idx]
        pred_cols[f"{state}_prior_fraction"] = state_prior[:, idx]
    if radius_pred is not None and radius_true is not None:
        if radius_kind == "radius_state":
            for idx, target in enumerate(radius_state_targets):
                pred_cols[f"{target}_true_fraction"] = radius_true[:, idx]
                pred_cols[f"{target}_pred_fraction"] = radius_pred[:, idx]
        elif radius_kind == "radius":
            for idx in range(radius_pred.shape[1]):
                target = f"bin{idx:02d}_radius_population"
                pred_cols[f"{target}_true_fraction"] = radius_true[:, idx]
                pred_cols[f"{target}_pred_fraction"] = radius_pred[:, idx]
    pred_frame = pd.DataFrame(pred_cols)
    return metric_row, observable_rows, state_rows, pred_frame


def _plot_predictions(
    test_predictions: pd.DataFrame,
    observable_targets: list[str],
    state_targets: list[str],
    path: Path,
) -> None:
    fig, axes = plt.subplots(2, 4, figsize=(14, 7), constrained_layout=True)
    for ax, target in zip(axes[0], observable_targets):
        true_col = f"{target}_true_log10"
        pred_col = f"{target}_pred_log10"
        ax.scatter(test_predictions[true_col], test_predictions[pred_col], s=24, alpha=0.8)
        lo = float(min(test_predictions[true_col].min(), test_predictions[pred_col].min()))
        hi = float(max(test_predictions[true_col].max(), test_predictions[pred_col].max()))
        ax.plot([lo, hi], [lo, hi], color="black", linewidth=1, alpha=0.6)
        ax.set_title(target)
        ax.set_xlabel("true log10")
        ax.set_ylabel("pred log10")
        ax.grid(True, alpha=0.25)

    state_true = test_predictions[[f"{s}_true_fraction" for s in state_targets]].mean(axis=0).to_numpy()
    state_pred = test_predictions[[f"{s}_pred_fraction" for s in state_targets]].mean(axis=0).to_numpy()
    labels = [s.split("_", 1)[0] for s in state_targets]
    x = np.arange(len(labels))
    axes[1, 0].bar(x - 0.18, state_true, width=0.36, label="true")
    axes[1, 0].bar(x + 0.18, state_pred, width=0.36, label="pred")
    axes[1, 0].set_xticks(x)
    axes[1, 0].set_xticklabels(labels)
    axes[1, 0].set_ylabel("mean fraction")
    axes[1, 0].set_title("state mix")
    axes[1, 0].legend(fontsize=8)
    axes[1, 0].grid(True, alpha=0.25, axis="y")

    for ax, state in zip(axes[1, 1:], state_targets[:3]):
        true_col = f"{state}_true_fraction"
        pred_col = f"{state}_pred_fraction"
        ax.scatter(test_predictions[true_col], test_predictions[pred_col], s=24, alpha=0.8)
        ax.plot([0, 1], [0, 1], color="black", linewidth=1, alpha=0.6)
        ax.set_title(state)
        ax.set_xlabel("true fraction")
        ax.set_ylabel("pred fraction")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.grid(True, alpha=0.25)
    fig.suptitle("LABP closure smoke test: held-out virtual worlds")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _write_eval_markdown(
    path: Path,
    metrics: pd.DataFrame,
    observable_metrics: pd.DataFrame,
    state_metrics: pd.DataFrame,
    checkpoint_path: Path,
) -> None:
    row_count = int(metrics["rows"].max()) if "rows" in metrics else 0
    lines = [
        "# LABP Closure Evaluation",
        "",
        f"This amortized closure run evaluates held-out splits with up to {row_count} rows per split.",
        "The state-resolved mode predicts standardized log10 observables and integrated latent-state population fractions.",
        "Ablation modes may predict observables only. This is not yet the full radius/space-resolved LABP population model.",
        "",
        f"- Checkpoint: `{checkpoint_path.relative_to(ROOT)}`",
        "",
        "## Split Metrics",
        "",
        metrics.to_markdown(index=False),
        "",
        "## Test Observable Metrics",
        "",
        observable_metrics[observable_metrics["split"] == "test"].to_markdown(index=False),
        "",
        "## Test State Metrics",
        "",
        state_metrics[state_metrics["split"] == "test"].to_markdown(index=False),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _loader(data: dict[str, np.ndarray], batch_size: int, shuffle: bool, num_workers: int) -> DataLoader:
    y_radius_state = data.get("y_radius_state")
    if y_radius_state is None:
        y_radius_state = np.empty((len(data["X"]), 0), dtype=np.float32)
    y_state_prior = data.get("y_state_prior")
    if y_state_prior is None:
        y_state_prior = data["y_state"]
    dataset = TensorDataset(
        torch.from_numpy(data["X"]).float(),
        torch.from_numpy(data["y_obs"]).float(),
        torch.from_numpy(data["y_state"]).float(),
        torch.from_numpy(y_state_prior).float(),
        torch.from_numpy(y_radius_state).float(),
    )
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle, num_workers=num_workers)


def _radius_bin_count(radius_state_targets: list[str]) -> int:
    bin_ids = set()
    for target in radius_state_targets:
        if target.startswith("bin"):
            bin_ids.add(int(target[3:5]))
    if not bin_ids:
        raise ValueError("Could not infer radius bins from radius_state_targets")
    return max(bin_ids) + 1


def _radius_target_for_logits(y_radius_state: torch.Tensor, logits: torch.Tensor) -> torch.Tensor:
    if logits.shape[1] == y_radius_state.shape[1]:
        return y_radius_state
    return _collapse_radius_state_torch(y_radius_state, logits.shape[1])


def _collapse_radius_state_torch(y_radius_state: torch.Tensor, radius_dim: int) -> torch.Tensor:
    if y_radius_state.shape[1] % radius_dim != 0:
        raise ValueError(
            f"Cannot collapse radius-state target with width {y_radius_state.shape[1]} "
            f"to {radius_dim} radius bins"
        )
    state_dim = y_radius_state.shape[1] // radius_dim
    collapsed = y_radius_state.reshape(y_radius_state.shape[0], radius_dim, state_dim).sum(dim=-1)
    return collapsed / torch.clamp(collapsed.sum(dim=-1, keepdim=True), min=1.0e-30)


def _collapse_radius_state_np(y_radius_state: np.ndarray, state_dim: int) -> np.ndarray:
    if y_radius_state.shape[1] % state_dim != 0:
        raise ValueError(
            f"Cannot collapse radius-state target with width {y_radius_state.shape[1]} "
            f"using state_dim={state_dim}"
        )
    radius_dim = y_radius_state.shape[1] // state_dim
    collapsed = y_radius_state.reshape(y_radius_state.shape[0], radius_dim, state_dim).sum(axis=-1)
    return collapsed / np.clip(collapsed.sum(axis=-1, keepdims=True), 1.0e-30, None)


def _load_npz(path: Path) -> dict[str, np.ndarray]:
    with np.load(path) as data:
        return {key: data[key] for key in data.files}


def _set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _select_device(value: str) -> torch.device:
    if value == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(value)


def _r2(y_true: np.ndarray, y_pred: np.ndarray) -> np.ndarray:
    ss_res = np.sum((y_true - y_pred) ** 2, axis=0)
    ss_tot = np.sum((y_true - np.mean(y_true, axis=0, keepdims=True)) ** 2, axis=0)
    return 1.0 - ss_res / np.maximum(ss_tot, 1.0e-12)


def _softmax_np(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=1, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.sum(exp, axis=1, keepdims=True)


def _corrected_state_probabilities_np(
    prior: np.ndarray,
    residual_logits: np.ndarray,
    residual_clip: float = 4.0,
    eps: float = 1.0e-8,
) -> np.ndarray:
    prior = np.clip(prior.astype(float), eps, None)
    prior = prior / np.clip(prior.sum(axis=1, keepdims=True), eps, None)
    residual = np.clip(residual_logits.astype(float), -float(residual_clip), float(residual_clip))
    logits = np.log(prior) + residual
    return _softmax_np(logits)


def _kl_np(target: np.ndarray, pred: np.ndarray, eps: float = 1.0e-8) -> np.ndarray:
    target = np.clip(target, eps, None)
    target = target / np.clip(target.sum(axis=1, keepdims=True), eps, None)
    pred = np.clip(pred, eps, None)
    pred = pred / np.clip(pred.sum(axis=1, keepdims=True), eps, None)
    return np.sum(target * (np.log(target) - np.log(pred)), axis=1)


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


if __name__ == "__main__":
    main()

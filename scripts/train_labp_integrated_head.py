"""Train an integrated-head LABP radius-state prototype.

Unlike the v1 joint amortized closure, this prototype has no direct observable
head. The network predicts a 12-bin x 5-state population distribution
``g_{b,s}``; fixed radius-state observable-head coefficients from the virtual
world generator then produce

    Y_hat_m = sum_{b,s} g_{b,s} A_{b,s,m}.

The run is intended as a mechanistic-consistency model for the manuscript, not
as a replacement for the stronger joint predictor.
"""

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

from src.losses.labp_smoke_loss import state_fraction_kl, state_fraction_reverse_kl
from src.models.labp_closure import IntegratedHeadRadiusMLP, LABPClosureArchitecture


OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]
STATE_ORDER = [
    "s0_low_activity",
    "s1_interfacial_ros",
    "s2_radical_producing",
    "s3_sl_active",
    "s4_over_hot_consuming",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/labp_integrated_head_v1.yaml")
    parser.add_argument("--device", default=None)
    args = parser.parse_args()

    cfg = _load_yaml(ROOT / args.config)
    seed = int(cfg["run"]["seed"])
    _set_seed(seed)

    data_dir = ROOT / cfg["inputs"]["dataset_dir"]
    transforms = json.loads((data_dir / "transforms.json").read_text(encoding="utf-8"))
    input_features = list(transforms["input_features"])
    observable_targets = list(transforms["observable_targets"])
    state_targets = list(transforms["state_targets"])
    radius_state_targets = list(transforms["radius_state_targets"])
    if observable_targets != OBSERVABLES:
        raise ValueError(f"Integrated-head prototype expects observables {OBSERVABLES}, got {observable_targets}")
    if state_targets != STATE_ORDER:
        raise ValueError(f"Integrated-head prototype expects state order {STATE_ORDER}, got {state_targets}")
    if not radius_state_targets:
        raise ValueError("Integrated-head prototype requires radius_state_targets")

    coefficient_lookup = build_coefficient_lookup(
        ROOT / cfg["inputs"]["radius_state_observable_csv"],
        radius_state_targets,
        observable_targets,
    )
    train = load_split(data_dir / "train.npz", coefficient_lookup)
    val = load_split(data_dir / "val.npz", coefficient_lookup)
    test = load_split(data_dir / "test.npz", coefficient_lookup)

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
    model = IntegratedHeadRadiusMLP(arch).double().to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=float(train_cfg["learning_rate"]),
        weight_decay=float(train_cfg["weight_decay"]),
    )

    batch_size = int(train_cfg["batch_size"])
    train_loader = loader(train, batch_size, shuffle=True, num_workers=int(train_cfg["num_workers"]))
    val_loader = loader(val, batch_size, shuffle=False, num_workers=int(train_cfg["num_workers"]))

    obs_mean = torch.tensor(transforms["observable_log10_mean"], dtype=torch.float64, device=device)
    obs_std = torch.tensor(transforms["observable_log10_std"], dtype=torch.float64, device=device)
    floors = torch.tensor(transforms["observable_log10_floor"], dtype=torch.float64, device=device)
    loss_cfg = LossConfig(
        observable_weight=float(train_cfg.get("observable_loss_weight", 1.0)),
        state_weight=float(train_cfg.get("state_loss_weight", 0.0)),
        radius_state_weight=float(train_cfg.get("radius_state_loss_weight", 0.0)),
        reverse_kl_weight=float(train_cfg.get("reverse_kl_weight", 0.0)),
        gradient_clip_norm=float(train_cfg.get("gradient_clip_norm", 0.0)),
    )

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
        train_metrics = run_epoch(
            model,
            train_loader,
            optimizer,
            obs_mean,
            obs_std,
            floors,
            loss_cfg,
            device,
        )
        val_metrics = eval_loss(model, val_loader, obs_mean, obs_std, floors, loss_cfg, device)
        history_rows.append(
            {
                "epoch": epoch,
                **{f"train_{k}": v for k, v in train_metrics.items()},
                **{f"val_{k}": v for k, v in val_metrics.items()},
                "elapsed_s": time.perf_counter() - start,
            }
        )
        if epoch == 1 or epoch % 25 == 0:
            print(
                f"epoch={epoch:03d} train={train_metrics['total']:.5f} "
                f"val={val_metrics['total']:.5f} val_obs={val_metrics['observable_mse']:.5f} "
                f"val_radius_kl={val_metrics['radius_state_kl']:.5f}"
            )
        if val_metrics["total"] < best_val:
            best_val = val_metrics["total"]
            best_epoch = epoch
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
        elif epoch - best_epoch >= patience:
            print(f"Early stopping at epoch {epoch}; best epoch {best_epoch}")
            break

    if best_state is not None:
        model.load_state_dict(best_state)

    pd.DataFrame(history_rows).to_csv(results_dir / "history.csv", index=False)
    predictions = []
    metrics_rows = []
    obs_rows = []
    state_rows = []
    radius_rows = []
    corr_rows = []
    for split, data in [("train", train), ("val", val), ("test", test)]:
        pred = predict(model, data, batch_size, obs_mean, obs_std, floors, device)
        predictions.append(prediction_frame(split, data, pred, observable_targets, state_targets, radius_state_targets))
        metrics, obs_detail, state_detail, radius_detail, corr_detail = metrics_for_split(
            split,
            data,
            pred,
            observable_targets,
            state_targets,
            radius_state_targets,
        )
        metrics_rows.append(metrics)
        obs_rows.extend(obs_detail)
        state_rows.extend(state_detail)
        radius_rows.extend(radius_detail)
        corr_rows.append(corr_detail)

    metrics = pd.DataFrame(metrics_rows)
    observable_metrics = pd.DataFrame(obs_rows)
    state_metrics = pd.DataFrame(state_rows)
    radius_metrics = pd.DataFrame(radius_rows)
    corr_metrics = pd.DataFrame(corr_rows)
    prediction_table = pd.concat(predictions, ignore_index=True)
    metrics.to_csv(results_dir / "metrics.csv", index=False)
    observable_metrics.to_csv(results_dir / "metrics_by_observable.csv", index=False)
    state_metrics.to_csv(results_dir / "metrics_by_state.csv", index=False)
    radius_metrics.to_csv(results_dir / "metrics_by_radius_bin.csv", index=False)
    corr_metrics.to_csv(results_dir / "correlation_distance.csv", index=False)
    prediction_table.to_csv(results_dir / "predictions_all_splits.csv", index=False)
    prediction_table[prediction_table["split"].eq("test")].to_csv(results_dir / "predictions_test.csv", index=False)

    comparison = comparison_table(
        cfg,
        metrics,
        corr_metrics,
    )
    comparison.to_csv(results_dir / "comparison_to_joint_v1.csv", index=False)

    checkpoint = model_dir / f"{cfg['run']['name']}.pt"
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "architecture": arch.__dict__,
            "transforms": transforms,
            "config": cfg,
            "best_epoch": best_epoch,
            "best_val_loss": best_val,
        },
        checkpoint,
    )
    plot_summary(observable_metrics, corr_metrics, comparison, figure_path)
    write_markdown(results_dir / "summary.md", metrics, observable_metrics, state_metrics, corr_metrics, comparison)
    write_markdown(ROOT / cfg["outputs"]["si_md"], metrics, observable_metrics, state_metrics, corr_metrics, comparison)
    comparison.to_csv(ROOT / cfg["outputs"]["si_csv"], index=False)
    (results_dir / "run_summary.json").write_text(
        json.dumps(
            {
                "run_name": cfg["run"]["name"],
                "device": str(device),
                "best_epoch": int(best_epoch),
                "best_val_loss": float(best_val),
                "checkpoint": str(checkpoint.relative_to(ROOT)),
                "figure": str(figure_path.relative_to(ROOT)),
                "training_graph": "radius_state_logits -> softmax -> fixed radius-state observable coefficients -> log10 observables",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Wrote {results_dir}")
    print(f"Wrote {checkpoint}")
    print(metrics.to_string(index=False))


class LossConfig:
    def __init__(
        self,
        observable_weight: float,
        state_weight: float,
        radius_state_weight: float,
        reverse_kl_weight: float,
        gradient_clip_norm: float,
    ) -> None:
        self.observable_weight = observable_weight
        self.state_weight = state_weight
        self.radius_state_weight = radius_state_weight
        self.reverse_kl_weight = reverse_kl_weight
        self.gradient_clip_norm = gradient_clip_norm


def run_epoch(
    model: torch.nn.Module,
    data_loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    obs_mean: torch.Tensor,
    obs_std: torch.Tensor,
    floors: torch.Tensor,
    loss_cfg: LossConfig,
    device: torch.device,
) -> dict[str, float]:
    model.train()
    totals = {}
    rows = 0
    for batch in data_loader:
        x, y_obs, y_obs_log10, y_state, y_radius_state, coeff, _world_id = [item.to(device) for item in batch]
        optimizer.zero_grad(set_to_none=True)
        logits = model(x)
        losses = integrated_losses(logits, coeff, y_obs, y_state, y_radius_state, obs_mean, obs_std, floors, loss_cfg)
        losses["total"].backward()
        if loss_cfg.gradient_clip_norm > 0.0:
            torch.nn.utils.clip_grad_norm_(model.parameters(), loss_cfg.gradient_clip_norm)
        optimizer.step()
        batch_rows = int(x.shape[0])
        for key, value in losses.items():
            totals[key] = totals.get(key, 0.0) + float(value.detach().cpu()) * batch_rows
        rows += batch_rows
    return {key: value / max(rows, 1) for key, value in totals.items()}


@torch.no_grad()
def eval_loss(
    model: torch.nn.Module,
    data_loader: DataLoader,
    obs_mean: torch.Tensor,
    obs_std: torch.Tensor,
    floors: torch.Tensor,
    loss_cfg: LossConfig,
    device: torch.device,
) -> dict[str, float]:
    model.eval()
    totals = {}
    rows = 0
    for batch in data_loader:
        x, y_obs, y_obs_log10, y_state, y_radius_state, coeff, _world_id = [item.to(device) for item in batch]
        logits = model(x)
        losses = integrated_losses(logits, coeff, y_obs, y_state, y_radius_state, obs_mean, obs_std, floors, loss_cfg)
        batch_rows = int(x.shape[0])
        for key, value in losses.items():
            totals[key] = totals.get(key, 0.0) + float(value.detach().cpu()) * batch_rows
        rows += batch_rows
    return {key: value / max(rows, 1) for key, value in totals.items()}


def integrated_losses(
    logits: torch.Tensor,
    coeff: torch.Tensor,
    y_obs: torch.Tensor,
    y_state: torch.Tensor,
    y_radius_state: torch.Tensor,
    obs_mean: torch.Tensor,
    obs_std: torch.Tensor,
    floors: torch.Tensor,
    loss_cfg: LossConfig,
) -> dict[str, torch.Tensor]:
    fractions = torch.softmax(logits, dim=-1)
    obs_raw = torch.sum(fractions.unsqueeze(-1) * coeff, dim=1)
    obs_log10 = torch.log10(torch.clamp(obs_raw, min=floors.reshape(1, -1)))
    obs_std_pred = (obs_log10 - obs_mean.reshape(1, -1)) / obs_std.reshape(1, -1)
    observable_mse = torch.nn.functional.mse_loss(obs_std_pred, y_obs)

    state_dim = y_state.shape[1]
    state_pred = fractions.reshape(fractions.shape[0], -1, state_dim).sum(dim=1)
    state_pred = state_pred / torch.clamp(state_pred.sum(dim=-1, keepdim=True), min=1.0e-30)
    state_kl = kl_from_probabilities(y_state, state_pred)

    radius_state_kl = state_fraction_kl(logits, y_radius_state)
    if loss_cfg.reverse_kl_weight > 0.0:
        radius_state_kl = radius_state_kl + loss_cfg.reverse_kl_weight * state_fraction_reverse_kl(
            logits,
            y_radius_state,
        )
    total = (
        loss_cfg.observable_weight * observable_mse
        + loss_cfg.state_weight * state_kl
        + loss_cfg.radius_state_weight * radius_state_kl
    )
    return {
        "total": total,
        "observable_mse": observable_mse,
        "state_kl": state_kl,
        "radius_state_kl": radius_state_kl,
    }


def kl_from_probabilities(target: torch.Tensor, pred: torch.Tensor, eps: float = 1.0e-8) -> torch.Tensor:
    target = torch.clamp(target, min=eps)
    target = target / torch.clamp(target.sum(dim=-1, keepdim=True), min=eps)
    pred = torch.clamp(pred, min=eps)
    pred = pred / torch.clamp(pred.sum(dim=-1, keepdim=True), min=eps)
    return torch.mean(torch.sum(target * (torch.log(target) - torch.log(pred)), dim=-1))


@torch.no_grad()
def predict(
    model: torch.nn.Module,
    data: dict[str, np.ndarray],
    batch_size: int,
    obs_mean: torch.Tensor,
    obs_std: torch.Tensor,
    floors: torch.Tensor,
    device: torch.device,
) -> dict[str, np.ndarray]:
    model.eval()
    data_loader = loader(data, batch_size, shuffle=False, num_workers=0)
    chunks = {"logits": [], "fractions": [], "obs_raw": [], "obs_log10": [], "obs_std": []}
    for batch in data_loader:
        x, _y_obs, _y_obs_log10, _y_state, _y_radius_state, coeff, _world_id = [item.to(device) for item in batch]
        logits = model(x)
        fractions = torch.softmax(logits, dim=-1)
        obs_raw = torch.sum(fractions.unsqueeze(-1) * coeff, dim=1)
        obs_log10 = torch.log10(torch.clamp(obs_raw, min=floors.reshape(1, -1)))
        obs_std_pred = (obs_log10 - obs_mean.reshape(1, -1)) / obs_std.reshape(1, -1)
        chunks["logits"].append(logits.cpu().numpy())
        chunks["fractions"].append(fractions.cpu().numpy())
        chunks["obs_raw"].append(obs_raw.cpu().numpy())
        chunks["obs_log10"].append(obs_log10.cpu().numpy())
        chunks["obs_std"].append(obs_std_pred.cpu().numpy())
    return {key: np.concatenate(value, axis=0) for key, value in chunks.items()}


def metrics_for_split(
    split: str,
    data: dict[str, np.ndarray],
    pred: dict[str, np.ndarray],
    observable_targets: list[str],
    state_targets: list[str],
    radius_state_targets: list[str],
) -> tuple[dict, list[dict], list[dict], list[dict], dict]:
    true_log = data["y_obs_log10"].astype(float)
    pred_log = pred["obs_log10"].astype(float)
    diff = pred_log - true_log
    obs_mae = np.mean(np.abs(diff), axis=0)
    obs_rmse = np.sqrt(np.mean(diff**2, axis=0))
    obs_r2 = r2(true_log, pred_log)
    true_radius = data["y_radius_state"].astype(float)
    pred_radius = pred["fractions"].astype(float)
    radius_error = pred_radius - true_radius
    radius_kl = kl_np(true_radius, pred_radius)
    state_dim = len(state_targets)
    true_state = data["y_state"].astype(float)
    pred_state = pred_radius.reshape(pred_radius.shape[0], -1, state_dim).sum(axis=1)
    pred_state = pred_state / np.clip(pred_state.sum(axis=1, keepdims=True), 1.0e-30, None)
    state_error = pred_state - true_state
    state_kl = kl_np(true_state, pred_state)
    corr_distance = observable_correlation_distance(true_log, pred_log)
    metric_row = {
        "split": split,
        "rows": int(len(true_log)),
        "obs_log10_mae_mean": float(np.mean(obs_mae)),
        "obs_log10_rmse_mean": float(np.mean(obs_rmse)),
        "obs_r2_mean": float(np.mean(obs_r2)),
        "state_fraction_mae_mean": float(np.mean(np.abs(state_error))),
        "state_kl_mean": float(np.mean(state_kl)),
        "radius_state_fraction_mae_mean": float(np.mean(np.abs(radius_error))),
        "radius_state_kl_mean": float(np.mean(radius_kl)),
        "observable_corr_distance": float(corr_distance),
    }
    obs_rows = [
        {
            "split": split,
            "observable": observable,
            "log10_mae": float(obs_mae[idx]),
            "log10_rmse": float(obs_rmse[idx]),
            "r2_log10": float(obs_r2[idx]),
        }
        for idx, observable in enumerate(observable_targets)
    ]
    state_rows = [
        {
            "split": split,
            "state": state,
            "fraction_mae": float(np.mean(np.abs(state_error[:, idx]))),
            "true_mean_fraction": float(np.mean(true_state[:, idx])),
            "pred_mean_fraction": float(np.mean(pred_state[:, idx])),
        }
        for idx, state in enumerate(state_targets)
    ]
    radius_rows = []
    radius_dim = len(radius_state_targets) // len(state_targets)
    true_by_bin = true_radius.reshape(true_radius.shape[0], radius_dim, state_dim).sum(axis=2)
    pred_by_bin = pred_radius.reshape(pred_radius.shape[0], radius_dim, state_dim).sum(axis=2)
    for bin_id in range(radius_dim):
        radius_rows.append(
            {
                "split": split,
                "radius_bin": int(bin_id),
                "fraction_mae": float(np.mean(np.abs(pred_by_bin[:, bin_id] - true_by_bin[:, bin_id]))),
                "true_mean_fraction": float(np.mean(true_by_bin[:, bin_id])),
                "pred_mean_fraction": float(np.mean(pred_by_bin[:, bin_id])),
            }
        )
    corr_row = {
        "split": split,
        "method": "integrated_head",
        "observable_corr_distance": float(corr_distance),
    }
    return metric_row, obs_rows, state_rows, radius_rows, corr_row


def prediction_frame(
    split: str,
    data: dict[str, np.ndarray],
    pred: dict[str, np.ndarray],
    observable_targets: list[str],
    state_targets: list[str],
    radius_state_targets: list[str],
) -> pd.DataFrame:
    rows = {
        "split": np.full(len(data["world_id"]), split, dtype=object),
        "world_id": data["world_id"].astype(int),
    }
    for idx, observable in enumerate(observable_targets):
        rows[f"{observable}_true_log10"] = data["y_obs_log10"][:, idx]
        rows[f"{observable}_pred_log10"] = pred["obs_log10"][:, idx]
        rows[f"{observable}_pred_raw"] = pred["obs_raw"][:, idx]
    state_dim = len(state_targets)
    pred_state = pred["fractions"].reshape(pred["fractions"].shape[0], -1, state_dim).sum(axis=1)
    pred_state = pred_state / np.clip(pred_state.sum(axis=1, keepdims=True), 1.0e-30, None)
    for idx, state in enumerate(state_targets):
        rows[f"{state}_true_fraction"] = data["y_state"][:, idx]
        rows[f"{state}_pred_fraction"] = pred_state[:, idx]
    for idx, target in enumerate(radius_state_targets):
        rows[f"{target}_true_fraction"] = data["y_radius_state"][:, idx]
        rows[f"{target}_pred_fraction"] = pred["fractions"][:, idx]
    return pd.DataFrame(rows)


def comparison_table(cfg: dict, metrics: pd.DataFrame, corr_metrics: pd.DataFrame) -> pd.DataFrame:
    rows = []
    test = metrics[metrics["split"].eq("test")].iloc[0].to_dict()
    rows.append(
        {
            "model": "integrated_head_v1",
            "training_graph": "predict radius-state fractions; compute observables via fixed heads",
            "obs_log10_mae_mean": test["obs_log10_mae_mean"],
            "state_fraction_mae_mean": test["state_fraction_mae_mean"],
            "radius_state_fraction_mae_mean": test["radius_state_fraction_mae_mean"],
            "observable_corr_distance": test["observable_corr_distance"],
        }
    )
    joint_dir = ROOT / cfg["inputs"]["joint_v1_results_dir"]
    if (joint_dir / "metrics.csv").exists():
        joint_metrics = pd.read_csv(joint_dir / "metrics.csv")
        joint_test = joint_metrics[joint_metrics["split"].eq("test")].iloc[0].to_dict()
        corr = np.nan
        latent_dir = ROOT / cfg["inputs"].get("latent_consistency_dir", "")
        if (latent_dir / "correlation_distance.csv").exists():
            corr_frame = pd.read_csv(latent_dir / "correlation_distance.csv")
            match = corr_frame[
                corr_frame["split"].eq("test") & corr_frame["method"].eq("direct_pred")
            ]
            if not match.empty:
                corr = float(match.iloc[0]["observable_corr_distance"])
        rows.append(
            {
                "model": "joint_v1_radius_direct_observable_head",
                "training_graph": "predict observables and radius-state fractions in parallel",
                "obs_log10_mae_mean": joint_test.get("obs_log10_mae_mean", np.nan),
                "state_fraction_mae_mean": joint_test.get("state_fraction_mae_mean", np.nan),
                "radius_state_fraction_mae_mean": joint_test.get("radius_state_fraction_mae_mean", np.nan),
                "observable_corr_distance": corr,
            }
        )
    latent_dir = ROOT / cfg["inputs"].get("latent_consistency_dir", "")
    if (latent_dir / "metrics.csv").exists():
        latent_metrics = pd.read_csv(latent_dir / "metrics.csv")
        latent_test = latent_metrics[
            latent_metrics["split"].eq("test") & latent_metrics["method"].eq("latent_recomputed")
        ]
        corr = np.nan
        if (latent_dir / "correlation_distance.csv").exists():
            corr_frame = pd.read_csv(latent_dir / "correlation_distance.csv")
            match = corr_frame[
                corr_frame["split"].eq("test") & corr_frame["method"].eq("latent_recomputed")
            ]
            if not match.empty:
                corr = float(match.iloc[0]["observable_corr_distance"])
        if not latent_test.empty:
            row = latent_test.iloc[0].to_dict()
            rows.append(
                {
                    "model": "joint_v1_posthoc_latent_recomputed",
                    "training_graph": "post-hoc fixed-head substitution using joint model latents",
                    "obs_log10_mae_mean": row.get("obs_log10_mae_mean", np.nan),
                    "state_fraction_mae_mean": np.nan,
                    "radius_state_fraction_mae_mean": np.nan,
                    "observable_corr_distance": corr,
                }
            )
    return pd.DataFrame(rows)


def build_coefficient_lookup(
    path: Path,
    radius_state_targets: list[str],
    observable_targets: list[str],
) -> dict[int, np.ndarray]:
    components = pd.read_csv(path)
    coeff_cols = []
    for observable in observable_targets:
        coeff_col = f"{observable}_per_fraction_coeff"
        contribution = components[f"{observable}_contribution_proxy"].to_numpy(dtype=float)
        population_fraction = components["population_fraction"].to_numpy(dtype=float)
        components[coeff_col] = np.divide(
            contribution,
            population_fraction,
            out=np.zeros_like(contribution, dtype=float),
            where=population_fraction > 1.0e-300,
        )
        coeff_cols.append(coeff_col)
    target_index = parse_radius_state_targets(radius_state_targets)
    lookup = {}
    for world_id, group in components.groupby("world_id", sort=False):
        group_index = group.set_index(["radius_bin", "state"])
        matrix = np.zeros((len(radius_state_targets), len(observable_targets)), dtype=np.float64)
        for target_idx, key in enumerate(target_index):
            if key in group_index.index:
                matrix[target_idx, :] = group_index.loc[key, coeff_cols].to_numpy(dtype=np.float64)
        lookup[int(world_id)] = matrix
    return lookup


def parse_radius_state_targets(radius_state_targets: list[str]) -> list[tuple[int, str]]:
    parsed = []
    for target in radius_state_targets:
        if not target.startswith("bin") or "_" not in target:
            raise ValueError(f"Unexpected radius-state target name: {target}")
        bin_id = int(target[3:5])
        state = target[6:]
        parsed.append((bin_id, state))
    return parsed


def load_split(path: Path, coefficient_lookup: dict[int, np.ndarray]) -> dict[str, np.ndarray]:
    with np.load(path) as data:
        output = {key: data[key] for key in data.files}
    coeff = []
    missing = []
    for world_id in output["world_id"].astype(int):
        if int(world_id) not in coefficient_lookup:
            missing.append(int(world_id))
        else:
            coeff.append(coefficient_lookup[int(world_id)])
    if missing:
        raise RuntimeError(f"Missing coefficient rows for world_id values: {missing[:10]}")
    output["coeff"] = np.stack(coeff, axis=0).astype(np.float64)
    return output


def loader(data: dict[str, np.ndarray], batch_size: int, shuffle: bool, num_workers: int) -> DataLoader:
    dataset = TensorDataset(
        torch.from_numpy(data["X"]).double(),
        torch.from_numpy(data["y_obs"]).double(),
        torch.from_numpy(data["y_obs_log10"]).double(),
        torch.from_numpy(data["y_state"]).double(),
        torch.from_numpy(data["y_radius_state"]).double(),
        torch.from_numpy(data["coeff"]).double(),
        torch.from_numpy(data["world_id"]).long(),
    )
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle, num_workers=num_workers)


def r2(true: np.ndarray, pred: np.ndarray) -> np.ndarray:
    ss_res = np.sum((true - pred) ** 2, axis=0)
    ss_tot = np.sum((true - np.mean(true, axis=0, keepdims=True)) ** 2, axis=0)
    return 1.0 - ss_res / np.maximum(ss_tot, 1.0e-12)


def kl_np(target: np.ndarray, pred: np.ndarray, eps: float = 1.0e-8) -> np.ndarray:
    target = np.clip(target, eps, None)
    target = target / np.clip(target.sum(axis=1, keepdims=True), eps, None)
    pred = np.clip(pred, eps, None)
    pred = pred / np.clip(pred.sum(axis=1, keepdims=True), eps, None)
    return np.sum(target * (np.log(target) - np.log(pred)), axis=1)


def observable_correlation_distance(true_log: np.ndarray, pred_log: np.ndarray) -> float:
    true_corr = np.corrcoef(true_log, rowvar=False)
    pred_corr = np.corrcoef(pred_log, rowvar=False)
    return float(np.linalg.norm(np.nan_to_num(pred_corr - true_corr), ord="fro"))


def plot_summary(
    observable_metrics: pd.DataFrame,
    corr_metrics: pd.DataFrame,
    comparison: pd.DataFrame,
    figure_path: Path,
) -> None:
    test_obs = observable_metrics[observable_metrics["split"].eq("test")]
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), constrained_layout=True)
    axes[0].bar(test_obs["observable"], test_obs["log10_mae"], color="#4f7db8")
    axes[0].set_ylabel("test log10 MAE")
    axes[0].set_title("A. Integrated-head errors")
    axes[0].grid(axis="y", alpha=0.25)

    test_corr = corr_metrics[corr_metrics["split"].eq("test")]
    axes[1].bar(["integrated"], test_corr["observable_corr_distance"], color="#b85c42")
    axes[1].set_ylabel("correlation distance")
    axes[1].set_title("B. Correlation structure")
    axes[1].grid(axis="y", alpha=0.25)

    comp = comparison.copy()
    axes[2].barh(comp["model"], comp["obs_log10_mae_mean"], color="#6c8f5f")
    axes[2].set_xlabel("test mean log10 MAE")
    axes[2].set_title("C. Context")
    axes[2].grid(axis="x", alpha=0.25)
    fig.savefig(figure_path, dpi=300)
    plt.close(fig)


def write_markdown(
    path: Path,
    metrics: pd.DataFrame,
    observable_metrics: pd.DataFrame,
    state_metrics: pd.DataFrame,
    corr_metrics: pd.DataFrame,
    comparison: pd.DataFrame,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Integrated-Head LABP Prototype",
        "",
        "This run trains a mechanistic-consistency prototype in which the neural network predicts only the discretized radius-state distribution. The four observables are computed during training from fixed radius-state observable-head coefficients. It therefore differs from the v1 joint amortized closure, which predicts observables and latent fractions in parallel.",
        "",
        "## Split Metrics",
        "",
        metrics.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Test Observable Metrics",
        "",
        observable_metrics[observable_metrics["split"].eq("test")].to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Test State Metrics",
        "",
        state_metrics[state_metrics["split"].eq("test")].to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Correlation Distance",
        "",
        corr_metrics.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Context Against Existing v1 Diagnostics",
        "",
        comparison.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Interpretation",
        "",
        "- The prototype is a stricter computational-graph check, not the highest-accuracy predictor.",
        "- Any observable prediction reported here is forced to pass through the predicted radius-state population.",
        "- Comparison with the joint v1 and post-hoc latent consistency audit separates predictive accuracy from mechanistic integration.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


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


if __name__ == "__main__":
    main()

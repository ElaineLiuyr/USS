"""Train a strict latent-to-observable LABP closure.

The network has no direct observable head.  It predicts a total active
population, a normalized radius-state population, cell-specific response
rates, and response gates.  All observables are then assembled by a
non-negative population integral.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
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
    DimensionlessPopulationIntegralLABP,
    DirectObservableAuxiliaryLABP,
    DirectObservableDecoderLABP,
    LABPClosureArchitecture,
    MechanisticIntegratedLABP,
)


@dataclass(frozen=True)
class TensorTransforms:
    observable_mean: torch.Tensor
    observable_std: torch.Tensor
    observable_floor_log10: torch.Tensor
    population_mean: torch.Tensor
    population_std: torch.Tensor
    rate_mean: torch.Tensor
    rate_std: torch.Tensor
    supported: torch.Tensor
    gate_power: float


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/labp_mechanistic_integrated_v2_condition.yaml")
    parser.add_argument("--device", default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--output-suffix", default="")
    parser.add_argument("--max-epochs", type=int, default=None)
    parser.add_argument("--results-dir", default=None)
    parser.add_argument("--figure", default=None)
    parser.add_argument("--run-tag", default="")
    parser.add_argument(
        "--observable-path",
        choices=["integral", "direct"],
        default=None,
        help="Use the no-bypass population integral or a direct observable head.",
    )
    parser.add_argument(
        "--auxiliary-supervision",
        choices=["full", "population_only", "none"],
        default=None,
        help=(
            "Choose generator-factor losses: full; population scale plus "
            "thermo-mechanical radius-state annotation only; or none."
        ),
    )
    parser.add_argument(
        "--selection-metric",
        choices=["total", "observable_mse"],
        default=None,
        help="Validation metric used for checkpoint selection and early stopping.",
    )
    args = parser.parse_args()

    cfg = load_yaml(ROOT / args.config)
    seed = int(args.seed if args.seed is not None else cfg["run"]["seed"])
    set_seed(seed)
    data_dir = output_path(ROOT / cfg["outputs"]["dataset_dir"], args.output_suffix)
    transforms = json.loads((data_dir / "transforms.json").read_text(encoding="utf-8"))
    train = load_split(data_dir / "train.npz")
    val = load_split(data_dir / "val.npz")
    test = load_split(data_dir / "test.npz")

    train_cfg = cfg["training"]
    observable_path = str(args.observable_path or train_cfg.get("observable_path", "integral"))
    auxiliary_supervision = str(
        args.auxiliary_supervision or train_cfg.get("auxiliary_supervision", "none")
    )
    selection_metric = str(
        args.selection_metric or train_cfg.get("selection_metric", "observable_mse")
    )
    validate_factor_target_mode(transforms, auxiliary_supervision)

    input_features = list(transforms["input_features"])
    observables = list(transforms["observable_targets"])
    states = list(transforms["state_targets"])
    cells = list(transforms["radius_state_targets"])
    if not cells:
        raise ValueError("Population-integral LABP requires quadrature cells")
    n_bins = len(transforms["radius_bins"])
    cell_topology = str(transforms.get("cell_topology", "radius_state"))
    if cell_topology == "radius_only":
        if states != ["radius_mass"] or len(cells) != n_bins:
            raise ValueError(
                "radius_only topology requires one neutral radius_mass cell per radius bin"
            )
    elif cell_topology == "radius_state":
        if len(cells) != n_bins * len(states):
            raise ValueError("Radius-state cells must form a complete bin x state grid")
    else:
        raise ValueError(f"Unexpected cell topology {cell_topology!r}")

    device = select_device(args.device or train_cfg.get("device", "auto"))
    factor_target_mode = str(transforms.get("factor_target_mode", "full"))
    effective_gate_power = (
        0.0
        if factor_target_mode in {"population_only", "none"}
        else float(train_cfg.get("gate_power", 50.0))
    )
    tensor_transforms = make_tensor_transforms(
        transforms,
        device,
        gate_power=effective_gate_power,
    )
    arch = LABPClosureArchitecture(
        input_dim=len(input_features),
        observable_dim=len(observables),
        state_dim=len(states),
        radius_state_dim=len(cells),
        hidden_dims=tuple(int(value) for value in cfg["model"]["hidden_dims"]),
        dropout=float(cfg["model"].get("dropout", 0.0)),
    )
    model_graph = str(cfg["model"].get("graph", "legacy_factor_scaled_integral"))
    if observable_path == "integral":
        if model_graph == "dimensionless_population_integral":
            validate_dimensionless_graph_contract(transforms, effective_gate_power)
            model = DimensionlessPopulationIntegralLABP(arch).double().to(device)
        elif model_graph == "legacy_factor_scaled_integral":
            model = MechanisticIntegratedLABP(arch).double().to(device)
        else:
            raise ValueError(f"Unsupported integral model graph: {model_graph}")
    else:
        if model_graph == "dimensionless_population_integral" and factor_target_mode == "none":
            validate_dimensionless_graph_contract(transforms, effective_gate_power)
            decoder_hidden_dims = tuple(
                int(value) for value in cfg["model"].get("direct_decoder_hidden_dims", [])
            )
            model = DirectObservableDecoderLABP(
                arch,
                decoder_hidden_dims=decoder_hidden_dims,
            ).double().to(device)
        else:
            model = DirectObservableAuxiliaryLABP(arch).double().to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=float(train_cfg["learning_rate"]),
        weight_decay=float(train_cfg["weight_decay"]),
    )
    loss_weights = {
        "observable": float(train_cfg.get("observable_loss_weight", 1.0)),
        "population": float(train_cfg.get("population_loss_weight", 0.0)),
        "radius_state": float(train_cfg.get("radius_state_loss_weight", 0.0)),
        "radius_reverse_kl": float(train_cfg.get("radius_state_reverse_kl_weight", 0.0)),
        "cell_rate": float(train_cfg.get("cell_rate_loss_weight", 0.0)),
        "cell_gate": float(train_cfg.get("cell_gate_loss_weight", 0.0)),
    }
    if auxiliary_supervision == "population_only":
        for key in ["cell_rate", "cell_gate"]:
            loss_weights[key] = 0.0
    elif auxiliary_supervision == "none":
        for key in ["population", "radius_state", "radius_reverse_kl", "cell_rate", "cell_gate"]:
            loss_weights[key] = 0.0
    batch_size = int(train_cfg["batch_size"])
    train_loader = make_loader(train, batch_size, True, int(train_cfg.get("num_workers", 0)))
    val_loader = make_loader(val, batch_size, False, int(train_cfg.get("num_workers", 0)))

    results_dir = (
        ROOT / args.results_dir
        if args.results_dir is not None
        else output_path(ROOT / cfg["outputs"]["results_dir"], args.output_suffix)
    )
    model_dir = ROOT / cfg["outputs"]["model_dir"]
    figure_path = (
        ROOT / args.figure
        if args.figure is not None
        else output_file(ROOT / cfg["outputs"]["figure"], args.output_suffix)
    )
    results_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)
    figure_path.parent.mkdir(parents=True, exist_ok=True)

    best_state = None
    best_val = math.inf
    best_epoch = 0
    patience = int(train_cfg["patience"])
    history = []
    started = time.perf_counter()
    epoch_limit = int(args.max_epochs if args.max_epochs is not None else train_cfg["epochs"])
    for epoch in range(1, epoch_limit + 1):
        train_metrics = run_epoch(
            model,
            train_loader,
            optimizer,
            tensor_transforms,
            loss_weights,
            observable_path,
            float(train_cfg.get("gradient_clip_norm", 0.0)),
            device,
        )
        val_metrics = run_epoch(
            model,
            val_loader,
            None,
            tensor_transforms,
            loss_weights,
            observable_path,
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
                f"epoch={epoch:04d} train={train_metrics['total']:.5f} "
                f"val={val_metrics['total']:.5f} val_obs={val_metrics['observable_mse']:.5f} "
                f"val_radius_kl={val_metrics['radius_state_kl']:.5f}"
            )
        selection_value = val_metrics[selection_metric]
        if selection_value < best_val:
            best_val = selection_value
            best_epoch = epoch
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
        elif epoch - best_epoch >= patience:
            print(f"Early stopping at epoch {epoch}; best epoch {best_epoch}")
            break
    if best_state is None:
        raise RuntimeError("Training did not produce a finite validation checkpoint")
    model.load_state_dict(best_state)

    pd.DataFrame(history).to_csv(results_dir / "history.csv", index=False)
    metric_rows: list[dict] = []
    observable_rows: list[dict] = []
    state_rows: list[dict] = []
    attribution_rows: list[dict] = []
    prediction_frames = []
    for split_name, split_data in [("train", train), ("val", val), ("test", test)]:
        prediction = predict(
            model,
            split_data,
            batch_size,
            tensor_transforms,
            device,
            observable_path,
        )
        metrics, by_observable, by_state, frame, attribution = evaluate_split(
            split_name,
            split_data,
            prediction,
            transforms,
            observables,
            states,
            n_bins,
        )
        metric_rows.append(metrics)
        observable_rows.extend(by_observable)
        state_rows.extend(by_state)
        attribution_rows.extend(attribution)
        prediction_frames.append(frame)

    metrics_frame = pd.DataFrame(metric_rows)
    observable_frame = pd.DataFrame(observable_rows)
    state_frame = pd.DataFrame(state_rows)
    attribution_frame = pd.DataFrame(attribution_rows)
    predictions = pd.concat(prediction_frames, ignore_index=True)
    metrics_frame.to_csv(results_dir / "metrics.csv", index=False)
    observable_frame.to_csv(results_dir / "metrics_by_observable.csv", index=False)
    state_frame.to_csv(results_dir / "metrics_by_state.csv", index=False)
    attribution_frame.to_csv(results_dir / "attribution_by_state.csv", index=False)
    predictions.to_csv(results_dir / "predictions_all_splits.csv", index=False)
    predictions[predictions["split"].eq("test")].to_csv(results_dir / "predictions_test.csv", index=False)

    run_name = cfg["run"]["name"] + (f"_{args.output_suffix}" if args.output_suffix else "")
    if args.run_tag:
        run_name += f"_{args.run_tag}"
    checkpoint = model_dir / f"{run_name}.pt"
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "architecture": arch.__dict__,
            "transforms": transforms,
            "config": cfg,
            "seed": seed,
            "best_epoch": best_epoch,
            "best_val_loss": best_val,
            "selection_metric": selection_metric,
            "graph": graph_description(observable_path, auxiliary_supervision),
            "observable_path": observable_path,
            "auxiliary_supervision": auxiliary_supervision,
            "factor_target_mode": factor_target_mode,
            "model_graph": model_graph,
            "effective_gate_power": effective_gate_power,
        },
        checkpoint,
    )
    plot_predictions(predictions[predictions["split"].eq("test")], observables, figure_path)
    write_summary(
        results_dir / "summary.md",
        cfg,
        seed,
        best_epoch,
        metrics_frame,
        observable_frame,
        state_frame,
        transforms,
        observable_path,
        auxiliary_supervision,
    )
    condition_overlap_counts = {
        "train_val": int(len(set(train["condition_id"].astype(int)) & set(val["condition_id"].astype(int)))),
        "train_test": int(len(set(train["condition_id"].astype(int)) & set(test["condition_id"].astype(int)))),
        "val_test": int(len(set(val["condition_id"].astype(int)) & set(test["condition_id"].astype(int)))),
    }
    (results_dir / "run_summary.json").write_text(
        json.dumps(
            {
                "run_name": run_name,
                "seed": seed,
                "device": str(device),
                "best_epoch": best_epoch,
                "best_val_loss": best_val,
                "selection_metric": selection_metric,
                "epoch_limit": epoch_limit,
                "epochs_completed": int(len(history)),
                "parameter_count": int(sum(parameter.numel() for parameter in model.parameters())),
                "checkpoint": str(checkpoint.relative_to(ROOT)),
                "figure": str(figure_path.relative_to(ROOT)),
                "condition_disjoint": not any(condition_overlap_counts.values()),
                "condition_overlap_counts": condition_overlap_counts,
                "source_integral_max_relative_error": transforms["source_integral_max_relative_error"],
                "training_graph": graph_description(observable_path, auxiliary_supervision),
                "model_graph": model_graph,
                "direct_observable_head": observable_path == "direct",
                "observable_path": observable_path,
                "auxiliary_supervision": auxiliary_supervision,
                "factor_target_mode": factor_target_mode,
                "cell_response_target_mode": transforms.get("cell_response_target_mode"),
                "effective_gate_power": effective_gate_power,
                "loss_weights": loss_weights,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Wrote {results_dir}")
    print(metrics_frame.to_string(index=False))


def run_epoch(
    model: torch.nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer | None,
    transforms: TensorTransforms,
    weights: dict[str, float],
    observable_path: str,
    gradient_clip: float,
    device: torch.device,
) -> dict[str, float]:
    training = optimizer is not None
    model.train(training)
    totals: dict[str, float] = {}
    rows = 0
    context = torch.enable_grad() if training else torch.no_grad()
    with context:
        for batch in loader:
            values = [value.to(device) for value in batch]
            x, y_obs, _y_obs_log, _y_state, y_radius, y_pop_std, _y_pop_log, y_rate, rate_mask, y_gate, _world, _condition = values
            if training:
                optimizer.zero_grad(set_to_none=True)
            output = model(x)
            pred_obs, _terms = observable_prediction(output, transforms, observable_path)
            observable_mse = F.mse_loss(pred_obs, y_obs)
            population_mse = (
                F.mse_loss(output["population_log10_std"], y_pop_std)
                if weights["population"] > 0.0
                else torch.zeros((), dtype=x.dtype, device=device)
            )
            radius_kl = (
                state_fraction_kl(output["radius_state_logits"], y_radius)
                if weights["radius_state"] > 0.0
                else torch.zeros((), dtype=x.dtype, device=device)
            )
            radius_reverse = (
                state_fraction_reverse_kl(output["radius_state_logits"], y_radius)
                if weights["radius_reverse_kl"] > 0.0
                else torch.zeros((), dtype=x.dtype, device=device)
            )
            if weights["cell_rate"] > 0.0 and rate_mask.any():
                rate_mse = F.mse_loss(output["cell_rate_log10_std"][rate_mask], y_rate[rate_mask])
            else:
                rate_mse = torch.zeros((), dtype=x.dtype, device=device)
            if weights["cell_gate"] > 0.0:
                supported = transforms.supported.unsqueeze(0).expand_as(y_gate)
                gate_bce = F.binary_cross_entropy_with_logits(
                    output["cell_gate_logits"][supported], y_gate[supported]
                )
            else:
                gate_bce = torch.zeros((), dtype=x.dtype, device=device)
            total = (
                weights["observable"] * observable_mse
                + weights["population"] * population_mse
                + weights["radius_state"] * radius_kl
                + weights["radius_reverse_kl"] * radius_reverse
                + weights["cell_rate"] * rate_mse
                + weights["cell_gate"] * gate_bce
            )
            losses = {
                "total": total,
                "observable_mse": observable_mse,
                "population_mse": population_mse,
                "radius_state_kl": radius_kl,
                "radius_state_reverse_kl": radius_reverse,
                "cell_rate_mse": rate_mse,
                "cell_gate_bce": gate_bce,
            }
            if not torch.isfinite(total):
                raise RuntimeError("Non-finite mechanistic LABP loss")
            if training:
                total.backward()
                if gradient_clip > 0.0:
                    torch.nn.utils.clip_grad_norm_(model.parameters(), gradient_clip)
                optimizer.step()
            batch_rows = int(x.shape[0])
            for key, value in losses.items():
                totals[key] = totals.get(key, 0.0) + float(value.detach().cpu()) * batch_rows
            rows += batch_rows
    return {key: value / max(rows, 1) for key, value in totals.items()}


def integrate_observables(
    output: dict[str, torch.Tensor],
    transforms: TensorTransforms,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Apply the sole observable path: a non-negative radius-state integral."""

    ln10 = math.log(10.0)
    fraction_log10 = F.log_softmax(output["radius_state_logits"], dim=-1) / ln10
    population_log10 = (
        output["population_log10_std"] * transforms.population_std + transforms.population_mean
    )
    rate_log10 = output["cell_rate_log10_std"] * transforms.rate_std + transforms.rate_mean
    gate_log10 = transforms.gate_power * F.logsigmoid(output["cell_gate_logits"]) / ln10
    cell_terms = (
        population_log10[:, None, None]
        + fraction_log10[:, :, None]
        + rate_log10
        + gate_log10
    )
    cell_terms = cell_terms.masked_fill(~transforms.supported.unsqueeze(0), -torch.inf)
    observable_log10 = torch.logsumexp(cell_terms * ln10, dim=1) / ln10
    observable_log10 = torch.maximum(observable_log10, transforms.observable_floor_log10)
    observable_std = (observable_log10 - transforms.observable_mean) / transforms.observable_std
    return observable_std, cell_terms


def observable_prediction(
    output: dict[str, torch.Tensor],
    transforms: TensorTransforms,
    observable_path: str,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Return the selected observable output while retaining integral terms for audits."""

    integral_observable, cell_terms = integrate_observables(output, transforms)
    if observable_path == "integral":
        return integral_observable, cell_terms
    if "direct_observable_std" not in output:
        raise KeyError("Direct observable path requested without direct_observable_std")
    return output["direct_observable_std"], cell_terms


@torch.no_grad()
def predict(
    model: torch.nn.Module,
    data: dict[str, np.ndarray],
    batch_size: int,
    transforms: TensorTransforms,
    device: torch.device,
    observable_path: str,
) -> dict[str, np.ndarray]:
    model.eval()
    chunks: dict[str, list[np.ndarray]] = {}
    for batch in make_loader(data, batch_size, False, 0):
        output = model(batch[0].to(device))
        observable_std, cell_terms = observable_prediction(output, transforms, observable_path)
        values = {
            **output,
            "observable_std": observable_std,
            "cell_terms_log10": cell_terms,
        }
        for key, value in values.items():
            chunks.setdefault(key, []).append(value.detach().cpu().numpy())
    return {key: np.concatenate(value, axis=0) for key, value in chunks.items()}


def evaluate_split(
    split: str,
    data: dict[str, np.ndarray],
    prediction: dict[str, np.ndarray],
    transforms: dict,
    observables: list[str],
    states: list[str],
    n_bins: int,
) -> tuple[dict, list[dict], list[dict], pd.DataFrame, list[dict]]:
    obs_mean = np.asarray(transforms["observable_log10_mean"], dtype=float)
    obs_std = np.asarray(transforms["observable_log10_std"], dtype=float)
    obs_pred = prediction["observable_std"] * obs_std + obs_mean
    obs_true = data["y_obs_log10"].astype(float)
    obs_error = obs_pred - obs_true
    obs_mae = np.mean(np.abs(obs_error), axis=0)
    obs_rmse = np.sqrt(np.mean(obs_error**2, axis=0))
    obs_r2 = r2_score(obs_true, obs_pred)

    pop_pred = (
        prediction["population_log10_std"] * float(transforms["population_log10_std"])
        + float(transforms["population_log10_mean"])
    )
    pop_true = data["y_population_log10"].astype(float)
    radius_pred = softmax_np(prediction["radius_state_logits"])
    radius_true = data["y_radius_state"].astype(float)
    radius_kl = kl_np(radius_true, radius_pred)
    state_pred = radius_pred.reshape(-1, n_bins, len(states)).sum(axis=1)
    state_true = data["y_state"].astype(float)

    factor_target_mode = str(transforms.get("factor_target_mode", "full"))
    positive_rate = data["y_cell_rate_mask"].astype(bool)
    rate_mean = np.asarray(transforms["cell_rate_log10_mean"], dtype=float)
    rate_std = np.asarray(transforms["cell_rate_log10_std"], dtype=float)
    rate_pred = prediction["cell_rate_log10_std"] * rate_std[None, :, :] + rate_mean[None, :, :]
    rate_true = data["y_cell_rate_log10_std"].astype(float) * rate_std[None, :, :] + rate_mean[None, :, :]
    rate_mae = (
        float(np.mean(np.abs(rate_pred[positive_rate] - rate_true[positive_rate])))
        if factor_target_mode == "full" and np.any(positive_rate)
        else np.nan
    )
    supported = np.asarray(transforms["cell_observable_supported"], dtype=bool)[None, :, :]
    gate_true = data["y_cell_gate"].astype(bool)
    gate_pred = sigmoid_np(prediction["cell_gate_logits"])
    supported_full = np.broadcast_to(supported, gate_true.shape)
    gate_accuracy = (
        float(np.mean((gate_pred[supported_full] >= 0.5) == gate_true[supported_full]))
        if factor_target_mode == "full"
        else np.nan
    )

    has_factor_labels = bool(transforms.get("factor_labels_present", True))
    factor_metric = lambda value: float(value) if has_factor_labels else np.nan
    metric = {
        "split": split,
        "rows": int(len(obs_true)),
        "conditions": int(len(np.unique(data["condition_id"]))),
        "factor_target_mode": factor_target_mode,
        "obs_log10_mae_mean": float(obs_mae.mean()),
        "obs_log10_rmse_mean": float(obs_rmse.mean()),
        "obs_r2_mean": float(np.nanmean(obs_r2)),
        "obs_r2_defined_observables": int(np.isfinite(obs_r2).sum()),
        "population_log10_mae": factor_metric(np.mean(np.abs(pop_pred - pop_true))),
        "radius_state_fraction_mae_mean": factor_metric(np.mean(np.abs(radius_pred - radius_true))),
        "radius_state_kl_mean": factor_metric(radius_kl.mean()),
        "state_fraction_mae_mean": factor_metric(np.mean(np.abs(state_pred - state_true))),
        "cell_rate_positive_log10_mae": rate_mae,
        "cell_gate_accuracy": gate_accuracy,
    }
    by_observable = [
        {
            "split": split,
            "observable": observable,
            "log10_mae": float(obs_mae[index]),
            "log10_rmse": float(obs_rmse[index]),
            "r2_log10": float(obs_r2[index]),
        }
        for index, observable in enumerate(observables)
    ]
    by_state = []
    for index, state in enumerate(states):
        error = state_pred[:, index] - state_true[:, index]
        by_state.append(
            {
                "split": split,
                "state": state,
                "diagnostic_role": (
                    "factor_labels_absent"
                    if not has_factor_labels
                    else "population_annotation_sensitivity"
                    if factor_target_mode == "population_only"
                    else "generator_factor_target"
                ),
                "fraction_mae": factor_metric(np.mean(np.abs(error))),
                "fraction_rmse": factor_metric(np.sqrt(np.mean(error**2))),
                "true_mean_fraction": factor_metric(state_true[:, index].mean()),
                "true_p95_fraction": factor_metric(np.quantile(state_true[:, index], 0.95)),
                "true_max_fraction": factor_metric(state_true[:, index].max()),
                "pred_mean_fraction": factor_metric(state_pred[:, index].mean()),
            }
        )

    columns: dict[str, np.ndarray] = {
        "split": np.full(len(obs_true), split, dtype=object),
        "world_id": data["world_id"].astype(int),
        "condition_id": data["condition_id"].astype(int),
    }
    for index, observable in enumerate(observables):
        columns[f"{observable}_true_log10"] = obs_true[:, index]
        columns[f"{observable}_pred_log10"] = obs_pred[:, index]
    if has_factor_labels:
        columns["population_true_log10"] = pop_true
        columns["population_pred_log10"] = pop_pred
        for index, state in enumerate(states):
            columns[f"{state}_true_fraction"] = state_true[:, index]
            columns[f"{state}_pred_fraction"] = state_pred[:, index]
    frame = pd.DataFrame(columns)
    attribution = state_attribution_rows(
        split,
        data,
        prediction,
        transforms,
        observables,
        states,
        n_bins,
    )
    return metric, by_observable, by_state, frame, attribution


def state_attribution_rows(
    split: str,
    data: dict[str, np.ndarray],
    prediction: dict[str, np.ndarray],
    transforms: dict,
    observables: list[str],
    states: list[str],
    n_bins: int,
) -> list[dict]:
    if not bool(transforms.get("factor_labels_present", True)):
        return []
    rate_mean = np.asarray(transforms["cell_rate_log10_mean"], dtype=float)
    rate_std = np.asarray(transforms["cell_rate_log10_std"], dtype=float)
    true_rate = data["y_cell_rate_log10_std"].astype(float) * rate_std[None, :, :] + rate_mean[None, :, :]
    true_fraction = data["y_radius_state"].astype(float)
    true_population = data["y_population_log10"].astype(float)
    true_terms = true_population[:, None, None] + np.log10(np.clip(true_fraction[:, :, None], 1.0e-300, None)) + true_rate
    true_terms[~data["y_cell_rate_mask"].astype(bool)] = -np.inf
    pred_terms = prediction["cell_terms_log10"].astype(float)
    true_obs_raw = data["y_obs_raw"].astype(float)
    has_response_factor_targets = str(transforms.get("factor_target_mode", "full")) == "full"
    rows: list[dict] = []
    for observable_index, observable in enumerate(observables):
        valid = true_obs_raw[:, observable_index] > 0.0
        for state_index, state in enumerate(states):
            cell_indices = np.arange(state_index, n_bins * len(states), len(states))
            true_share = contribution_share(true_terms[:, :, observable_index], cell_indices)
            pred_share = contribution_share(pred_terms[:, :, observable_index], cell_indices)
            rows.append(
                {
                    "split": split,
                    "observable": observable,
                    "state": state,
                    "state_interpretation": (
                        "posthoc_permutation_nonidentified"
                        if str(transforms.get("factor_target_mode", "full")) == "none"
                        else "thermo_mechanical_annotation"
                    ),
                    "positive_worlds": int(valid.sum()),
                    "true_mean_contribution_fraction_positive": (
                        float(np.nanmean(true_share[valid]))
                        if has_response_factor_targets and np.any(valid)
                        else np.nan
                    ),
                    "pred_mean_contribution_fraction_positive": float(np.nanmean(pred_share[valid])) if np.any(valid) else np.nan,
                }
            )
    return rows


def contribution_share(log10_terms: np.ndarray, cell_indices: np.ndarray) -> np.ndarray:
    ln10 = math.log(10.0)
    maximum = np.max(log10_terms, axis=1, keepdims=True)
    finite = np.isfinite(maximum)
    shifted = np.full_like(log10_terms, -np.inf)
    np.subtract(log10_terms, maximum, out=shifted, where=np.broadcast_to(finite, log10_terms.shape))
    weights = np.exp(shifted * ln10)
    denominator = weights.sum(axis=1)
    numerator = weights[:, cell_indices].sum(axis=1)
    return np.divide(numerator, denominator, out=np.full_like(numerator, np.nan), where=denominator > 0.0)


def make_tensor_transforms(transforms: dict, device: torch.device, gate_power: float) -> TensorTransforms:
    return TensorTransforms(
        observable_mean=torch.tensor(transforms["observable_log10_mean"], dtype=torch.float64, device=device),
        observable_std=torch.tensor(transforms["observable_log10_std"], dtype=torch.float64, device=device),
        observable_floor_log10=torch.log10(
            torch.tensor(transforms["observable_log10_floor"], dtype=torch.float64, device=device)
        ),
        population_mean=torch.tensor(float(transforms["population_log10_mean"]), dtype=torch.float64, device=device),
        population_std=torch.tensor(float(transforms["population_log10_std"]), dtype=torch.float64, device=device),
        rate_mean=torch.tensor(transforms["cell_rate_log10_mean"], dtype=torch.float64, device=device),
        rate_std=torch.tensor(transforms["cell_rate_log10_std"], dtype=torch.float64, device=device),
        supported=torch.tensor(transforms["cell_observable_supported"], dtype=torch.bool, device=device),
        gate_power=gate_power,
    )


def load_split(path: Path) -> dict[str, np.ndarray]:
    with np.load(path) as loaded:
        return {key: loaded[key] for key in loaded.files}


def make_loader(data: dict[str, np.ndarray], batch_size: int, shuffle: bool, num_workers: int) -> DataLoader:
    tensors = TensorDataset(
        torch.tensor(data["X"], dtype=torch.float64),
        torch.tensor(data["y_obs"], dtype=torch.float64),
        torch.tensor(data["y_obs_log10"], dtype=torch.float64),
        torch.tensor(data["y_state"], dtype=torch.float64),
        torch.tensor(data["y_radius_state"], dtype=torch.float64),
        torch.tensor(data["y_population_log10_std"], dtype=torch.float64),
        torch.tensor(data["y_population_log10"], dtype=torch.float64),
        torch.tensor(data["y_cell_rate_log10_std"], dtype=torch.float64),
        torch.tensor(data["y_cell_rate_mask"], dtype=torch.bool),
        torch.tensor(data["y_cell_gate"], dtype=torch.float64),
        torch.tensor(data["world_id"], dtype=torch.int64),
        torch.tensor(data["condition_id"], dtype=torch.int64),
    )
    return DataLoader(tensors, batch_size=batch_size, shuffle=shuffle, num_workers=num_workers)


def plot_predictions(frame: pd.DataFrame, observables: list[str], path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(8, 8), constrained_layout=True)
    for axis, observable in zip(axes.flat, observables):
        true = frame[f"{observable}_true_log10"]
        pred = frame[f"{observable}_pred_log10"]
        axis.scatter(true, pred, s=13, alpha=0.55)
        low = float(min(true.min(), pred.min()))
        high = float(max(true.max(), pred.max()))
        axis.plot([low, high], [low, high], color="black", linewidth=1)
        axis.set(title=observable, xlabel="true log10", ylabel="integrated prediction log10")
        axis.grid(alpha=0.25)
    fig.savefig(path, dpi=220)
    plt.close(fig)


def write_summary(
    path: Path,
    cfg: dict,
    seed: int,
    best_epoch: int,
    metrics: pd.DataFrame,
    observable_metrics: pd.DataFrame,
    state_metrics: pd.DataFrame,
    transforms: dict,
    observable_path: str,
    auxiliary_supervision: str,
) -> None:
    test = metrics[metrics["split"].eq("test")].iloc[0]
    obs_test = observable_metrics[observable_metrics["split"].eq("test")]
    state_test = state_metrics[state_metrics["split"].eq("test")]
    lines = [
        "# Strict latent-to-observable LABP",
        "",
        f"- Seed: `{seed}`; best epoch: `{best_epoch}`.",
        f"- Split: `{transforms['split_strategy']['type']}`; test conditions: `{int(test['conditions'])}`.",
        f"- Observable path: **{observable_path}**; auxiliary supervision: **{auxiliary_supervision}**.",
        f"- Graph: {graph_description(observable_path, auxiliary_supervision)}.",
        f"- Source integral closure: {source_integral_summary(transforms)}.",
        f"- Test mean log10 MAE: `{test['obs_log10_mae_mean']:.4f}`; mean R²: `{test['obs_r2_mean']:.4f}`.",
        f"- Test radius-state fraction MAE: `{test['radius_state_fraction_mae_mean']:.4e}`.",
        "- Factor labels are absent; interface placeholders are excluded from factor metrics (N/A)."
        if transforms.get("factor_target_mode") == "none"
        else "- Population/thermo-mechanical factors are annotation-sensitivity targets; response factors are unsupervised."
        if transforms.get("factor_target_mode") == "population_only"
        else "- All factor metrics compare against generator factor targets.",
        "",
        "## Test observables",
        "",
        obs_test.to_markdown(index=False, floatfmt=".5g"),
        "",
        "## Test states",
        "",
        state_test.to_markdown(index=False, floatfmt=".5g"),
        "",
        f"Config: `{cfg['run']['name']}`.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def graph_description(observable_path: str, auxiliary_supervision: str) -> str:
    if auxiliary_supervision == "full":
        supervision = (
            "directly supervised factors (generator population, composition, response, and gates)"
        )
    elif auxiliary_supervision == "population_only":
        supervision = "supervised population/thermo-mechanical composition and observable-learned response"
    else:
        supervision = "unsupervised factors learned only from macroscopic observables"
    if observable_path == "integral":
        return f"descriptors -> {supervision} -> nonnegative population integral -> observables"
    if auxiliary_supervision == "none":
        return "descriptors -> clean direct observable decoder (no factor heads or factor labels)"
    return f"descriptors -> direct observable head + {supervision} auxiliary heads"


def validate_factor_target_mode(transforms: dict, auxiliary_supervision: str) -> None:
    """Enforce that disabled response supervision also uses neutral transforms."""

    if auxiliary_supervision not in {"full", "population_only", "none"}:
        raise ValueError(f"Unexpected auxiliary supervision mode {auxiliary_supervision!r}")
    factor_mode = str(transforms.get("factor_target_mode", "full"))
    if auxiliary_supervision == "full" and factor_mode != "full":
        raise ValueError("Full auxiliary supervision requires data.factor_target_mode=full")
    if auxiliary_supervision in {"population_only", "none"} and factor_mode == "full":
        raise ValueError(
            f"auxiliary_supervision={auxiliary_supervision} requires neutral response transforms; "
            "prepare data with factor_target_mode=population_only or none"
        )
    if factor_mode in {"population_only", "none"}:
        if transforms.get("cell_response_target_mode") != "neutral_dimension_driven_not_generator_supervised":
            raise ValueError("Neutral factor modes must not contain generator response targets")
        reference = transforms.get("fixed_response_reference_m3")
        if reference is None or not np.isfinite(float(reference)) or float(reference) <= 0.0:
            raise ValueError("Neutral factor modes require fixed_response_reference_m3")


def validate_dimensionless_graph_contract(transforms: dict, gate_power: float) -> None:
    """Reject target-derived factor transforms on the primary clean graph."""

    factor_mode = str(transforms.get("factor_target_mode", "full"))
    if factor_mode != "none":
        raise ValueError("The clean dimensionless graph requires factor_target_mode=none")
    if transforms.get("generator_factor_sources") is not None:
        raise ValueError("The clean graph forbids every generator factor source")
    if bool(transforms.get("factor_labels_present", True)):
        raise ValueError("The clean graph requires factor labels to be absent")
    for key in (
        "population_factor_label_present",
        "composition_factor_labels_present",
        "response_factor_labels_present",
    ):
        if bool(transforms.get(key, True)):
            raise ValueError(f"The clean graph requires {key}=false")
    for key in ("source_state_csv", "source_radius_state_csv", "source_radius_state_observable_csv"):
        if transforms.get(key) is not None:
            raise ValueError(f"The clean graph forbids non-null {key}")
    if transforms.get("factor_arrays_role") != "constant_shape_placeholders_not_training_labels":
        raise ValueError("Clean factor arrays must be declared as interface-only constants")
    if str(transforms.get("cell_topology")) != "radius_only":
        raise ValueError("The clean graph requires a radius-only cell topology")
    states = list(transforms.get("state_targets", []))
    if states != ["radius_mass"]:
        raise ValueError("The clean radius-only interface permits only radius_mass")
    bins = list(transforms.get("radius_bins", []))
    expected_cells = [
        f"bin{bin_index:02d}_radius_mass"
        for bin_index in range(len(bins))
    ]
    if list(transforms.get("radius_state_targets", [])) != expected_cells:
        raise ValueError("Clean cells must be the complete fixed radius-only grid")
    if bool(transforms.get("observable_targets_use_state_probabilities", True)):
        raise ValueError("Clean observable targets must not use state probabilities")
    population_reference = float(transforms.get("population_reference_m3", np.nan))
    response_reference = float(transforms.get("fixed_response_reference_m3", np.nan))
    if not np.isfinite(population_reference) or population_reference <= 0.0:
        raise ValueError("A fixed positive population_reference_m3 is required")
    if not np.isclose(response_reference, population_reference, rtol=0.0, atol=0.0):
        raise ValueError("Population and response references must be the same fixed density scale")
    expected_log10 = float(np.log10(population_reference))
    if not np.isclose(float(transforms["population_log10_mean"]), expected_log10):
        raise ValueError("Population transform must use the fixed reference, not target statistics")
    if not np.isclose(float(transforms["population_log10_std"]), 1.0):
        raise ValueError("Population transform scale must be the fixed identity scale")
    rate_mean = np.asarray(transforms["cell_rate_log10_mean"], dtype=float)
    rate_std = np.asarray(transforms["cell_rate_log10_std"], dtype=float)
    supported = np.asarray(transforms["cell_observable_supported"], dtype=bool)
    if not np.allclose(rate_mean, -expected_log10):
        raise ValueError("Response transform must use 1/population_reference_m3 in every cell")
    if not np.allclose(rate_std, 1.0):
        raise ValueError("Response transform scale must be the fixed identity scale")
    if not np.all(supported):
        raise ValueError("Every cell-observable edge must be enabled independently of targets")
    if not np.isclose(float(gate_power), 0.0):
        raise ValueError("The clean dimensionless graph has no learned response gate")


def source_integral_summary(transforms: dict) -> str:
    value = transforms.get("source_integral_max_relative_error")
    if value is None:
        return "not applicable (generator response factors are absent)"
    return f"maximum relative error `{float(value):.3e}`"


def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> np.ndarray:
    residual = np.sum((y_true - y_pred) ** 2, axis=0)
    total = np.sum((y_true - y_true.mean(axis=0)) ** 2, axis=0)
    ratio = np.divide(residual, total, out=np.full_like(total, np.nan), where=total > 0.0)
    return 1.0 - ratio


def softmax_np(values: np.ndarray) -> np.ndarray:
    shifted = values - np.max(values, axis=-1, keepdims=True)
    exp = np.exp(shifted)
    return exp / exp.sum(axis=-1, keepdims=True)


def sigmoid_np(values: np.ndarray) -> np.ndarray:
    return np.where(values >= 0.0, 1.0 / (1.0 + np.exp(-values)), np.exp(values) / (1.0 + np.exp(values)))


def kl_np(target: np.ndarray, prediction: np.ndarray, eps: float = 1.0e-12) -> np.ndarray:
    target = np.clip(target, eps, None)
    target = target / target.sum(axis=-1, keepdims=True)
    prediction = np.clip(prediction, eps, None)
    prediction = prediction / prediction.sum(axis=-1, keepdims=True)
    return np.sum(target * (np.log(target) - np.log(prediction)), axis=-1)


def output_path(path: Path, suffix: str) -> Path:
    return path if not suffix else path.parent / f"{path.name}_{suffix}"


def output_file(path: Path, suffix: str) -> Path:
    return path if not suffix else path.with_name(f"{path.stem}_{suffix}{path.suffix}")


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

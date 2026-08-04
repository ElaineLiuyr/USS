"""Recompute baseline split outputs from frozen checkpoints without retraining."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import torch
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.train_mechanistic_baseline import evaluate, load_split, make_loader, predict, select_device
from src.models.labp_closure import (
    LABPClosureArchitecture,
    ObservableOnlyClosureMLP,
    RadiusNoStateClosureMLP,
    SingleScalarFlexibleDecoderClosureMLP,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/labp_mechanistic_integrated_v2_condition_4state.yaml")
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()
    with (ROOT / args.config).open("r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    data_dir = ROOT / args.data_dir
    output_dir = ROOT / args.output_dir
    transforms = json.loads((data_dir / "transforms.json").read_text(encoding="utf-8"))
    checkpoint = torch.load(output_dir / "model.pt", map_location="cpu", weights_only=False)
    model_name = str(checkpoint["model"])
    arch = LABPClosureArchitecture(**checkpoint["architecture"])
    if model_name == "direct":
        model = ObservableOnlyClosureMLP(arch)
    elif model_name == "radius_no_state":
        model = RadiusNoStateClosureMLP(arch, radius_dim=len(transforms["radius_bins"]))
    elif model_name == "scalar":
        decoder_dims = tuple(int(value) for value in cfg["model"].get("scalar_decoder_hidden_dims", [32, 32]))
        model = SingleScalarFlexibleDecoderClosureMLP(arch, decoder_hidden_dims=decoder_dims)
    else:
        raise ValueError(f"Unknown baseline checkpoint model {model_name!r}")
    device = select_device(args.device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model = model.double().to(device)
    observables = list(transforms["observable_targets"])
    states = list(transforms["state_targets"])
    n_bins = len(transforms["radius_bins"])
    batch_size = int(cfg["training"]["batch_size"])
    num_workers = int(cfg["training"].get("num_workers", 0))
    metric_rows = []
    observable_rows = []
    prediction_frames = []
    for split in ["train", "val", "test"]:
        data = load_split(data_dir / f"{split}.npz")
        loader = make_loader(data, n_bins, len(states), batch_size, False, num_workers)
        prediction = predict(model, loader, model_name, device)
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
    by_observable = pd.DataFrame(observable_rows)
    predictions = pd.concat(prediction_frames, ignore_index=True)
    metrics.to_csv(output_dir / "metrics.csv", index=False)
    by_observable.to_csv(output_dir / "metrics_by_observable.csv", index=False)
    predictions.to_csv(output_dir / "predictions_all_splits.csv", index=False)
    predictions[predictions["split"].eq("test")].to_csv(output_dir / "predictions_test.csv", index=False)
    print(output_dir.relative_to(ROOT), metrics.to_dict("records"))


if __name__ == "__main__":
    main()

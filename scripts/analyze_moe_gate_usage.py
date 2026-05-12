"""Analyze expert usage for a trained mixture-of-experts surrogate."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models.single_bubble_surrogate import SurrogateArchitecture, build_surrogate_model


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--data-dir", default="data/single_bubble/surrogate_v1")
    parser.add_argument("--outdir", required=True)
    parser.add_argument("--batch-size", type=int, default=4096)
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()

    checkpoint_path = ROOT / args.checkpoint
    data_dir = ROOT / args.data_dir
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)

    device = _select_device(args.device)
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=False)
    if checkpoint["model_type"] != "moe_mlp":
        raise ValueError(f"Expected moe_mlp checkpoint, got {checkpoint['model_type']}")
    arch = SurrogateArchitecture(**checkpoint["architecture"])
    model = build_surrogate_model("moe_mlp", arch).to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    overall_rows = []
    state_rows = []
    for split in ["train", "val", "test", "ood_frequency", "ood_radius"]:
        data = np.load(data_dir / f"{split}.npz")
        metadata = pd.read_csv(data_dir / f"metadata_{split}.csv")
        weights = _predict_gate_weights(model, data["X"], args.batch_size, device)
        hard = weights.argmax(axis=1)

        for expert_idx in range(weights.shape[1]):
            overall_rows.append(
                {
                    "split": split,
                    "expert": expert_idx,
                    "mean_weight": float(weights[:, expert_idx].mean()),
                    "hard_count": int((hard == expert_idx).sum()),
                    "hard_fraction": float((hard == expert_idx).mean()),
                }
            )

        metadata = metadata.copy()
        metadata["hard_expert"] = hard
        for expert_idx in range(weights.shape[1]):
            metadata[f"expert_{expert_idx}_weight"] = weights[:, expert_idx]
        for state, group in metadata.groupby("pi_phys_dominant_state", dropna=False):
            for expert_idx in range(weights.shape[1]):
                state_rows.append(
                    {
                        "split": split,
                        "state": state,
                        "expert": expert_idx,
                        "rows": int(len(group)),
                        "mean_weight": float(group[f"expert_{expert_idx}_weight"].mean()),
                        "hard_count": int((group["hard_expert"] == expert_idx).sum()),
                        "hard_fraction_within_state": float((group["hard_expert"] == expert_idx).mean()),
                    }
                )

    overall = pd.DataFrame(overall_rows)
    by_state = pd.DataFrame(state_rows)
    overall.to_csv(outdir / "gate_usage_by_split.csv", index=False)
    by_state.to_csv(outdir / "gate_usage_by_state.csv", index=False)
    print(f"Wrote {outdir}")
    print(overall.to_string(index=False))


@torch.no_grad()
def _predict_gate_weights(
    model: torch.nn.Module,
    x: np.ndarray,
    batch_size: int,
    device: torch.device,
) -> np.ndarray:
    loader = DataLoader(TensorDataset(torch.from_numpy(x).float()), batch_size=batch_size, shuffle=False)
    chunks = []
    for (batch_x,) in loader:
        chunks.append(model.gate_weights(batch_x.to(device)).detach().cpu().numpy())
    return np.concatenate(chunks, axis=0)


def _select_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(name)


if __name__ == "__main__":
    main()

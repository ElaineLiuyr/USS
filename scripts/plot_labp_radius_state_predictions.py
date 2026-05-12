"""Plot Fig4-style radius-binned latent population predictions."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
TARGET_RE = re.compile(r"bin(?P<bin>\d+)_(?P<state>s\d_.+)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", default="data/virtual_worlds/labp_closure_v1_radius")
    parser.add_argument("--results-dir", default="results/labp/labp_closure_v1_radius")
    parser.add_argument("--output", default="figures/draft/Fig4_radius_binned_latent_population_v1.png")
    args = parser.parse_args()

    dataset_dir = ROOT / args.dataset_dir
    results_dir = ROOT / args.results_dir
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)

    transforms = json.loads((dataset_dir / "transforms.json").read_text(encoding="utf-8"))
    predictions = pd.read_csv(results_dir / "predictions_test.csv")
    metadata = pd.read_csv(dataset_dir / "test_metadata.csv")
    frame = predictions.merge(metadata, on="world_id", how="left", suffixes=("", "_meta"))

    target_info = _parse_targets(transforms["radius_state_targets"])
    state_order = transforms["state_targets"]
    radius_bins = transforms["radius_bins"]
    selected = _select_conditions(frame)

    rows = []
    fig, axes = plt.subplots(2, len(selected), figsize=(4.0 * len(selected), 6.2), constrained_layout=True)
    if len(selected) == 1:
        axes = np.asarray(axes).reshape(2, 1)
    vmin, vmax = -5.0, -0.2
    for col, condition in enumerate(selected):
        mask = (
            (frame["frequency_Hz"] == condition["frequency_Hz"])
            & (frame["pressure_Pa"] == condition["pressure_Pa"])
        )
        group = frame[mask]
        for row_idx, kind in enumerate(["true", "pred"]):
            matrix = _aggregate_matrix(group, target_info, state_order, len(radius_bins), kind)
            rows.extend(_summary_rows(condition, kind, matrix, state_order, radius_bins))
            image = np.log10(matrix + 1.0e-5)
            ax = axes[row_idx, col]
            im = ax.imshow(image, aspect="auto", vmin=vmin, vmax=vmax, cmap="viridis")
            ax.set_title(
                f"{kind}: {condition['frequency_Hz']/1000:.0f} kHz, "
                f"{condition['pressure_Pa']/1000:.0f} kPa\nn={len(group)}"
            )
            ax.set_yticks(np.arange(len(state_order)))
            ax.set_yticklabels([s.split("_", 1)[0] for s in state_order])
            centers_um = np.asarray([b["radius_center_m"] for b in radius_bins]) * 1.0e6
            tick_idx = np.linspace(0, len(centers_um) - 1, 4, dtype=int)
            ax.set_xticks(tick_idx)
            ax.set_xticklabels([f"{centers_um[i]:.2g}" for i in tick_idx])
            ax.set_xlabel("R0 (um)")
            if col == 0:
                ax.set_ylabel("state")
    fig.colorbar(im, ax=axes.ravel().tolist(), label="log10 population fraction")
    fig.suptitle("Radius-binned latent active bubble population: held-out virtual worlds")
    fig.savefig(output, dpi=180)
    plt.close(fig)

    summary = pd.DataFrame(rows)
    summary_path = results_dir / "radius_state_condition_summary.csv"
    summary.to_csv(summary_path, index=False)
    print(f"Wrote {output}")
    print(f"Wrote {summary_path}")
    print(summary.head().to_string(index=False))


def _parse_targets(targets: list[str]) -> list[dict]:
    info = []
    for idx, target in enumerate(targets):
        match = TARGET_RE.fullmatch(target)
        if not match:
            raise ValueError(f"Unexpected radius-state target name: {target}")
        info.append({"index": idx, "target": target, "bin": int(match.group("bin")), "state": match.group("state")})
    return info


def _select_conditions(frame: pd.DataFrame) -> list[dict]:
    candidates = [
        (20_000.0, 120_000.0),
        (20_000.0, 800_000.0),
        (500_000.0, 120_000.0),
        (500_000.0, 800_000.0),
        (2_000_000.0, 800_000.0),
    ]
    selected = []
    for frequency, pressure in candidates:
        count = int(((frame["frequency_Hz"] == frequency) & (frame["pressure_Pa"] == pressure)).sum())
        if count > 0:
            selected.append({"frequency_Hz": frequency, "pressure_Pa": pressure, "rows": count})
        if len(selected) >= 4:
            return selected
    counts = (
        frame.groupby(["frequency_Hz", "pressure_Pa"])
        .size()
        .reset_index(name="rows")
        .sort_values("rows", ascending=False)
        .head(4)
    )
    return counts.to_dict("records")


def _aggregate_matrix(
    group: pd.DataFrame,
    target_info: list[dict],
    state_order: list[str],
    bin_count: int,
    kind: str,
) -> np.ndarray:
    matrix = np.zeros((len(state_order), bin_count), dtype=float)
    if group.empty:
        return matrix
    state_index = {state: idx for idx, state in enumerate(state_order)}
    for info in target_info:
        col = f"{info['target']}_{kind}_fraction"
        if col not in group:
            continue
        matrix[state_index[info["state"]], info["bin"]] = float(group[col].mean())
    total = matrix.sum()
    return matrix / total if total > 0.0 else matrix


def _summary_rows(
    condition: dict,
    kind: str,
    matrix: np.ndarray,
    state_order: list[str],
    radius_bins: list[dict],
) -> list[dict]:
    rows = []
    for state_idx, state in enumerate(state_order):
        for bin_idx, bin_info in enumerate(radius_bins):
            rows.append(
                {
                    "kind": kind,
                    "frequency_Hz": condition["frequency_Hz"],
                    "pressure_Pa": condition["pressure_Pa"],
                    "state": state,
                    "radius_bin": bin_idx,
                    "radius_center_um": float(bin_info["radius_center_m"]) * 1.0e6,
                    "mean_population_fraction": float(matrix[state_idx, bin_idx]),
                }
            )
    return rows


if __name__ == "__main__":
    main()

"""Generate a small R0-Pa phase-map pilot for low-fidelity single-bubble features."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models import STATE_NAMES, append_state_priors
from src.single_bubble import FluidProperties, GasProperties, KMState, simulate_keller_miksis


STATE_TO_INDEX = {state: idx for idx, state in enumerate(STATE_NAMES)}
STATE_COLORS = ["#6c757d", "#1f9e89", "#e6ab02", "#386cb0", "#d95f02"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--frequency-Hz", type=float, default=500_000.0)
    parser.add_argument("--r0-points", type=int, default=14)
    parser.add_argument("--pressure-points", type=int, default=14)
    parser.add_argument("--r0-min-um", type=float, default=0.2)
    parser.add_argument("--r0-max-um", type=float, default=30.0)
    parser.add_argument("--pressure-min-MPa", type=float, default=0.05)
    parser.add_argument("--pressure-max-MPa", type=float, default=0.8)
    parser.add_argument("--cycles", type=int, default=8)
    parser.add_argument("--points-per-cycle", type=int, default=120)
    parser.add_argument("--output", default="data/single_bubble/phase_map_pilot_500kHz.csv")
    parser.add_argument("--figure", default="figures/draft/Fig2_Fig3_phase_map_pilot_500kHz.png")
    args = parser.parse_args()

    r0_values = np.geomspace(args.r0_min_um, args.r0_max_um, args.r0_points) * 1e-6
    pressure_values = np.linspace(args.pressure_min_MPa, args.pressure_max_MPa, args.pressure_points) * 1e6
    gas = GasProperties()
    fluid = FluidProperties()

    rows: list[dict[str, object]] = []
    total = len(r0_values) * len(pressure_values)
    count = 0
    for R0_m in r0_values:
        for pressure_Pa in pressure_values:
            count += 1
            state = KMState(
                R0_m=float(R0_m),
                pressure_amplitude_Pa=float(pressure_Pa),
                frequency_Hz=args.frequency_Hz,
                cycles=args.cycles,
                points_per_cycle=args.points_per_cycle,
                cycles_to_analyze=min(4, args.cycles),
            )
            result = simulate_keller_miksis(state, fluid=fluid, gas=gas)
            rows.append(
                {
                    "frequency_Hz": args.frequency_Hz,
                    "R0_m": R0_m,
                    "pressure_amplitude_Pa": pressure_Pa,
                    "failure_flag": result.failure_flag,
                    "failure_reason": result.failure_reason,
                    **result.features,
                }
            )
            if count % 50 == 0:
                print(f"simulated {count}/{total}")

    output = append_state_priors(pd.DataFrame(rows))
    output_path = ROOT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False)

    figure_path = ROOT / args.figure
    figure_path.parent.mkdir(parents=True, exist_ok=True)
    _plot_phase_map(output, args.frequency_Hz, figure_path)

    print(f"Wrote {output_path}")
    print(f"Wrote {figure_path}")
    print(f"rows={len(output)} failures={int(output['failure'].sum())}")


def _plot_phase_map(df: pd.DataFrame, frequency_Hz: float, path: Path) -> None:
    x = sorted(df["R0_m"].unique())
    y = sorted(df["pressure_amplitude_Pa"].unique())
    shape = (len(y), len(x))

    grids = {
        "Tmax (K)": _grid(df, x, y, "Tmax_K", shape),
        "log10 OH proxy": np.log10(np.maximum(_grid(df, x, y, "Phi_OH_low", shape), 1e-300)),
        "log10 H2O2 proxy": np.log10(np.maximum(_grid(df, x, y, "Phi_H2O2_low", shape), 1e-300)),
        "log10 SL proxy": np.log10(np.maximum(_grid(df, x, y, "Phi_SL_low", shape), 1e-300)),
    }
    state_grid = _state_grid(df, x, y, shape)

    fig, axes = plt.subplots(2, 3, figsize=(12.5, 7.6), constrained_layout=True)
    extent = [min(x) * 1e6, max(x) * 1e6, min(y) / 1e6, max(y) / 1e6]
    for ax, (title, values) in zip(axes.flat[:4], grids.items()):
        image = ax.imshow(values, origin="lower", aspect="auto", extent=extent)
        ax.set_xscale("log")
        ax.set_title(title)
        ax.set_xlabel("R0 (um)")
        ax.set_ylabel("Pa (MPa)")
        fig.colorbar(image, ax=ax, shrink=0.82)

    ax = axes.flat[4]
    cmap = plt.matplotlib.colors.ListedColormap(STATE_COLORS)
    image = ax.imshow(state_grid, origin="lower", aspect="auto", extent=extent, vmin=0, vmax=4, cmap=cmap)
    ax.set_xscale("log")
    ax.set_title("dominant pi_phys state")
    ax.set_xlabel("R0 (um)")
    ax.set_ylabel("Pa (MPa)")
    cbar = fig.colorbar(image, ax=ax, shrink=0.82, ticks=range(5))
    cbar.ax.set_yticklabels([name.replace("_", " ") for name in STATE_NAMES])

    ax = axes.flat[5]
    counts = df["pi_phys_dominant_state"].value_counts().reindex(STATE_NAMES, fill_value=0)
    ax.bar(range(len(STATE_NAMES)), counts.values, color=STATE_COLORS)
    ax.set_xticks(range(len(STATE_NAMES)))
    ax.set_xticklabels([name.replace("_", "\n") for name in STATE_NAMES], fontsize=7)
    ax.set_ylabel("count")
    ax.set_title("state counts")
    ax.grid(True, axis="y", alpha=0.2)

    fig.suptitle(f"Low-fidelity phase-map pilot at {frequency_Hz/1e3:.0f} kHz", fontsize=14)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _grid(
    df: pd.DataFrame,
    x_values: list[float],
    y_values: list[float],
    key: str,
    shape: tuple[int, int],
) -> np.ndarray:
    grid = np.full(shape, np.nan)
    x_index = {value: idx for idx, value in enumerate(x_values)}
    y_index = {value: idx for idx, value in enumerate(y_values)}
    for row in df.itertuples(index=False):
        grid[y_index[row.pressure_amplitude_Pa], x_index[row.R0_m]] = getattr(row, key)
    return grid


def _state_grid(
    df: pd.DataFrame,
    x_values: list[float],
    y_values: list[float],
    shape: tuple[int, int],
) -> np.ndarray:
    grid = np.full(shape, np.nan)
    x_index = {value: idx for idx, value in enumerate(x_values)}
    y_index = {value: idx for idx, value in enumerate(y_values)}
    for row in df.itertuples(index=False):
        grid[y_index[row.pressure_amplitude_Pa], x_index[row.R0_m]] = STATE_TO_INDEX[
            row.pi_phys_dominant_state
        ]
    return grid


if __name__ == "__main__":
    main()

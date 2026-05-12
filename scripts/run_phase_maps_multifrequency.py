"""Generate multi-frequency R0-Pa low-fidelity phase maps."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models import STATE_NAMES, append_state_priors
from src.single_bubble import FluidProperties, GasProperties, KMState, simulate_keller_miksis


STATE_TO_INDEX = {state: idx for idx, state in enumerate(STATE_NAMES)}
STATE_COLORS = ["#6c757d", "#1f9e89", "#e6ab02", "#386cb0", "#d95f02"]
FEATURES = (
    ("Tmax_K", "Tmax (K)", False),
    ("Phi_OH_low", "log10 OH proxy", True),
    ("Phi_H2O2_low", "log10 H2O2 proxy", True),
    ("Phi_SL_low", "log10 SL proxy", True),
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--frequencies-Hz",
        default="20000,100000,500000,1000000,2000000",
        help="Comma-separated frequencies in Hz.",
    )
    parser.add_argument("--r0-points", type=int, default=10)
    parser.add_argument("--pressure-points", type=int, default=10)
    parser.add_argument("--r0-min-um", type=float, default=0.2)
    parser.add_argument("--r0-max-um", type=float, default=30.0)
    parser.add_argument("--pressure-min-MPa", type=float, default=0.05)
    parser.add_argument("--pressure-max-MPa", type=float, default=0.8)
    parser.add_argument("--cycles", type=int, default=6)
    parser.add_argument("--points-per-cycle", type=int, default=90)
    parser.add_argument("--output", default="data/single_bubble/phase_maps_multifrequency.csv")
    parser.add_argument(
        "--state-summary",
        default="results/states/phase_maps_multifrequency_state_counts.csv",
    )
    parser.add_argument(
        "--features-figure",
        default="figures/draft/Fig2_phase_maps_multifrequency_features.png",
    )
    parser.add_argument(
        "--states-figure",
        default="figures/draft/Fig3_state_partition_multifrequency.png",
    )
    args = parser.parse_args()

    frequencies = [float(item.strip()) for item in args.frequencies_Hz.split(",") if item.strip()]
    r0_values = np.geomspace(args.r0_min_um, args.r0_max_um, args.r0_points) * 1e-6
    pressure_values = np.linspace(args.pressure_min_MPa, args.pressure_max_MPa, args.pressure_points) * 1e6

    output = _simulate_maps(
        frequencies=frequencies,
        r0_values=r0_values,
        pressure_values=pressure_values,
        cycles=args.cycles,
        points_per_cycle=args.points_per_cycle,
    )

    output_path = ROOT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False)

    summary = _state_count_summary(output)
    summary_path = ROOT / args.state_summary
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(summary_path, index=False)

    features_figure_path = ROOT / args.features_figure
    states_figure_path = ROOT / args.states_figure
    features_figure_path.parent.mkdir(parents=True, exist_ok=True)
    states_figure_path.parent.mkdir(parents=True, exist_ok=True)
    _plot_feature_maps(output, frequencies, r0_values, pressure_values, features_figure_path)
    _plot_state_maps(output, frequencies, r0_values, pressure_values, summary, states_figure_path)

    print(f"Wrote {output_path}")
    print(f"Wrote {summary_path}")
    print(f"Wrote {features_figure_path}")
    print(f"Wrote {states_figure_path}")
    print(f"rows={len(output)} failures={int(output['failure'].sum())}")
    print(summary.to_string(index=False))


def _simulate_maps(
    frequencies: list[float],
    r0_values: np.ndarray,
    pressure_values: np.ndarray,
    cycles: int,
    points_per_cycle: int,
) -> pd.DataFrame:
    gas = GasProperties()
    fluid = FluidProperties()
    rows: list[dict[str, object]] = []
    total = len(frequencies) * len(r0_values) * len(pressure_values)
    count = 0

    for frequency_Hz in frequencies:
        for R0_m in r0_values:
            for pressure_Pa in pressure_values:
                count += 1
                state = KMState(
                    R0_m=float(R0_m),
                    pressure_amplitude_Pa=float(pressure_Pa),
                    frequency_Hz=float(frequency_Hz),
                    cycles=cycles,
                    points_per_cycle=points_per_cycle,
                    cycles_to_analyze=min(4, cycles),
                )
                result = simulate_keller_miksis(state, fluid=fluid, gas=gas)
                rows.append(
                    {
                        "frequency_Hz": frequency_Hz,
                        "R0_m": R0_m,
                        "pressure_amplitude_Pa": pressure_Pa,
                        "failure_flag": result.failure_flag,
                        "failure_reason": result.failure_reason,
                        **result.features,
                    }
                )
                if count % 100 == 0:
                    print(f"simulated {count}/{total}")

    return append_state_priors(pd.DataFrame(rows))


def _state_count_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for frequency_Hz, group in df.groupby("frequency_Hz"):
        counts = group["pi_phys_dominant_state"].value_counts().reindex(STATE_NAMES, fill_value=0)
        for state in STATE_NAMES:
            rows.append(
                {
                    "frequency_Hz": frequency_Hz,
                    "frequency_kHz": frequency_Hz / 1e3,
                    "state": state,
                    "count": int(counts[state]),
                    "fraction": float(counts[state] / len(group)),
                    "median_dominant_probability": float(
                        group.loc[
                            group["pi_phys_dominant_state"] == state,
                            "pi_phys_dominant_probability",
                        ].median()
                    )
                    if counts[state]
                    else 0.0,
                }
            )
    return pd.DataFrame(rows)


def _plot_feature_maps(
    df: pd.DataFrame,
    frequencies: list[float],
    r0_values: np.ndarray,
    pressure_values: np.ndarray,
    path: Path,
) -> None:
    n_rows = len(frequencies)
    n_cols = len(FEATURES)
    fig, axes = plt.subplots(
        n_rows,
        n_cols,
        figsize=(3.7 * n_cols, 2.7 * n_rows),
        constrained_layout=True,
        squeeze=False,
    )
    extent = [
        min(r0_values) * 1e6,
        max(r0_values) * 1e6,
        min(pressure_values) / 1e6,
        max(pressure_values) / 1e6,
    ]

    norms: dict[str, mcolors.Normalize] = {}
    for key, _title, log_scale in FEATURES:
        values = _feature_values(df[key].to_numpy(dtype=float), log_scale=log_scale)
        finite = values[np.isfinite(values)]
        norms[key] = mcolors.Normalize(vmin=float(np.min(finite)), vmax=float(np.max(finite)))

    last_images = {}
    for row_idx, frequency_Hz in enumerate(frequencies):
        subset = df[df["frequency_Hz"] == frequency_Hz]
        for col_idx, (key, title, log_scale) in enumerate(FEATURES):
            ax = axes[row_idx, col_idx]
            grid = _feature_grid(subset, r0_values, pressure_values, key, log_scale)
            image = ax.imshow(grid, origin="lower", aspect="auto", extent=extent, norm=norms[key])
            last_images[col_idx] = image
            ax.set_xscale("log")
            if row_idx == 0:
                ax.set_title(title)
            if col_idx == 0:
                ax.set_ylabel(f"{frequency_Hz/1e3:g} kHz\nPa (MPa)")
            else:
                ax.set_ylabel("Pa (MPa)")
            if row_idx == n_rows - 1:
                ax.set_xlabel("R0 (um)")
            ax.grid(False)

    for col_idx in range(n_cols):
        fig.colorbar(last_images[col_idx], ax=axes[:, col_idx], shrink=0.82)

    fig.suptitle("Multi-frequency low-fidelity single-bubble phase maps", fontsize=14)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _plot_state_maps(
    df: pd.DataFrame,
    frequencies: list[float],
    r0_values: np.ndarray,
    pressure_values: np.ndarray,
    summary: pd.DataFrame,
    path: Path,
) -> None:
    n_freq = len(frequencies)
    fig, axes = plt.subplots(2, 3, figsize=(12.6, 7.6), constrained_layout=True)
    extent = [
        min(r0_values) * 1e6,
        max(r0_values) * 1e6,
        min(pressure_values) / 1e6,
        max(pressure_values) / 1e6,
    ]
    cmap = mcolors.ListedColormap(STATE_COLORS)
    state_axes = axes.flat[:n_freq]
    image = None
    for ax, frequency_Hz in zip(state_axes, frequencies):
        subset = df[df["frequency_Hz"] == frequency_Hz]
        grid = _state_grid(subset, r0_values, pressure_values)
        image = ax.imshow(grid, origin="lower", aspect="auto", extent=extent, vmin=0, vmax=4, cmap=cmap)
        ax.set_xscale("log")
        ax.set_title(f"{frequency_Hz/1e3:g} kHz")
        ax.set_xlabel("R0 (um)")
        ax.set_ylabel("Pa (MPa)")

    ax = axes.flat[-1]
    width = 0.16
    x = np.arange(len(frequencies))
    for idx, state in enumerate(STATE_NAMES):
        state_summary = summary[summary["state"] == state].set_index("frequency_Hz").reindex(frequencies)
        ax.bar(
            x + (idx - 2) * width,
            state_summary["fraction"].to_numpy(),
            width=width,
            label=state.replace("_", " "),
            color=STATE_COLORS[idx],
        )
    ax.set_xticks(x)
    ax.set_xticklabels([f"{freq/1e3:g}" for freq in frequencies])
    ax.set_xlabel("frequency (kHz)")
    ax.set_ylabel("dominant-state fraction")
    ax.set_ylim(0.0, 1.0)
    ax.set_title("state fractions")
    ax.grid(True, axis="y", alpha=0.2)
    ax.legend(fontsize=7, frameon=False, loc="upper right")

    if image is not None:
        cbar = fig.colorbar(image, ax=state_axes, shrink=0.84, ticks=range(5))
        cbar.ax.set_yticklabels([name.replace("_", " ") for name in STATE_NAMES])

    fig.suptitle("Physics-defined state partitions across frequency", fontsize=14)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _feature_grid(
    df: pd.DataFrame,
    r0_values: np.ndarray,
    pressure_values: np.ndarray,
    key: str,
    log_scale: bool,
) -> np.ndarray:
    grid = np.full((len(pressure_values), len(r0_values)), np.nan)
    r0_index = {value: idx for idx, value in enumerate(r0_values)}
    pressure_index = {value: idx for idx, value in enumerate(pressure_values)}
    for row in df.itertuples(index=False):
        value = getattr(row, key)
        grid[pressure_index[row.pressure_amplitude_Pa], r0_index[row.R0_m]] = value
    return _feature_values(grid, log_scale=log_scale)


def _feature_values(values: np.ndarray, log_scale: bool) -> np.ndarray:
    if log_scale:
        return np.log10(np.maximum(values, 1e-300))
    return values


def _state_grid(df: pd.DataFrame, r0_values: np.ndarray, pressure_values: np.ndarray) -> np.ndarray:
    grid = np.full((len(pressure_values), len(r0_values)), np.nan)
    r0_index = {value: idx for idx, value in enumerate(r0_values)}
    pressure_index = {value: idx for idx, value in enumerate(pressure_values)}
    for row in df.itertuples(index=False):
        grid[pressure_index[row.pressure_amplitude_Pa], r0_index[row.R0_m]] = STATE_TO_INDEX[
            row.pi_phys_dominant_state
        ]
    return grid


if __name__ == "__main__":
    main()

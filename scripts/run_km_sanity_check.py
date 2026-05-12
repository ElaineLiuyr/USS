"""Run a small Keller-Miksis sanity check in the SNN conda environment."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.single_bubble import FluidProperties, GasProperties, KMState, simulate_keller_miksis

RESULT_DIR = ROOT / "results" / "single_bubble"
FIGURE_DIR = ROOT / "figures" / "draft"


def main() -> None:
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    fluid = FluidProperties()
    gas = GasProperties()
    cases = [
        KMState(R0_m=2.0e-6, pressure_amplitude_Pa=80_000.0, frequency_Hz=355_000.0),
        KMState(R0_m=4.0e-6, pressure_amplitude_Pa=150_000.0, frequency_Hz=355_000.0),
        KMState(R0_m=8.0e-6, pressure_amplitude_Pa=250_000.0, frequency_Hz=200_000.0),
    ]

    rows = []
    fig, axes = plt.subplots(len(cases), 1, figsize=(7.0, 7.5), sharex=False)
    for idx, (ax, state) in enumerate(zip(axes, cases), start=1):
        result = simulate_keller_miksis(state, fluid=fluid, gas=gas)
        label = f"case_{idx}"
        rows.append(
            {
                "case": label,
                "R0_m": state.R0_m,
                "pressure_amplitude_Pa": state.pressure_amplitude_Pa,
                "frequency_Hz": state.frequency_Hz,
                "failure_flag": result.failure_flag,
                "failure_reason": result.failure_reason,
                **result.features,
            }
        )
        ax.plot(result.t_s * 1e6, result.R_m / state.R0_m, lw=1.1)
        ax.set_ylabel("R/R0")
        ax.set_title(
            f"{label}: R0={state.R0_m*1e6:.1f} um, "
            f"Pa={state.pressure_amplitude_Pa/1e3:.0f} kPa, "
            f"f={state.frequency_Hz/1e3:.0f} kHz"
        )
        ax.grid(True, alpha=0.25)

    axes[-1].set_xlabel("time (us)")
    fig.tight_layout()
    fig_path = FIGURE_DIR / "km_sanity_radius_traces.png"
    fig.savefig(fig_path, dpi=180)
    plt.close(fig)

    csv_path = RESULT_DIR / "sanity_check_summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    md_path = RESULT_DIR / "sanity_check.md"
    with md_path.open("w", encoding="utf-8") as f:
        f.write("# Keller-Miksis Sanity Check\n\n")
        f.write("This run verifies that the baseline solver produces finite radius traces and summary features.\n\n")
        f.write(f"Figure: `{fig_path.relative_to(ROOT)}`\n\n")
        f.write(f"Summary CSV: `{csv_path.relative_to(ROOT)}`\n\n")
        f.write("| case | failure | Rmax/R0 | Rmin/R0 | Tmax K | max wall velocity m/s | E_abs proxy J |\n")
        f.write("|---|---:|---:|---:|---:|---:|---:|\n")
        for row in rows:
            f.write(
                f"| {row['case']} | {row['failure_flag']} | "
                f"{row['Rmax_over_R0']:.4g} | {row['Rmin_over_R0']:.4g} | "
                f"{row['Tmax_K']:.4g} | {row['max_wall_velocity_m_s']:.4g} | "
                f"{row['E_abs_proxy_J']:.4e} |\n"
            )

    print(f"Wrote {csv_path}")
    print(f"Wrote {md_path}")
    print(f"Wrote {fig_path}")


if __name__ == "__main__":
    main()

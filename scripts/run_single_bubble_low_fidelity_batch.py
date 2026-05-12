"""Run Keller-Miksis + low-fidelity chemistry over a sampling grid."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.single_bubble import FluidProperties, GasProperties, KMState, simulate_keller_miksis


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/single_bubble/sampling_preview.csv")
    parser.add_argument("--output", default="data/single_bubble/low_fidelity_preview.csv")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--cycles", type=int, default=20)
    parser.add_argument("--points-per-cycle", type=int, default=300)
    parser.add_argument("--cycles-to-analyze", type=int, default=5)
    args = parser.parse_args()

    input_path = ROOT / args.input
    output_path = ROOT / args.output
    grid = pd.read_csv(input_path)
    if args.limit is not None:
        grid = grid.head(args.limit)

    rows: list[dict[str, object]] = []
    gas = GasProperties(name="air")

    for idx, row in grid.iterrows():
        state = KMState(
            R0_m=float(row["R0_m"]),
            pressure_amplitude_Pa=float(row["pressure_amplitude_Pa"]),
            frequency_Hz=float(row["frequency_Hz"]),
            cycles=args.cycles,
            points_per_cycle=args.points_per_cycle,
            cycles_to_analyze=args.cycles_to_analyze,
        )
        fluid = FluidProperties(
            viscosity_Pa_s=float(row["viscosity_Pa_s"]),
            surface_tension_N_m=float(row["surface_tension_N_m"]),
            temperature_K=float(row["temperature_K"]),
        )
        result = simulate_keller_miksis(state=state, fluid=fluid, gas=gas)
        rows.append(
            {
                **row.to_dict(),
                "failure_flag": result.failure_flag,
                "failure_reason": result.failure_reason,
                "solver_message": result.solver_message,
                **result.features,
            }
        )
        if (idx + 1) % 25 == 0:
            print(f"simulated {idx + 1}/{len(grid)}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    failure_count = sum(1 for row in rows if row["failure_flag"])
    print(f"Wrote {output_path}")
    print(f"rows={len(rows)} failures={failure_count}")


if __name__ == "__main__":
    main()

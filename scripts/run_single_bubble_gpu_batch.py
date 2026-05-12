"""Generate low-fidelity single-bubble features with a GPU batched KM solver."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models import append_state_priors
from src.single_bubble import (
    FluidProperties,
    GasProperties,
    KMState,
    TorchKMConfig,
    simulate_keller_miksis,
    simulate_km_batch_torch,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/single_bubble/sampling_preview.csv")
    parser.add_argument("--output", default="data/single_bubble/low_fidelity_gpu_preview.csv")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--chunk-size", type=int, default=4096)
    parser.add_argument("--cycles", type=int, default=8)
    parser.add_argument("--points-per-cycle", type=int, default=120)
    parser.add_argument("--cycles-to-analyze", type=int, default=4)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--dtype", choices=["float64", "float32"], default="float64")
    parser.add_argument("--append-states", action="store_true")
    parser.add_argument(
        "--cpu-fallback-failures",
        action="store_true",
        help="Re-run GPU-failed rows with the SciPy adaptive CPU solver and replace their features.",
    )
    args = parser.parse_args()

    input_path = ROOT / args.input
    output_path = ROOT / args.output
    grid = pd.read_csv(input_path)
    if args.limit is not None:
        grid = grid.head(args.limit)

    config = TorchKMConfig(
        cycles=args.cycles,
        points_per_cycle=args.points_per_cycle,
        cycles_to_analyze=args.cycles_to_analyze,
        device=args.device,
        dtype=args.dtype,
    )

    start = time.perf_counter()
    chunks = []
    for offset in range(0, len(grid), args.chunk_size):
        chunk = grid.iloc[offset : offset + args.chunk_size].copy()
        result = simulate_km_batch_torch(chunk, config=config)
        result["solver_backend"] = "torch_fixed_rk4"
        if args.cpu_fallback_failures:
            result = _cpu_fallback_failures(result, args)
        chunks.append(result)
        print(f"simulated {min(offset + args.chunk_size, len(grid))}/{len(grid)}")

    output = pd.concat(chunks, ignore_index=True)
    if args.append_states:
        output = append_state_priors(output)

    elapsed_s = time.perf_counter() - start
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False)

    print(f"Wrote {output_path}")
    print(f"rows={len(output)} failures={int(output['failure_flag'].sum())} elapsed_s={elapsed_s:.3f}")
    if "solver_backend" in output:
        print(output["solver_backend"].value_counts().to_string())


def _cpu_fallback_failures(result: pd.DataFrame, args: argparse.Namespace) -> pd.DataFrame:
    failed_indices = result.index[result["failure_flag"].astype(bool)].tolist()
    if not failed_indices:
        return result

    gas = GasProperties()
    for idx in failed_indices:
        row = result.loc[idx]
        state = KMState(
            R0_m=float(row["R0_m"]),
            pressure_amplitude_Pa=float(row["pressure_amplitude_Pa"]),
            frequency_Hz=float(row["frequency_Hz"]),
            cycles=args.cycles,
            points_per_cycle=args.points_per_cycle,
            cycles_to_analyze=args.cycles_to_analyze,
        )
        fluid = FluidProperties(
            viscosity_Pa_s=float(row.get("viscosity_Pa_s", 1.0e-3)),
            surface_tension_N_m=float(row.get("surface_tension_N_m", 0.072)),
            temperature_K=float(row.get("temperature_K", 293.15)),
        )
        cpu_result = simulate_keller_miksis(state=state, fluid=fluid, gas=gas)
        result.at[idx, "failure_flag"] = cpu_result.failure_flag
        result.at[idx, "failure_reason"] = cpu_result.failure_reason
        result.at[idx, "solver_message"] = cpu_result.solver_message
        for key, value in cpu_result.features.items():
            result.at[idx, key] = value
        result.at[idx, "solver_backend"] = "scipy_fallback"
    return result


if __name__ == "__main__":
    main()

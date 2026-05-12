"""Benchmark CPU and GPU single-bubble dataset-generation backends."""

from __future__ import annotations

import argparse
import concurrent.futures
import multiprocessing as mp
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.single_bubble import (
    FluidProperties,
    GasProperties,
    KMState,
    TorchKMConfig,
    simulate_keller_miksis,
    simulate_km_batch_torch,
)


def cpu_row_worker(payload: tuple[int, dict, int, int, int]) -> dict:
    idx, row, cycles, points_per_cycle, cycles_to_analyze = payload
    state = KMState(
        R0_m=float(row["R0_m"]),
        pressure_amplitude_Pa=float(row["pressure_amplitude_Pa"]),
        frequency_Hz=float(row["frequency_Hz"]),
        cycles=cycles,
        points_per_cycle=points_per_cycle,
        cycles_to_analyze=cycles_to_analyze,
    )
    fluid = FluidProperties(
        viscosity_Pa_s=float(row.get("viscosity_Pa_s", 1.0e-3)),
        surface_tension_N_m=float(row.get("surface_tension_N_m", 0.072)),
        temperature_K=float(row.get("temperature_K", 293.15)),
    )
    result = simulate_keller_miksis(state=state, fluid=fluid, gas=GasProperties())
    return {
        "row_index": idx,
        "failure_flag": result.failure_flag,
        "failure_reason": result.failure_reason,
        **result.features,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/single_bubble/sampling_preview.csv")
    parser.add_argument("--limit", type=int, default=64)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--cycles", type=int, default=6)
    parser.add_argument("--points-per-cycle", type=int, default=90)
    parser.add_argument("--cycles-to-analyze", type=int, default=4)
    parser.add_argument("--output", default="results/benchmarks/generation_backend_benchmark.csv")
    args = parser.parse_args()

    grid = pd.read_csv(ROOT / args.input).head(args.limit).reset_index(drop=True)
    records = []

    records.append(_benchmark_cpu_sequential(grid, args))
    records.append(_benchmark_cpu_parallel(grid, args, workers=args.workers))
    records.append(_benchmark_gpu_fixed(grid, args))
    records.append(_benchmark_gpu_hybrid_parallel_fallback(grid, args, workers=args.workers))

    output = pd.DataFrame(records)
    output_path = ROOT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False)
    print(output.to_string(index=False))
    print(f"Wrote {output_path}")


def _benchmark_cpu_sequential(grid: pd.DataFrame, args: argparse.Namespace) -> dict:
    start = time.perf_counter()
    rows = [
        cpu_row_worker(
            (
                idx,
                row.to_dict(),
                args.cycles,
                args.points_per_cycle,
                args.cycles_to_analyze,
            )
        )
        for idx, row in grid.iterrows()
    ]
    elapsed = time.perf_counter() - start
    return _record(
        backend="cpu_scipy_sequential",
        elapsed_s=elapsed,
        rows=len(grid),
        failures=sum(row["failure_flag"] for row in rows),
        workers=1,
        gpu_failed_rows=0,
        cpu_fallback_rows=0,
        args=args,
    )


def _benchmark_cpu_parallel(grid: pd.DataFrame, args: argparse.Namespace, workers: int) -> dict:
    payloads = [
        (
            idx,
            row.to_dict(),
            args.cycles,
            args.points_per_cycle,
            args.cycles_to_analyze,
        )
        for idx, row in grid.iterrows()
    ]
    start = time.perf_counter()
    with concurrent.futures.ProcessPoolExecutor(
        max_workers=workers,
        mp_context=mp.get_context("spawn"),
    ) as executor:
        rows = list(executor.map(cpu_row_worker, payloads))
    elapsed = time.perf_counter() - start
    return _record(
        backend=f"cpu_scipy_parallel_{workers}w",
        elapsed_s=elapsed,
        rows=len(grid),
        failures=sum(row["failure_flag"] for row in rows),
        workers=workers,
        gpu_failed_rows=0,
        cpu_fallback_rows=0,
        args=args,
    )


def _benchmark_gpu_fixed(grid: pd.DataFrame, args: argparse.Namespace) -> dict:
    config = TorchKMConfig(
        cycles=args.cycles,
        points_per_cycle=args.points_per_cycle,
        cycles_to_analyze=args.cycles_to_analyze,
        device="cuda",
        dtype="float64",
    )
    start = time.perf_counter()
    result = simulate_km_batch_torch(grid, config=config)
    elapsed = time.perf_counter() - start
    failures = int(result["failure_flag"].sum())
    return _record(
        backend="gpu_torch_fixed_rk4",
        elapsed_s=elapsed,
        rows=len(grid),
        failures=failures,
        workers=0,
        gpu_failed_rows=failures,
        cpu_fallback_rows=0,
        args=args,
    )


def _benchmark_gpu_hybrid_parallel_fallback(
    grid: pd.DataFrame,
    args: argparse.Namespace,
    workers: int,
) -> dict:
    config = TorchKMConfig(
        cycles=args.cycles,
        points_per_cycle=args.points_per_cycle,
        cycles_to_analyze=args.cycles_to_analyze,
        device="cuda",
        dtype="float64",
    )
    start = time.perf_counter()
    gpu_result = simulate_km_batch_torch(grid, config=config)
    failed_indices = gpu_result.index[gpu_result["failure_flag"].astype(bool)].tolist()
    if failed_indices:
        fallback_grid = grid.loc[failed_indices].reset_index(drop=False)
        payloads = [
            (
                int(row["index"]),
                row.drop(labels=["index"]).to_dict(),
                args.cycles,
                args.points_per_cycle,
                args.cycles_to_analyze,
            )
            for _, row in fallback_grid.iterrows()
        ]
        with concurrent.futures.ProcessPoolExecutor(
            max_workers=workers,
            mp_context=mp.get_context("spawn"),
        ) as executor:
            fallback_rows = list(executor.map(cpu_row_worker, payloads))
        fallback_failures = sum(row["failure_flag"] for row in fallback_rows)
    else:
        fallback_failures = 0
    elapsed = time.perf_counter() - start
    return _record(
        backend=f"gpu_fixed_plus_cpu_fallback_{workers}w",
        elapsed_s=elapsed,
        rows=len(grid),
        failures=fallback_failures,
        workers=workers,
        gpu_failed_rows=len(failed_indices),
        cpu_fallback_rows=len(failed_indices),
        args=args,
    )


def _record(
    backend: str,
    elapsed_s: float,
    rows: int,
    failures: int,
    workers: int,
    gpu_failed_rows: int,
    cpu_fallback_rows: int,
    args: argparse.Namespace,
) -> dict:
    return {
        "backend": backend,
        "rows": rows,
        "elapsed_s": elapsed_s,
        "rows_per_s": rows / elapsed_s if elapsed_s > 0 else float("inf"),
        "failures": int(failures),
        "workers": workers,
        "gpu_failed_rows": int(gpu_failed_rows),
        "cpu_fallback_rows": int(cpu_fallback_rows),
        "cycles": args.cycles,
        "points_per_cycle": args.points_per_cycle,
        "cycles_to_analyze": args.cycles_to_analyze,
    }


if __name__ == "__main__":
    main()

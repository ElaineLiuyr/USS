# 2026-05-11 Backend Speed Benchmark

## What Was Done

Benchmarked current dataset-generation backends:

* CPU SciPy sequential.
* CPU SciPy parallel with 12 workers.
* CPU SciPy parallel with 24 workers.
* GPU PyTorch fixed-step RK4.
* GPU fixed-step plus CPU fallback.

Benchmark script:

* `scripts/benchmark_generation_backends.py`

## Hardware

* CPU: Intel Xeon w5-3423, 12 physical cores / 24 logical threads.
* GPU: NVIDIA RTX 5880 Ada Generation.
* Environment: `SNN`, PyTorch `2.5.1+cu124`.

## Results

Broad 64-row preview, cycles = 6, points per cycle = 90:

* CPU sequential: 34.63 s, 1.85 rows/s.
* CPU parallel, 12 workers: 10.23 s, 6.26 rows/s.
* CPU parallel, 24 workers: 11.34 s, 5.64 rows/s.
* GPU fixed-step: 1.46 s, 43.78 rows/s, but 57/64 GPU terminations.
* GPU fixed-step + CPU fallback, 12 workers: 10.95 s, 5.84 rows/s.
* GPU fixed-step + CPU fallback, 24 workers: 12.20 s, 5.25 rows/s.

GPU-safe 32-row subset, cycles = 8, points per cycle = 120:

* CPU sequential: 6.50 s, 4.92 rows/s.
* CPU parallel, 12 workers: 3.55 s, 9.01 rows/s.
* GPU fixed-step: 2.09 s, 15.28 rows/s, 0 GPU terminations.
* GPU fixed-step + CPU fallback: 1.82 s, 17.58 rows/s, 0 fallback rows.

## Interpretation

For the current broad parameter distribution, CPU parallel with 12 workers is the most reliable baseline. Pure GPU fixed-step is about 7 times faster than 12-worker CPU parallel, but most broad-range rows terminate and need fallback, so the hybrid wall time becomes similar to CPU parallel.

For GPU-safe rows, GPU fixed-step is about 1.7-2.0 times faster than 12-worker CPU parallel and about 3.1 times faster than CPU sequential.

Using 24 CPU workers is slower than 12 workers in this benchmark, likely because process-spawn and memory/cache overhead dominate for this sample size.

## Recommendation

Use a hybrid strategy:

* CPU SciPy parallel with 12 workers as the reliable default.
* GPU fixed-step only for a pre-screened GPU-safe stratum.
* CPU fallback for GPU terminations.
* Keep `solver_backend` and failure fields in every generated dataset.

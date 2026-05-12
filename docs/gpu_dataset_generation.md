# GPU Dataset Generation

## Current Hardware and Environment

The workstation has one available CUDA GPU:

* NVIDIA RTX 5880 Ada Generation
* CUDA driver/runtime reported by PyTorch: CUDA 12.4
* `SNN` environment: PyTorch `2.5.1+cu124`

## Important Constraint

The existing reference solver `src/single_bubble/km_solver.py` uses SciPy `solve_ivp`. This is an adaptive CPU ODE solver and cannot be accelerated by simply enabling CUDA.

GPU generation therefore uses a separate implementation:

* `src/single_bubble/km_torch.py`
* `scripts/run_single_bubble_gpu_batch.py`

This path uses batched fixed-step RK4 integration in PyTorch. It is suitable for high-throughput screening and preview generation, but it must be validated against the SciPy solver before final dataset generation.

## Recommended Use

Use the GPU path for:

* weak-to-moderate cases where fixed-step integration remains stable;
* large preview maps;
* pre-screening parameter regions;
* eventual surrogate-assisted dataset expansion.

Use the SciPy CPU fallback for:

* violent collapse regions;
* near-threshold event cases;
* high-pressure cases with excessive wall velocity;
* final validation subsets.

The current script supports hybrid generation:

```bash
conda run -n SNN python scripts/run_single_bubble_gpu_batch.py \
  --input data/single_bubble/sampling_preview.csv \
  --output data/single_bubble/low_fidelity_gpu_hybrid_preview16.csv \
  --limit 16 \
  --chunk-size 64 \
  --cycles 6 \
  --points-per-cycle 90 \
  --append-states \
  --cpu-fallback-failures
```

## Current Smoke-Test Results

Pure GPU fixed-step preview:

* input rows: 256
* GPU-accepted rows: 44
* GPU termination/failure rows: 212
* dominant reasons:
  * excessive wall velocity;
  * nonphysical radius.

Hybrid GPU + CPU fallback preview:

* input rows: 16
* final failures after fallback: 0
* backend split:
  * `torch_fixed_rk4`: 1
  * `scipy_fallback`: 15

This means the GPU path works technically, but the current broad sampling range is dominated by violent cases where fixed-step GPU integration terminates. For reliable dataset v1 generation, use the hybrid script and add a GPU-safe sampling stratum rather than expecting the GPU solver to replace adaptive CPU integration everywhere.

## Next Engineering Step

Before generating a large dataset, define `single_bubble_dataset_v1` with separate strata:

1. GPU-safe low/moderate collapse stratum.
2. Boundary/threshold stratum with CPU fallback.
3. High-pressure stress stratum, mostly CPU fallback, retained for failure labels.

This will let the GPU contribute useful throughput without corrupting the physically important violent-collapse cases.

# 2026-05-11 GPU Dataset Generation Probe

## What Was Done

1. Checked GPU availability.
2. Confirmed `SNN` has CUDA-enabled PyTorch.
3. Added a batched fixed-step PyTorch Keller-Miksis solver:
   * `src/single_bubble/km_torch.py`
4. Added a GPU batch generation script:
   * `scripts/run_single_bubble_gpu_batch.py`
5. Added hybrid CPU fallback support for GPU-failed rows.
6. Ran smoke tests on the existing sampling preview.

## Results

Environment:

* GPU: NVIDIA RTX 5880 Ada Generation
* PyTorch: `2.5.1+cu124`
* CUDA available: yes

Pure GPU preview:

* input rows: 256
* final output: `data/single_bubble/low_fidelity_gpu_preview.csv`
* failures: 212
* main failure types: excessive wall velocity and nonphysical radius

Hybrid GPU + CPU fallback preview:

* input rows: 16
* final output: `data/single_bubble/low_fidelity_gpu_hybrid_preview16.csv`
* final failures after fallback: 0
* backend split:
  * `torch_fixed_rk4`: 1
  * `scipy_fallback`: 15

## Interpretation

The GPU path works, but the current broad sampling preview contains many violent-collapse cases where fixed-step RK4 terminates. The adaptive SciPy solver remains more robust for those cases.

The recommended dataset-generation design is therefore hybrid:

* GPU for safe low/moderate-collapse strata.
* CPU fallback for violent, near-threshold or event-terminated strata.
* Explicit `solver_backend` recording in the output.

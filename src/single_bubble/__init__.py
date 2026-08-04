"""Single-bubble dynamics utilities."""

from .km_solver import KMSimulationResult, KMState, simulate_keller_miksis
from .dataset_sampling import build_dataset_v1_samples, summarize_samples
from .thermo import FluidProperties, GasProperties

try:
    from .km_torch import TorchKMConfig, simulate_km_batch_torch
except ModuleNotFoundError as exc:  # pragma: no cover - optional GPU dependency.
    if exc.name != "torch":
        raise
    TorchKMConfig = None
    simulate_km_batch_torch = None

__all__ = [
    "FluidProperties",
    "GasProperties",
    "KMSimulationResult",
    "KMState",
    "TorchKMConfig",
    "build_dataset_v1_samples",
    "summarize_samples",
    "simulate_km_batch_torch",
    "simulate_keller_miksis",
]

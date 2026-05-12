"""Sampling utilities for single-bubble parameter maps."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import qmc


@dataclass(frozen=True)
class SingleBubbleSamplingRanges:
    frequency_Hz: tuple[float, float]
    pressure_Pa: tuple[float, float]
    R0_m: tuple[float, float]
    temperature_K: tuple[float, float]
    viscosity_Pa_s: tuple[float, float]
    surface_tension_N_m: tuple[float, float]
    gas_saturation: tuple[float, float] = (0.2, 1.0)


def latin_hypercube_single_bubble(
    n_samples: int,
    ranges: SingleBubbleSamplingRanges,
    seed: int,
) -> pd.DataFrame:
    """Create a first-pass Latin-hypercube design for single-bubble maps."""

    sampler = qmc.LatinHypercube(d=7, seed=seed)
    unit = sampler.random(n=n_samples)

    frequency = _log_scale(unit[:, 0], ranges.frequency_Hz)
    pressure = _linear_scale(unit[:, 1], ranges.pressure_Pa)
    R0 = _log_scale(unit[:, 2], ranges.R0_m)
    temperature = _linear_scale(unit[:, 3], ranges.temperature_K)
    viscosity = _linear_scale(unit[:, 4], ranges.viscosity_Pa_s)
    surface_tension = _linear_scale(unit[:, 5], ranges.surface_tension_N_m)
    gas_saturation = _linear_scale(unit[:, 6], ranges.gas_saturation)

    return pd.DataFrame(
        {
            "sample_id": np.arange(n_samples, dtype=int),
            "frequency_Hz": frequency,
            "pressure_amplitude_Pa": pressure,
            "R0_m": R0,
            "temperature_K": temperature,
            "viscosity_Pa_s": viscosity,
            "surface_tension_N_m": surface_tension,
            "gas": "air",
            "gas_saturation": gas_saturation,
        }
    )


def _linear_scale(x: np.ndarray, bounds: tuple[float, float]) -> np.ndarray:
    lo, hi = bounds
    return lo + x * (hi - lo)


def _log_scale(x: np.ndarray, bounds: tuple[float, float]) -> np.ndarray:
    lo, hi = bounds
    return np.exp(np.log(lo) + x * (np.log(hi) - np.log(lo)))


"""Stratified sampling for single-bubble dataset generation."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import qmc


@dataclass(frozen=True)
class FluidSamplingRanges:
    temperature_K: tuple[float, float]
    viscosity_Pa_s: tuple[float, float]
    surface_tension_N_m: tuple[float, float]
    gas_saturation: tuple[float, float] = (0.2, 1.0)


def build_dataset_v1_samples(config: dict) -> pd.DataFrame:
    """Build the configured stratified single-bubble sample table."""

    seed = int(config["run"]["seed"])
    fluid_ranges = _fluid_ranges(config)
    strata_cfg = config["sampling"]["strata"]
    split_fractions = config["sampling"]["split_fractions"]

    frames = []
    seed_offset = 0
    for stratum, cfg in strata_cfg.items():
        count = int(cfg["count"])
        if count <= 0:
            continue
        rng = np.random.default_rng(seed + seed_offset)
        sampling_type = cfg.get("sampling_type", _infer_sampling_type(stratum))
        if sampling_type == "lhs":
            frame = _sample_lhs_stratum(stratum, count, cfg, fluid_ranges, seed + seed_offset)
        elif sampling_type == "phase_map_dense":
            frame = _sample_phase_map_dense(stratum, count, cfg, fluid_ranges, rng)
        elif sampling_type == "threshold_boundary":
            frame = _sample_threshold_boundary(stratum, count, cfg, fluid_ranges, seed + seed_offset)
        elif sampling_type == "ood_frequency":
            frame = _sample_ood_frequency(stratum, count, cfg, fluid_ranges, seed + seed_offset)
        elif sampling_type == "ood_radius":
            frame = _sample_ood_radius(stratum, count, cfg, fluid_ranges, seed + seed_offset)
        else:
            raise ValueError(f"Unsupported sampling type for {stratum}: {sampling_type}")

        frame["split"] = _assign_split(stratum, len(frame), split_fractions, rng)
        frames.append(frame)
        seed_offset += 101

    output = pd.concat(frames, ignore_index=True)
    output.insert(0, "sample_id", np.arange(len(output), dtype=int))
    output["gas"] = "air"
    ordered = [
        "sample_id",
        "stratum",
        "stratum_sample_id",
        "split",
        "frequency_Hz",
        "pressure_amplitude_Pa",
        "R0_m",
        "temperature_K",
        "viscosity_Pa_s",
        "surface_tension_N_m",
        "gas",
        "gas_saturation",
    ]
    return output[ordered]


def summarize_samples(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a compact summary by stratum and split."""

    rows = []
    for (stratum, split), group in frame.groupby(["stratum", "split"], dropna=False):
        rows.append(
            {
                "stratum": stratum,
                "split": split,
                "count": int(len(group)),
                "frequency_min_Hz": float(group["frequency_Hz"].min()),
                "frequency_max_Hz": float(group["frequency_Hz"].max()),
                "pressure_min_Pa": float(group["pressure_amplitude_Pa"].min()),
                "pressure_max_Pa": float(group["pressure_amplitude_Pa"].max()),
                "R0_min_m": float(group["R0_m"].min()),
                "R0_max_m": float(group["R0_m"].max()),
            }
        )
    return pd.DataFrame(rows)


def _sample_lhs_stratum(
    stratum: str,
    count: int,
    cfg: dict,
    fluid_ranges: FluidSamplingRanges,
    seed: int,
) -> pd.DataFrame:
    unit = qmc.LatinHypercube(d=7, seed=seed).random(n=count)
    frame = pd.DataFrame(
        {
            "stratum": stratum,
            "stratum_sample_id": np.arange(count, dtype=int),
            "frequency_Hz": _log_scale(unit[:, 0], _tuple(cfg["frequency_Hz_range"])),
            "pressure_amplitude_Pa": _linear_scale(unit[:, 1], _tuple(cfg["pressure_Pa_range"])),
            "R0_m": _log_scale(unit[:, 2], _tuple(cfg["R0_m_range"])),
            "temperature_K": _linear_scale(unit[:, 3], fluid_ranges.temperature_K),
            "viscosity_Pa_s": _linear_scale(unit[:, 4], fluid_ranges.viscosity_Pa_s),
            "surface_tension_N_m": _linear_scale(unit[:, 5], fluid_ranges.surface_tension_N_m),
            "gas_saturation": _linear_scale(unit[:, 6], fluid_ranges.gas_saturation),
        }
    )
    return frame


def _sample_phase_map_dense(
    stratum: str,
    count: int,
    cfg: dict,
    fluid_ranges: FluidSamplingRanges,
    rng: np.random.Generator,
) -> pd.DataFrame:
    frequencies = np.asarray(cfg["frequencies_Hz"], dtype=float)
    pressure_bounds = _tuple(cfg["pressure_Pa_range"])
    r0_bounds = _tuple(cfg["R0_m_range"])
    per_frequency = int(np.ceil(count / len(frequencies)))
    side = int(np.ceil(np.sqrt(per_frequency)))

    pressure_grid = np.linspace(pressure_bounds[0], pressure_bounds[1], side)
    r0_grid = np.geomspace(r0_bounds[0], r0_bounds[1], side)
    rows = []
    for frequency in frequencies:
        for R0 in r0_grid:
            for pressure in pressure_grid:
                rows.append(
                    {
                        "frequency_Hz": frequency,
                        "pressure_amplitude_Pa": pressure,
                        "R0_m": R0,
                    }
                )
    rng.shuffle(rows)
    rows = rows[:count]
    frame = pd.DataFrame(rows)
    _append_fluid_columns(frame, fluid_ranges, rng)
    frame.insert(0, "stratum_sample_id", np.arange(len(frame), dtype=int))
    frame.insert(0, "stratum", stratum)
    return frame


def _sample_threshold_boundary(
    stratum: str,
    count: int,
    cfg: dict,
    fluid_ranges: FluidSamplingRanges,
    seed: int,
) -> pd.DataFrame:
    unit = qmc.LatinHypercube(d=7, seed=seed).random(n=count)
    frequency = _log_scale(unit[:, 0], _tuple(cfg["frequency_Hz_range"]))
    pressure = _linear_scale(unit[:, 1], _tuple(cfg["pressure_Pa_range"]))
    radius_factor = _log_scale(unit[:, 2], _tuple(cfg["radius_factor_range_around_minnaert"]))
    r_res = _minnaert_radius(frequency)
    clip_bounds = _tuple(cfg.get("R0_clip_range", [1.0e-7, 3.0e-5]))
    R0 = np.clip(r_res * radius_factor, clip_bounds[0], clip_bounds[1])

    return pd.DataFrame(
        {
            "stratum": stratum,
            "stratum_sample_id": np.arange(count, dtype=int),
            "frequency_Hz": frequency,
            "pressure_amplitude_Pa": pressure,
            "R0_m": R0,
            "temperature_K": _linear_scale(unit[:, 3], fluid_ranges.temperature_K),
            "viscosity_Pa_s": _linear_scale(unit[:, 4], fluid_ranges.viscosity_Pa_s),
            "surface_tension_N_m": _linear_scale(unit[:, 5], fluid_ranges.surface_tension_N_m),
            "gas_saturation": _linear_scale(unit[:, 6], fluid_ranges.gas_saturation),
        }
    )


def _sample_ood_frequency(
    stratum: str,
    count: int,
    cfg: dict,
    fluid_ranges: FluidSamplingRanges,
    seed: int,
) -> pd.DataFrame:
    unit = qmc.LatinHypercube(d=7, seed=seed).random(n=count)
    ranges = [_tuple(item) for item in cfg["frequency_Hz_ranges"]]
    choices = (unit[:, 0] >= 0.5).astype(int)
    local_x = np.where(choices == 0, unit[:, 0] * 2.0, (unit[:, 0] - 0.5) * 2.0)
    frequency = np.array([_log_scale(np.array([x]), ranges[c])[0] for x, c in zip(local_x, choices)])
    return pd.DataFrame(
        {
            "stratum": stratum,
            "stratum_sample_id": np.arange(count, dtype=int),
            "frequency_Hz": frequency,
            "pressure_amplitude_Pa": _linear_scale(unit[:, 1], _tuple(cfg["pressure_Pa_range"])),
            "R0_m": _log_scale(unit[:, 2], _tuple(cfg["R0_m_range"])),
            "temperature_K": _linear_scale(unit[:, 3], fluid_ranges.temperature_K),
            "viscosity_Pa_s": _linear_scale(unit[:, 4], fluid_ranges.viscosity_Pa_s),
            "surface_tension_N_m": _linear_scale(unit[:, 5], fluid_ranges.surface_tension_N_m),
            "gas_saturation": _linear_scale(unit[:, 6], fluid_ranges.gas_saturation),
        }
    )


def _sample_ood_radius(
    stratum: str,
    count: int,
    cfg: dict,
    fluid_ranges: FluidSamplingRanges,
    seed: int,
) -> pd.DataFrame:
    unit = qmc.LatinHypercube(d=7, seed=seed).random(n=count)
    ranges = [_tuple(item) for item in cfg["R0_m_ranges"]]
    choices = (unit[:, 2] >= 0.5).astype(int)
    local_x = np.where(choices == 0, unit[:, 2] * 2.0, (unit[:, 2] - 0.5) * 2.0)
    R0 = np.array([_log_scale(np.array([x]), ranges[c])[0] for x, c in zip(local_x, choices)])
    return pd.DataFrame(
        {
            "stratum": stratum,
            "stratum_sample_id": np.arange(count, dtype=int),
            "frequency_Hz": _log_scale(unit[:, 0], _tuple(cfg["frequency_Hz_range"])),
            "pressure_amplitude_Pa": _linear_scale(unit[:, 1], _tuple(cfg["pressure_Pa_range"])),
            "R0_m": R0,
            "temperature_K": _linear_scale(unit[:, 3], fluid_ranges.temperature_K),
            "viscosity_Pa_s": _linear_scale(unit[:, 4], fluid_ranges.viscosity_Pa_s),
            "surface_tension_N_m": _linear_scale(unit[:, 5], fluid_ranges.surface_tension_N_m),
            "gas_saturation": _linear_scale(unit[:, 6], fluid_ranges.gas_saturation),
        }
    )


def _assign_split(
    stratum: str,
    count: int,
    split_fractions: dict,
    rng: np.random.Generator,
) -> np.ndarray:
    if stratum == "ood_frequency":
        return np.full(count, "ood_frequency", dtype=object)
    if stratum == "ood_radius":
        return np.full(count, "ood_radius", dtype=object)

    labels = np.empty(count, dtype=object)
    train_end = int(round(count * float(split_fractions["train"])))
    val_end = train_end + int(round(count * float(split_fractions["val"])))
    labels[:train_end] = "train"
    labels[train_end:val_end] = "val"
    labels[val_end:] = "test"
    rng.shuffle(labels)
    return labels


def _infer_sampling_type(stratum: str) -> str:
    if stratum in {"normal_lhs", "stress_high_pressure"}:
        return "lhs"
    if stratum == "phase_map_dense":
        return "phase_map_dense"
    if stratum == "threshold_boundary":
        return "threshold_boundary"
    if stratum == "ood_frequency":
        return "ood_frequency"
    if stratum == "ood_radius":
        return "ood_radius"
    return stratum


def _fluid_ranges(config: dict) -> FluidSamplingRanges:
    fluid = config["fluid"]
    viscosity = float(fluid["viscosity_Pa_s_nominal"])
    surface_tension = float(fluid["surface_tension_N_m_nominal"])
    return FluidSamplingRanges(
        temperature_K=_tuple(fluid["temperature_K_range"]),
        viscosity_Pa_s=(0.8 * viscosity, 1.2 * viscosity),
        surface_tension_N_m=(0.95 * surface_tension, 1.05 * surface_tension),
    )


def _append_fluid_columns(
    frame: pd.DataFrame,
    fluid_ranges: FluidSamplingRanges,
    rng: np.random.Generator,
) -> None:
    n = len(frame)
    frame["temperature_K"] = rng.uniform(*fluid_ranges.temperature_K, size=n)
    frame["viscosity_Pa_s"] = rng.uniform(*fluid_ranges.viscosity_Pa_s, size=n)
    frame["surface_tension_N_m"] = rng.uniform(*fluid_ranges.surface_tension_N_m, size=n)
    frame["gas_saturation"] = rng.uniform(*fluid_ranges.gas_saturation, size=n)


def _minnaert_radius(frequency_Hz: np.ndarray) -> np.ndarray:
    gamma = 1.4
    p0 = 101325.0
    rho = 998.2
    return np.sqrt(3.0 * gamma * p0 / rho) / (2.0 * np.pi * frequency_Hz)


def _linear_scale(x: np.ndarray, bounds: tuple[float, float]) -> np.ndarray:
    lo, hi = bounds
    return lo + x * (hi - lo)


def _log_scale(x: np.ndarray, bounds: tuple[float, float]) -> np.ndarray:
    lo, hi = bounds
    return np.exp(np.log(lo) + x * (np.log(hi) - np.log(lo)))


def _tuple(values: list[float] | tuple[float, float]) -> tuple[float, float]:
    return (float(values[0]), float(values[1]))

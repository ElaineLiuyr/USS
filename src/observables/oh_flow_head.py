"""OH/TA continuous-flow observable head with residence-time distribution support."""

from __future__ import annotations

from dataclasses import dataclass, fields
from itertools import combinations
import math

import numpy as np
import pandas as pd
from scipy.stats import spearmanr


@dataclass(frozen=True)
class OHFlowRTDConfig:
    """Configuration for an OH/TA flow head.

    The head treats the batch OH source term as a local production-rate proxy and
    converts it into an outlet signal through a normalized residence-time
    distribution. When a true RTD is unavailable, flow rate and reactor volume
    provide a mean-residence proxy.
    """

    reactor_volume_L: float = 1.0
    rtd_model: str = "exponential"
    gamma_shape: float = 2.0
    plug_flow_relative_width: float = 0.03
    time_window_factor: float = 12.0
    n_time_points: int = 512
    accumulation_model: str = "linear"
    saturation_time_s: float = 300.0
    amplitude_exponent: float = 0.5
    amplitude_reference_um: float = 1.0
    eps: float = 1.0e-300

    def validate(self) -> None:
        positive_fields = [
            "reactor_volume_L",
            "gamma_shape",
            "plug_flow_relative_width",
            "time_window_factor",
            "amplitude_reference_um",
            "eps",
        ]
        for name in positive_fields:
            value = float(getattr(self, name))
            if value <= 0.0:
                raise ValueError(f"{name} must be positive; got {value}")
        if int(self.n_time_points) < 16:
            raise ValueError("n_time_points must be at least 16")
        if self.rtd_model not in {"exponential", "gamma", "plug_flow"}:
            raise ValueError(f"Unsupported rtd_model={self.rtd_model!r}")
        if self.accumulation_model not in {"linear", "saturating"}:
            raise ValueError(f"Unsupported accumulation_model={self.accumulation_model!r}")
        if self.accumulation_model == "saturating" and self.saturation_time_s <= 0.0:
            raise ValueError("saturation_time_s must be positive for saturating accumulation")
        for item in fields(self):
            if item.name in {"rtd_model", "accumulation_model"}:
                continue
            value = getattr(self, item.name)
            if isinstance(value, (int, float)) and not np.isfinite(float(value)):
                raise ValueError(f"{item.name} must be finite; got {value}")


def residence_time_from_flow_rate(
    flow_rate_L_min: np.ndarray | pd.Series | float,
    reactor_volume_L: float,
    eps: float = 1.0e-300,
) -> np.ndarray:
    """Convert volumetric flow rate to mean residence time in seconds."""

    flow = np.asarray(flow_rate_L_min, dtype=float)
    return 60.0 * float(reactor_volume_L) / np.clip(flow, eps, None)


def rtd_density(time_s: np.ndarray, mean_residence_time_s: float, config: OHFlowRTDConfig | None = None) -> np.ndarray:
    """Evaluate a normalized RTD density on a time grid."""

    cfg = config or OHFlowRTDConfig()
    cfg.validate()
    time = np.asarray(time_s, dtype=float)
    tau = max(float(mean_residence_time_s), cfg.eps)
    if cfg.rtd_model == "exponential":
        density = np.exp(-time / tau) / tau
    elif cfg.rtd_model == "gamma":
        shape = cfg.gamma_shape
        scale = tau / shape
        density = np.power(np.clip(time, 0.0, None), shape - 1.0) * np.exp(-time / scale)
        density = density / (math.gamma(shape) * scale**shape)
    elif cfg.rtd_model == "plug_flow":
        sigma = max(cfg.plug_flow_relative_width * tau, cfg.eps)
        density = np.exp(-0.5 * ((time - tau) / sigma) ** 2) / (sigma * math.sqrt(2.0 * math.pi))
    else:
        raise ValueError(f"Unsupported rtd_model={cfg.rtd_model!r}")
    return normalize_rtd(time, density, eps=cfg.eps)


def normalize_rtd(time_s: np.ndarray, density: np.ndarray, eps: float = 1.0e-300) -> np.ndarray:
    """Normalize a nonnegative RTD density on the provided grid."""

    time = np.asarray(time_s, dtype=float)
    pdf = np.maximum(np.asarray(density, dtype=float), 0.0)
    area = float(np.trapz(pdf, time))
    if area <= eps:
        raise ValueError("RTD density has zero numerical area")
    return pdf / area


def accumulation_response(time_s: np.ndarray, config: OHFlowRTDConfig | None = None) -> np.ndarray:
    """Return cumulative OH/TA response for a unit production-rate proxy."""

    cfg = config or OHFlowRTDConfig()
    cfg.validate()
    time = np.maximum(np.asarray(time_s, dtype=float), 0.0)
    if cfg.accumulation_model == "linear":
        return time
    tau_sat = max(float(cfg.saturation_time_s), cfg.eps)
    return tau_sat * (1.0 - np.exp(-time / tau_sat))


def effective_exposure_time(mean_residence_time_s: float, config: OHFlowRTDConfig | None = None) -> float:
    """Integrate cumulative unit-rate response over the RTD."""

    cfg = config or OHFlowRTDConfig()
    cfg.validate()
    tau = max(float(mean_residence_time_s), cfg.eps)
    end_time = max(cfg.time_window_factor * tau, tau + 1.0)
    time = np.linspace(0.0, end_time, int(cfg.n_time_points))
    density = rtd_density(time, tau, cfg)
    response = accumulation_response(time, cfg)
    return float(np.trapz(response * density, time))


def amplitude_source_rate_proxy(
    amplitude_um: np.ndarray | pd.Series | float,
    config: OHFlowRTDConfig | None = None,
) -> np.ndarray:
    """Sublinear source-rate proxy used when no LABP OH rate is supplied."""

    cfg = config or OHFlowRTDConfig()
    cfg.validate()
    amplitude = np.asarray(amplitude_um, dtype=float)
    normalized = np.clip(amplitude / cfg.amplitude_reference_um, cfg.eps, None)
    return np.power(normalized, cfg.amplitude_exponent)


def oh_ta_flow_rtd_head(
    table: pd.DataFrame,
    config: OHFlowRTDConfig | None = None,
    source_rate_column: str | None = None,
    amplitude_column: str = "amplitude_um",
    flow_rate_column: str = "flow_rate_L_min",
    residence_time_column: str = "residence_time_s",
) -> pd.DataFrame:
    """Compute continuous-flow OH/TA RTD and no-RTD proxies for each row."""

    cfg = config or OHFlowRTDConfig()
    cfg.validate()
    work = table.copy()
    if source_rate_column and source_rate_column in work:
        source_rate = pd.to_numeric(work[source_rate_column], errors="coerce").to_numpy(dtype=float)
    elif amplitude_column in work:
        source_rate = amplitude_source_rate_proxy(pd.to_numeric(work[amplitude_column], errors="coerce"), cfg)
    else:
        source_rate = np.ones(len(work), dtype=float)
    source_rate = np.maximum(np.nan_to_num(source_rate, nan=0.0, posinf=0.0, neginf=0.0), 0.0)

    if flow_rate_column in work:
        flow = pd.to_numeric(work[flow_rate_column], errors="coerce").to_numpy(dtype=float)
        flow_residence = residence_time_from_flow_rate(flow, reactor_volume_L=cfg.reactor_volume_L, eps=cfg.eps)
    else:
        flow_residence = None

    if residence_time_column in work and pd.to_numeric(work[residence_time_column], errors="coerce").notna().any():
        residence = pd.to_numeric(work[residence_time_column], errors="coerce").to_numpy(dtype=float)
        if flow_residence is not None:
            residence = np.where(np.isfinite(residence) & (residence > 0.0), residence, flow_residence)
    elif flow_residence is not None:
        residence = flow_residence
    else:
        raise ValueError(f"Need either {residence_time_column!r} or {flow_rate_column!r} for flow RTD head")
    residence = np.maximum(np.nan_to_num(residence, nan=0.0, posinf=0.0, neginf=0.0), 0.0)

    effective = np.array([effective_exposure_time(value, cfg) for value in residence], dtype=float)
    work["OH_flow_source_rate_proxy"] = source_rate
    work["OH_flow_mean_residence_time_s"] = residence
    work["OH_flow_effective_exposure_s"] = effective
    if flow_rate_column in work:
        flow = pd.to_numeric(work[flow_rate_column], errors="coerce").clip(lower=cfg.eps)
        work["OH_flow_residence_proxy_min_per_L"] = 1.0 / flow
    work["Y_OH_TA_flow_RTD_proxy"] = source_rate * effective
    work["Y_OH_TA_flow_no_RTD_proxy"] = source_rate
    return work


def evaluate_oh_flow_ordering(
    table: pd.DataFrame,
    observed_column: str = "OH_TA_raw",
    amplitude_column: str = "amplitude_um",
    flow_rate_column: str = "flow_rate_L_min",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Evaluate RTD versus no-RTD ordering on flow OH points."""

    required = [
        observed_column,
        amplitude_column,
        flow_rate_column,
        "Y_OH_TA_flow_RTD_proxy",
        "Y_OH_TA_flow_no_RTD_proxy",
    ]
    missing = [column for column in required if column not in table]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    work = table.copy()
    for column in required:
        work[column] = pd.to_numeric(work[column], errors="coerce")
    work = work.dropna(subset=required).copy()

    rows = [
        metric_row("rows", len(work)),
        metric_row("spearman_rtd_head_vs_OH", spearman(work["Y_OH_TA_flow_RTD_proxy"], work[observed_column])),
        metric_row("spearman_no_rtd_head_vs_OH", spearman(work["Y_OH_TA_flow_no_RTD_proxy"], work[observed_column])),
        metric_row("spearman_residence_proxy_vs_OH", spearman(work["OH_flow_effective_exposure_s"], work[observed_column])),
    ]

    pair_rows = []
    for amplitude, group in work.groupby(amplitude_column):
        ordered = group.sort_values(flow_rate_column)
        for (_, low_flow), (_, high_flow) in combinations(ordered.iterrows(), 2):
            observed_low_flow_higher = bool(low_flow[observed_column] > high_flow[observed_column])
            rtd_predicts_low_flow_higher = bool(
                low_flow["Y_OH_TA_flow_RTD_proxy"] > high_flow["Y_OH_TA_flow_RTD_proxy"]
            )
            no_rtd_tie = np.isclose(
                low_flow["Y_OH_TA_flow_no_RTD_proxy"],
                high_flow["Y_OH_TA_flow_no_RTD_proxy"],
            )
            pair_rows.append(
                {
                    "amplitude_um": float(amplitude),
                    "low_flow_L_min": float(low_flow[flow_rate_column]),
                    "high_flow_L_min": float(high_flow[flow_rate_column]),
                    "low_flow_OH_TA": float(low_flow[observed_column]),
                    "high_flow_OH_TA": float(high_flow[observed_column]),
                    "observed_low_flow_higher": observed_low_flow_higher,
                    "rtd_predicts_low_flow_higher": rtd_predicts_low_flow_higher,
                    "no_rtd_predicts_tie": bool(no_rtd_tie),
                    "rtd_strict_correct": observed_low_flow_higher == rtd_predicts_low_flow_higher,
                    "no_rtd_strict_correct": False if no_rtd_tie else np.nan,
                    "no_rtd_tie_aware_score": 0.5 if no_rtd_tie else np.nan,
                }
            )
    pairs = pd.DataFrame(pair_rows)
    if not pairs.empty:
        rows.extend(
            [
                metric_row("same_amplitude_pair_count", len(pairs)),
                metric_row("observed_low_flow_higher_fraction", pairs["observed_low_flow_higher"].mean()),
                metric_row("rtd_same_amplitude_strict_accuracy", pairs["rtd_strict_correct"].mean()),
                metric_row("no_rtd_same_amplitude_strict_accuracy", pairs["no_rtd_strict_correct"].mean()),
                metric_row("no_rtd_same_amplitude_tie_aware_score", pairs["no_rtd_tie_aware_score"].mean()),
            ]
        )
    return pd.DataFrame(rows), pairs


def metric_row(metric: str, value: object) -> dict[str, object]:
    return {"metric": metric, "value": value}


def spearman(x: pd.Series | np.ndarray, y: pd.Series | np.ndarray) -> float:
    result = spearmanr(x, y, nan_policy="omit")
    return float(result.statistic) if np.isfinite(result.statistic) else np.nan


__all__ = [
    "OHFlowRTDConfig",
    "accumulation_response",
    "amplitude_source_rate_proxy",
    "effective_exposure_time",
    "evaluate_oh_flow_ordering",
    "metric_row",
    "normalize_rtd",
    "oh_ta_flow_rtd_head",
    "residence_time_from_flow_rate",
    "rtd_density",
    "spearman",
]

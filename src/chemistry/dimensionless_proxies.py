"""Dimensionally consistent low-fidelity proxy normalization.

The legacy ``Phi_*`` columns are trajectory integrals with several different
native dimensions.  They are retained for data compatibility, but they must
not be combined directly in an observable head.  This module converts them in
two explicit stages:

``Psi_j``
    A dimensionless analyzed-window average using fixed geometric references.

``Z_j``
    ``ln(1 + Psi_j/s_j)`` for a fixed, positive, dimensionless reference
    ``s_j``.  The natural logarithm limits extreme-tail leverage while remaining
    finite and monotone.  Default references are frozen positive-value q95
    values from a separate 100k single-bubble reference ensemble, not from any
    population-world target split.

There is deliberately no aggregate ``Z_H2O2_low`` column.  Observable heads
must combine ``Z_H2O2_bubble_low`` and ``Z_H2O2_recomb_low`` exactly once each.
Likewise, the legacy ``Phi_red_low`` and ``Phi_consume_low`` columns were
identical; the new interface exposes one ``Z_hot_loss_low`` channel only.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Mapping, Sequence

import numpy as np
import pandas as pd


PROXY_NORMALIZATION_VERSION = "dimensionless_proxy_v1"

# These values are reproducible with
# ``scripts/audit_dimensionless_proxy_references.py``.  They are the q95 of
# strictly positive Psi values among 99,830 valid rows in the stated source,
# using R*=1 um, U*=1 m/s and T_w=3/f.
FROZEN_REFERENCE_METADATA: dict[str, object] = {
    "version": PROXY_NORMALIZATION_VERSION,
    "source": "data/single_bubble/dataset_v1_100k_low_fidelity.csv",
    "selection": "failure_flag == False; finite strictly positive Psi values per channel",
    "valid_rows": 99_830,
    "statistic": "positive_value_q95",
    "reference_radius_m": 1.0e-6,
    "reference_speed_m_s": 1.0,
    "source_analyzed_cycles": 3.0,
    "source_window_definition": "T_w = source_analyzed_cycles / frequency_Hz",
}


@dataclass(frozen=True)
class DimensionlessProxyConfig:
    """Fixed geometric and channel references for ``Phi -> Psi -> Z``.

    The ``z_reference_*`` values are dimensionless and frozen independently of
    the virtual population worlds or their data splits.  Changing any value defines a new proxy
    normalization and should be recorded alongside generated data.
    """

    reference_radius_m: float = 1.0e-6
    reference_speed_m_s: float = 1.0

    z_reference_oh: float = 1.8141975089378454e-5
    z_reference_h2o2_bubble: float = 1.1630863996201692e-4
    z_reference_h2o2_recomb: float = 5.606529045901888e-8
    z_reference_sl: float = 8.341125044141588e-7
    z_reference_interface: float = 3.081771793144168e-3
    z_reference_hot_loss: float = 1.057608082350196e3
    z_reference_collapse_work: float = 2.218236190706344

    def validate(self) -> None:
        for name, value in asdict(self).items():
            numeric = float(value)
            if not np.isfinite(numeric) or numeric <= 0.0:
                raise ValueError(f"Proxy reference must be finite and positive: {name}={value}")

    @property
    def reference_area_m2(self) -> float:
        """Area of the fixed reference bubble, ``4*pi*R_*^2``."""

        return float(4.0 * np.pi * self.reference_radius_m**2)

    @property
    def reference_volume_m3(self) -> float:
        """Volume of the fixed reference bubble, ``4*pi*R_*^3/3``."""

        return float((4.0 / 3.0) * np.pi * self.reference_radius_m**3)

    def z_references(self) -> dict[str, float]:
        """Return frozen dimensionless ``Psi`` reference values by channel."""

        return {
            "OH": self.z_reference_oh,
            "H2O2_bubble": self.z_reference_h2o2_bubble,
            "H2O2_recomb": self.z_reference_h2o2_recomb,
            "SL": self.z_reference_sl,
            "interface": self.z_reference_interface,
            "hot_loss": self.z_reference_hot_loss,
            "collapse_work": self.z_reference_collapse_work,
        }


PSI_COLUMNS: tuple[str, ...] = (
    "Psi_OH_low",
    "Psi_H2O2_bubble_low",
    "Psi_H2O2_recomb_low",
    "Psi_SL_low",
    "Psi_interface_low",
    "Psi_hot_loss_low",
    "Psi_collapse_work_low",
)

Z_COLUMNS: tuple[str, ...] = (
    "Z_OH_low",
    "Z_H2O2_bubble_low",
    "Z_H2O2_recomb_low",
    "Z_SL_low",
    "Z_interface_low",
    "Z_hot_loss_low",
    "Z_collapse_work_low",
)

DIMENSIONLESS_PROXY_COLUMNS: tuple[str, ...] = PSI_COLUMNS + Z_COLUMNS


def compute_dimensionless_proxies(
    raw_proxies: Mapping[str, float],
    analyzed_window_s: float,
    config: DimensionlessProxyConfig | None = None,
) -> dict[str, float]:
    """Convert one row of legacy raw integrals into dimensionless proxies.

    Native dimensions and normalizers are:

    - OH, H2O2-bubble and interface: ``L^2 T`` / ``(A_* T_w)``;
    - H2O2-recombination: ``L^4 T`` / ``(A_*^2 T_w)``;
    - SL and the single hot-loss channel: ``L^3 T`` / ``(V_* T_w)``;
    - collapse work: ``L`` / ``(U_* T_w)``.

    Missing required raw columns raise ``KeyError``.  Non-finite or negative
    raw values are conservatively mapped to zero so all returned Psi/Z values
    are finite and nonnegative.  ``Phi_consume_low`` is used only as a fallback
    when the canonical legacy ``Phi_red_low`` column is absent; the two are
    never added.
    """

    cfg = config or DimensionlessProxyConfig()
    cfg.validate()
    window = _positive_finite_scalar(analyzed_window_s, "analyzed_window_s")
    area_window = cfg.reference_area_m2 * window
    volume_window = cfg.reference_volume_m3 * window

    phi_oh = _raw_scalar(raw_proxies, "Phi_OH_low")
    phi_h2o2_bubble = _raw_scalar(raw_proxies, "Phi_H2O2_bubble_low")
    phi_h2o2_recomb = _raw_scalar(raw_proxies, "Phi_H2O2_recomb_low")
    phi_sl = _raw_scalar(raw_proxies, "Phi_SL_low")
    phi_interface = _raw_scalar(raw_proxies, "Phi_interface_low")
    phi_hot_loss = _raw_scalar_with_fallback(
        raw_proxies,
        primary="Phi_red_low",
        fallback="Phi_consume_low",
    )
    phi_collapse_work = _raw_scalar(raw_proxies, "Phi_collapse_work_low")

    psi = {
        "Psi_OH_low": _finite_nonnegative_ratio(phi_oh, area_window),
        "Psi_H2O2_bubble_low": _finite_nonnegative_ratio(phi_h2o2_bubble, area_window),
        "Psi_H2O2_recomb_low": _finite_nonnegative_ratio(
            phi_h2o2_recomb,
            cfg.reference_area_m2**2 * window,
        ),
        "Psi_SL_low": _finite_nonnegative_ratio(phi_sl, volume_window),
        "Psi_interface_low": _finite_nonnegative_ratio(phi_interface, area_window),
        "Psi_hot_loss_low": _finite_nonnegative_ratio(phi_hot_loss, volume_window),
        "Psi_collapse_work_low": _finite_nonnegative_ratio(
            phi_collapse_work,
            cfg.reference_speed_m_s * window,
        ),
    }
    references = cfg.z_references()
    z = {
        "Z_OH_low": _finite_nonnegative_log_score(psi["Psi_OH_low"], references["OH"]),
        "Z_H2O2_bubble_low": _finite_nonnegative_log_score(
            psi["Psi_H2O2_bubble_low"], references["H2O2_bubble"]
        ),
        "Z_H2O2_recomb_low": _finite_nonnegative_log_score(
            psi["Psi_H2O2_recomb_low"], references["H2O2_recomb"]
        ),
        "Z_SL_low": _finite_nonnegative_log_score(psi["Psi_SL_low"], references["SL"]),
        "Z_interface_low": _finite_nonnegative_log_score(
            psi["Psi_interface_low"], references["interface"]
        ),
        "Z_hot_loss_low": _finite_nonnegative_log_score(
            psi["Psi_hot_loss_low"], references["hot_loss"]
        ),
        "Z_collapse_work_low": _finite_nonnegative_log_score(
            psi["Psi_collapse_work_low"], references["collapse_work"]
        ),
    }
    return psi | z


def append_dimensionless_proxies(
    table: pd.DataFrame,
    *,
    analyzed_window_s: float | Sequence[float] | pd.Series | np.ndarray | None = None,
    analyzed_cycles: float | None = None,
    frequency_column: str = "frequency_Hz",
    config: DimensionlessProxyConfig | None = None,
) -> pd.DataFrame:
    """Return a copy of ``table`` with canonical ``Psi_*`` and ``Z_*`` columns.

    Window duration is resolved in this order: an explicit
    ``analyzed_window_s`` argument, an existing ``proxy_analyzed_window_s``
    column, or ``analyzed_cycles / frequency``.  An explicit duration or cycle
    count is required; the function never guesses how many cycles were used to
    generate legacy integrals.
    """

    cfg = config or DimensionlessProxyConfig()
    cfg.validate()
    output = table.copy()
    windows = _resolve_windows(
        output,
        analyzed_window_s=analyzed_window_s,
        analyzed_cycles=analyzed_cycles,
        frequency_column=frequency_column,
    )

    raw_columns = [
        "Phi_OH_low",
        "Phi_H2O2_bubble_low",
        "Phi_H2O2_recomb_low",
        "Phi_SL_low",
        "Phi_interface_low",
        "Phi_collapse_work_low",
    ]
    missing = [name for name in raw_columns if name not in output]
    if "Phi_red_low" not in output and "Phi_consume_low" not in output:
        missing.append("Phi_red_low (or fallback Phi_consume_low)")
    if missing:
        raise KeyError(f"Cannot construct dimensionless proxies; missing columns: {missing}")

    area = cfg.reference_area_m2
    volume = cfg.reference_volume_m3
    phi_hot_loss = _sanitized_array(
        output["Phi_red_low"] if "Phi_red_low" in output else output["Phi_consume_low"]
    )
    output["Psi_OH_low"] = _finite_nonnegative_ratio_array(
        _sanitized_array(output["Phi_OH_low"]), area * windows
    )
    output["Psi_H2O2_bubble_low"] = _finite_nonnegative_ratio_array(
        _sanitized_array(output["Phi_H2O2_bubble_low"]), area * windows
    )
    output["Psi_H2O2_recomb_low"] = _finite_nonnegative_ratio_array(
        _sanitized_array(output["Phi_H2O2_recomb_low"]), area**2 * windows
    )
    output["Psi_SL_low"] = _finite_nonnegative_ratio_array(
        _sanitized_array(output["Phi_SL_low"]), volume * windows
    )
    output["Psi_interface_low"] = _finite_nonnegative_ratio_array(
        _sanitized_array(output["Phi_interface_low"]), area * windows
    )
    output["Psi_hot_loss_low"] = _finite_nonnegative_ratio_array(phi_hot_loss, volume * windows)
    output["Psi_collapse_work_low"] = _finite_nonnegative_ratio_array(
        _sanitized_array(output["Phi_collapse_work_low"]), cfg.reference_speed_m_s * windows
    )

    references = cfg.z_references()
    for channel, psi_column, z_column in zip(
        references,
        PSI_COLUMNS,
        Z_COLUMNS,
    ):
        output[z_column] = _finite_nonnegative_log_score_array(
            output[psi_column].to_numpy(dtype=float),
            references[channel],
        )

    output["proxy_analyzed_window_s"] = windows
    output["proxy_reference_radius_m"] = cfg.reference_radius_m
    output["proxy_reference_speed_m_s"] = cfg.reference_speed_m_s
    return output


def normalize_proxy_fields(
    table: pd.DataFrame,
    *,
    analyzed_window_s: float | Sequence[float] | pd.Series | np.ndarray | None = None,
    analyzed_cycles: float | None = None,
    frequency_column: str = "frequency_Hz",
    config: DimensionlessProxyConfig | None = None,
) -> pd.DataFrame:
    """Alias for :func:`append_dimensionless_proxies` used by generators."""

    return append_dimensionless_proxies(
        table,
        analyzed_window_s=analyzed_window_s,
        analyzed_cycles=analyzed_cycles,
        frequency_column=frequency_column,
        config=config,
    )


def normalization_metadata(config: DimensionlessProxyConfig | None = None) -> dict[str, object]:
    """Return JSON-serializable audit metadata for a generated dataset."""

    cfg = config or DimensionlessProxyConfig()
    cfg.validate()
    metadata = dict(FROZEN_REFERENCE_METADATA)
    metadata["configured_reference_radius_m"] = cfg.reference_radius_m
    metadata["configured_reference_area_m2"] = cfg.reference_area_m2
    metadata["configured_reference_volume_m3"] = cfg.reference_volume_m3
    metadata["configured_reference_speed_m_s"] = cfg.reference_speed_m_s
    metadata["z_references"] = cfg.z_references()
    metadata["z_transform"] = "natural_log1p(Psi / frozen_positive_q95_reference)"
    metadata["psi_columns"] = list(PSI_COLUMNS)
    metadata["z_columns"] = list(Z_COLUMNS)
    metadata["legacy_h2o2_total_used"] = False
    metadata["legacy_red_and_consume_combined"] = False
    return metadata


def _resolve_windows(
    table: pd.DataFrame,
    *,
    analyzed_window_s: float | Sequence[float] | pd.Series | np.ndarray | None,
    analyzed_cycles: float | None,
    frequency_column: str,
) -> np.ndarray:
    if analyzed_window_s is not None:
        values = np.asarray(analyzed_window_s, dtype=float)
        if values.ndim == 0:
            windows = np.full(len(table), float(values), dtype=float)
        else:
            windows = values.reshape(-1)
            if len(windows) != len(table):
                raise ValueError(
                    "analyzed_window_s length does not match table: "
                    f"{len(windows)} != {len(table)}"
                )
    elif "proxy_analyzed_window_s" in table:
        windows = table["proxy_analyzed_window_s"].to_numpy(dtype=float)
    elif analyzed_cycles is not None:
        cycles = _positive_finite_scalar(analyzed_cycles, "analyzed_cycles")
        if frequency_column not in table:
            raise KeyError(
                f"Cannot derive analyzed window without frequency column {frequency_column!r}"
            )
        frequency = table[frequency_column].to_numpy(dtype=float)
        if np.any(~np.isfinite(frequency)) or np.any(frequency <= 0.0):
            raise ValueError("frequency values must be finite and positive")
        windows = cycles / frequency
    else:
        raise ValueError(
            "Provide analyzed_window_s, retain proxy_analyzed_window_s, or pass analyzed_cycles"
        )
    if np.any(~np.isfinite(windows)) or np.any(windows <= 0.0):
        raise ValueError("analyzed-window durations must be finite and positive")
    return windows.astype(float, copy=False)


def _raw_scalar(raw: Mapping[str, float], name: str) -> float:
    if name not in raw:
        raise KeyError(f"Missing raw proxy {name!r}")
    return _sanitized_scalar(raw[name])


def _raw_scalar_with_fallback(
    raw: Mapping[str, float],
    *,
    primary: str,
    fallback: str,
) -> float:
    if primary in raw:
        return _sanitized_scalar(raw[primary])
    if fallback in raw:
        return _sanitized_scalar(raw[fallback])
    raise KeyError(f"Missing raw proxy {primary!r} (or fallback {fallback!r})")


def _sanitized_scalar(value: float) -> float:
    numeric = float(value)
    if not np.isfinite(numeric) or numeric <= 0.0:
        return 0.0
    return numeric


def _sanitized_array(values: pd.Series | np.ndarray) -> np.ndarray:
    array = np.asarray(values, dtype=float)
    return np.where(np.isfinite(array) & (array > 0.0), array, 0.0)


def _positive_finite_scalar(value: float, name: str) -> float:
    numeric = float(value)
    if not np.isfinite(numeric) or numeric <= 0.0:
        raise ValueError(f"{name} must be finite and positive, got {value}")
    return numeric


def _finite_nonnegative_ratio(numerator: float, denominator: float) -> float:
    with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
        value = float(numerator) / float(denominator)
    if np.isnan(value) or value < 0.0:
        return 0.0
    if np.isposinf(value):
        return float(np.finfo(float).max)
    return float(value)


def _finite_nonnegative_ratio_array(
    numerator: np.ndarray,
    denominator: np.ndarray,
) -> np.ndarray:
    with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
        values = np.asarray(numerator, dtype=float) / np.asarray(denominator, dtype=float)
    return np.nan_to_num(
        np.maximum(values, 0.0),
        nan=0.0,
        posinf=np.finfo(float).max,
        neginf=0.0,
    )


def _finite_nonnegative_log_score(value: float, reference: float) -> float:
    """Return finite ``ln(1 + value/reference)`` for nonnegative inputs."""

    ratio = _finite_nonnegative_ratio(value, reference)
    score = float(np.log1p(ratio))
    return score if np.isfinite(score) and score >= 0.0 else 0.0


def _finite_nonnegative_log_score_array(values: np.ndarray, reference: float) -> np.ndarray:
    """Vectorized finite natural-log score used for canonical ``Z`` columns."""

    array = np.asarray(values, dtype=float)
    ratio = _finite_nonnegative_ratio_array(
        array,
        np.full(array.shape, float(reference), dtype=float),
    )
    return np.nan_to_num(
        np.log1p(ratio),
        nan=0.0,
        posinf=np.log(np.finfo(float).max),
        neginf=0.0,
    )


__all__ = [
    "DIMENSIONLESS_PROXY_COLUMNS",
    "DimensionlessProxyConfig",
    "FROZEN_REFERENCE_METADATA",
    "PROXY_NORMALIZATION_VERSION",
    "PSI_COLUMNS",
    "Z_COLUMNS",
    "append_dimensionless_proxies",
    "compute_dimensionless_proxies",
    "normalization_metadata",
    "normalize_proxy_fields",
]

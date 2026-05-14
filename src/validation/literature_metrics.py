"""Metrics used for external literature model-checking.

These helpers keep the literature model-checking scripts explicit about the project rule:
literature measurements are checked after simulation training, not fitted.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def minmax_normalize(values: np.ndarray | pd.Series) -> np.ndarray:
    """Return min-max normalized values, with a constant-series fallback."""
    array = np.asarray(values, dtype=float)
    finite = np.isfinite(array)
    out = np.full_like(array, np.nan, dtype=float)
    if not finite.any():
        return out
    low = float(np.nanmin(array[finite]))
    high = float(np.nanmax(array[finite]))
    if high == low:
        out[finite] = 0.0
    else:
        out[finite] = (array[finite] - low) / (high - low)
    return out


def one_point_scale(experimental: np.ndarray | pd.Series, model: np.ndarray | pd.Series) -> float:
    """Scale a model series by the first finite, positive experimental/model pair."""
    exp = np.asarray(experimental, dtype=float)
    pred = np.asarray(model, dtype=float)
    mask = np.isfinite(exp) & np.isfinite(pred) & (exp > 0.0) & (pred > 0.0)
    if not mask.any():
        return float("nan")
    idx = int(np.flatnonzero(mask)[0])
    return float(exp[idx] / pred[idx])


def normalized_rmse(y_true: np.ndarray | pd.Series, y_pred: np.ndarray | pd.Series) -> float:
    true = np.asarray(y_true, dtype=float)
    pred = np.asarray(y_pred, dtype=float)
    mask = np.isfinite(true) & np.isfinite(pred)
    if not mask.any():
        return float("nan")
    return float(np.sqrt(np.mean((true[mask] - pred[mask]) ** 2)))


def trend_sign_accuracy(x: np.ndarray | pd.Series, y_true: np.ndarray | pd.Series, y_pred: np.ndarray | pd.Series) -> float:
    """Fraction of adjacent trend signs that agree after sorting by x."""
    x_arr = np.asarray(x, dtype=float)
    true = np.asarray(y_true, dtype=float)
    pred = np.asarray(y_pred, dtype=float)
    mask = np.isfinite(x_arr) & np.isfinite(true) & np.isfinite(pred)
    if mask.sum() < 2:
        return float("nan")
    order = np.argsort(x_arr[mask])
    true_diff = np.diff(true[mask][order])
    pred_diff = np.diff(pred[mask][order])
    true_sign = np.sign(true_diff)
    pred_sign = np.sign(pred_diff)
    informative = (true_sign != 0.0) | (pred_sign != 0.0)
    if not informative.any():
        return float("nan")
    return float(np.mean(true_sign[informative] == pred_sign[informative]))


def spearman_corr(y_true: np.ndarray | pd.Series, y_pred: np.ndarray | pd.Series) -> float:
    true = pd.Series(np.asarray(y_true, dtype=float))
    pred = pd.Series(np.asarray(y_pred, dtype=float))
    mask = true.notna() & pred.notna()
    if mask.sum() < 2:
        return float("nan")
    return float(true[mask].corr(pred[mask], method="spearman"))


def log10_floor(values: np.ndarray | pd.Series, floor: float | None = None) -> np.ndarray:
    array = np.asarray(values, dtype=float)
    if floor is None:
        positive = array[np.isfinite(array) & (array > 0.0)]
        floor = max(float(positive.min()) * 0.1, 1.0e-80) if len(positive) else 1.0e-80
    return np.log10(np.maximum(array, floor))


def correlation_matrix_distance(model: pd.DataFrame, reported: pd.DataFrame, variables: list[str]) -> dict[str, float]:
    """Compare two square correlation matrices over a common variable set."""
    model_values = model.loc[variables, variables].to_numpy(dtype=float)
    reported_values = reported.loc[variables, variables].to_numpy(dtype=float)
    mask = np.isfinite(model_values) & np.isfinite(reported_values)
    if not mask.any():
        return {
            "matrix_frobenius_distance": float("nan"),
            "matrix_mean_abs_error": float("nan"),
            "matrix_pairs": 0,
        }
    diff = model_values[mask] - reported_values[mask]
    return {
        "matrix_frobenius_distance": float(np.linalg.norm(np.where(mask, model_values - reported_values, 0.0))),
        "matrix_mean_abs_error": float(np.mean(np.abs(diff))),
        "matrix_pairs": int(mask.sum()),
    }


def ordered_pair(a: str, b: str) -> tuple[str, str]:
    return tuple(sorted((a, b)))

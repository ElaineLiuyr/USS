"""Summarize literature uncertainty-band and ordering diagnostics.

The diagnostics here are intentionally conservative. They do not estimate
calibrated experimental confidence intervals. Instead, they summarize whether
external literature checks fall inside bands induced by virtual-world nuisance
variation, predefined SCL proxy choices, or ordering rules.
"""

from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    outdir = ROOT / "results" / "literature"
    outdir.mkdir(parents=True, exist_ok=True)

    kanthale_detail, kanthale_summary = summarize_kanthale(outdir / "kanthale")
    rsc_detail, rsc_summary = summarize_rsc(outdir / "rsc_2025")
    juretic_summary = summarize_juretic(outdir / "juretic")
    band_summary = read_nuisance_band_summary()

    summary = pd.concat([kanthale_summary, rsc_summary, juretic_summary], ignore_index=True)
    summary.to_csv(outdir / "uncertainty_coverage.csv", index=False)
    kanthale_detail.to_csv(outdir / "kanthale" / "kanthale_uncertainty_band_coverage.csv", index=False)
    rsc_detail.to_csv(outdir / "rsc_2025" / "correlation_proxy_envelope.csv", index=False)

    write_markdown(
        outdir / "uncertainty_coverage.md",
        summary=summary,
        kanthale_summary=kanthale_summary,
        rsc_summary=rsc_summary,
        juretic_summary=juretic_summary,
        band_summary=band_summary,
    )
    print(f"Wrote {outdir / 'uncertainty_coverage.md'}")


def summarize_kanthale(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    points = pd.read_csv(path / "kanthale_model_check_points.csv")
    detail_frames = []
    summary_rows = []

    for scope, exp_col, group_cols in [
        ("global_normalized", "exp_norm_global", ["observable"]),
        ("within_frequency_normalized", "exp_norm_series", ["observable", "series_id"]),
    ]:
        work = add_normalized_band(points, group_cols=group_cols, exp_col=exp_col)
        work["diagnostic_scope"] = scope
        work["included"] = (work[exp_col] >= work["band_low"]) & (work[exp_col] <= work["band_high"])
        work["band_width"] = work["band_high"] - work["band_low"]
        detail_frames.append(work)

        for observable, group in work.groupby("observable"):
            finite = group[np.isfinite(group[exp_col]) & np.isfinite(group["band_low"]) & np.isfinite(group["band_high"])]
            summary_rows.append(
                {
                    "diagnostic": "Kanthale nuisance-prior band inclusion",
                    "scope": f"{scope}:{observable}",
                    "items": int(len(finite)),
                    "included": int(finite["included"].sum()),
                    "fraction": safe_fraction(finite["included"].sum(), len(finite)),
                    "median_band_width": float(finite["band_width"].median()) if len(finite) else np.nan,
                    "notes": "q10-q90 model band after the same normalization used in the trend check.",
                }
            )

    raw = points.copy()
    raw["band_low"] = np.minimum(raw["model_q10"], raw["model_q90"]) * raw["model_calibration_scale"]
    raw["band_high"] = np.maximum(raw["model_q10"], raw["model_q90"]) * raw["model_calibration_scale"]
    raw["included"] = (raw["exp_raw"] >= raw["band_low"]) & (raw["exp_raw"] <= raw["band_high"])
    raw["band_width"] = raw["band_high"] - raw["band_low"]
    raw["diagnostic_scope"] = "one_point_calibrated_raw"
    detail_frames.append(raw)
    for observable, group in raw.groupby("observable"):
        finite = group[np.isfinite(group["exp_raw"]) & np.isfinite(group["band_low"]) & np.isfinite(group["band_high"])]
        summary_rows.append(
            {
                "diagnostic": "Kanthale one-point calibrated raw-band inclusion",
                "scope": observable,
                "items": int(len(finite)),
                "included": int(finite["included"].sum()),
                "fraction": safe_fraction(finite["included"].sum(), len(finite)),
                "median_band_width": float(finite["band_width"].median()) if len(finite) else np.nan,
                "notes": "Raw q10-q90 model band after the one-point scale diagnostic; not an absolute-yield fit.",
            }
        )

    detail = pd.concat(detail_frames, ignore_index=True, sort=False)
    return detail, pd.DataFrame(summary_rows)


def add_normalized_band(points: pd.DataFrame, group_cols: list[str], exp_col: str) -> pd.DataFrame:
    frames = []
    for _, group in points.groupby(group_cols, dropna=False):
        group = group.copy()
        lo = float(group["model_median"].min())
        hi = float(group["model_median"].max())
        denom = hi - lo
        if denom <= 0:
            group["band_low"] = np.nan
            group["band_high"] = np.nan
        else:
            q10 = (group["model_q10"] - lo) / denom
            q90 = (group["model_q90"] - lo) / denom
            group["band_low"] = np.minimum(q10, q90)
            group["band_high"] = np.maximum(q10, q90)
        frames.append(group)
    return pd.concat(frames, ignore_index=True)


def summarize_rsc(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    reported = pd.read_csv(ROOT / "data" / "literature" / "extracted" / "rsc_2025_reported_correlations.csv")
    sensitivity = pd.read_csv(path / "scl_proxy_sensitivity.csv")
    selected = pd.read_csv(path / "correlation_metrics.csv")

    pair_map = {
        ("SL_intensity", "SCL_intensity"): "SCL_SL",
        ("SCL_intensity", "I3_yield"): "SCL_I3",
        ("SCL_intensity", "H2O2_yield"): "SCL_H2O2",
        ("SCL_intensity", "total_ROS_yield"): "SCL_total_ROS",
    }
    rows = []
    for _, row in reported.iterrows():
        pair = (row["variable_x"], row["variable_y"])
        reverse_pair = (row["variable_y"], row["variable_x"])
        column = pair_map.get(pair, pair_map.get(reverse_pair))
        if column is None:
            continue
        subset = sensitivity[sensitivity["correlation_type"] == row["correlation_type"]]
        values = pd.to_numeric(subset[column], errors="coerce").dropna()
        if values.empty:
            continue
        low = float(values.min())
        high = float(values.max())
        reported_value = float(row["value"])
        rows.append(
            {
                "correlation_type": row["correlation_type"],
                "variable_x": row["variable_x"],
                "variable_y": row["variable_y"],
                "reported_value": reported_value,
                "model_proxy_min": low,
                "model_proxy_max": high,
                "included": bool(low <= reported_value <= high),
                "proxy_envelope_width": high - low,
                "proxy_variants": int(len(values)),
            }
        )
    detail = pd.DataFrame(rows)

    summary_rows = []
    for corr_type, group in detail.groupby("correlation_type"):
        selected_row = selected[selected["correlation_type"] == corr_type].iloc[0]
        summary_rows.append(
            {
                "diagnostic": "RSC 2025 SCL proxy-envelope inclusion",
                "scope": corr_type,
                "items": int(len(group)),
                "included": int(group["included"].sum()),
                "fraction": safe_fraction(group["included"].sum(), len(group)),
                "median_band_width": float(group["proxy_envelope_width"].median()) if len(group) else np.nan,
                "notes": (
                    "Only SCL-involving reported correlations have a proxy envelope; selected-proxy "
                    f"pair MAE={selected_row['pair_mae']:.3f}, Frobenius distance="
                    f"{selected_row['matrix_frobenius_distance']:.3f}."
                ),
            }
        )
    return detail, pd.DataFrame(summary_rows)


def summarize_juretic(path: Path) -> pd.DataFrame:
    energy = pd.read_csv(path / "juretic_energy_bin_comparison.csv")
    flow = pd.read_csv(path / "juretic_flow_rate_metrics.csv")
    pair_fraction = float(flow.loc[flow["metric"] == "low_flow_gt_high_flow_pair_fraction", "value"].iloc[0])
    pair_count = int(flow.loc[flow["metric"] == "low_flow_pair_count", "value"].iloc[0])

    return pd.DataFrame(
        [
            {
                "diagnostic": "Juretic batch-flow ordering",
                "scope": "same_energy_bins",
                "items": int(len(energy)),
                "included": int(energy["batch_gt_flow"].sum()),
                "fraction": safe_fraction(energy["batch_gt_flow"].sum(), len(energy)),
                "median_band_width": np.nan,
                "notes": "Ordering check: batch OH/TA exceeds continuous-flow OH/TA in matched energy-density bins.",
            },
            {
                "diagnostic": "Juretic residence-time ordering",
                "scope": "same_amplitude_flow_pairs",
                "items": pair_count,
                "included": int(round(pair_fraction * pair_count)),
                "fraction": pair_fraction,
                "median_band_width": np.nan,
                "notes": "Ordering check: lower flow rate / longer residence proxy gives higher OH/TA within same-amplitude pairs.",
            },
        ]
    )


def read_nuisance_band_summary() -> pd.DataFrame:
    path = ROOT / "results" / "inference" / "nuisance_marginalization_smoke" / "band_width_summary.csv"
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def write_markdown(
    path: Path,
    summary: pd.DataFrame,
    kanthale_summary: pd.DataFrame,
    rsc_summary: pd.DataFrame,
    juretic_summary: pd.DataFrame,
    band_summary: pd.DataFrame,
) -> None:
    lines = [
        "# Literature Uncertainty and Ordering Coverage",
        "",
        "This file summarizes the uncertainty-band and ordering diagnostics used for external model checking. The bands are not calibrated experimental confidence intervals. They are induced by virtual-world nuisance variation, predefined SCL proxy choices, or monotonic ordering rules. Therefore the numbers should be reported as model-check inclusion diagnostics rather than as statistical coverage probabilities.",
        "",
        "## Summary",
        "",
        markdown_table(summary),
        "",
        "## Kanthale 2008: nuisance-prior bands",
        "",
        "For normalized SL and H2O2 trends, each literature point was mapped to the nearest simulated frequency-pressure condition. The model band is the 10th-90th percentile over nuisance worlds. Band inclusion was evaluated after applying the same normalization or one-point calibration used for the trend checks.",
        "",
        markdown_table(kanthale_summary),
        "",
        "## RSC 2025: SCL proxy-envelope diagnostic",
        "",
        "The RSC setting-level ESI does not provide raw KI, H2O2 and ROS values for every setting. The check therefore uses reported correlation coefficients. Only SCL-involving pairs receive a proxy-envelope diagnostic, because SCL is represented through predefined correlation-only proxies rather than a fitted quantitative head.",
        "",
        markdown_table(rsc_summary),
        "",
        "## Juretic 2015: ordering checks",
        "",
        "Juretic OH/TA checks are treated as ordering diagnostics because the digitized literature values and the reduced-order RTD head do not provide calibrated uncertainty bands.",
        "",
        markdown_table(juretic_summary),
        "",
        "## Virtual-world nuisance band widths",
        "",
        "The following widths summarize the spread over 15 nuisance worlds per operating condition in the 2160-world population-prior ensemble.",
        "",
    ]
    if band_summary.empty:
        lines.append("No nuisance marginalization band-width summary was found.")
    else:
        lines.append(markdown_table(band_summary))
    lines.extend(
        [
            "",
            "## Reporting rule",
            "",
            "Use these diagnostics only with the phrasing `nuisance-prior band inclusion`, `proxy-envelope inclusion` or `ordering consistency`. Do not describe them as calibrated prediction-interval coverage unless future experiments provide calibrated pressure, nuclei, optical and chemical uncertainty models.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def safe_fraction(numerator: float, denominator: int) -> float:
    return float(numerator / denominator) if denominator else np.nan


def markdown_table(frame: pd.DataFrame) -> str:
    display = frame.copy()
    for column in display.columns:
        if pd.api.types.is_numeric_dtype(display[column]):
            display[column] = display[column].map(lambda value: "not applicable" if pd.isna(value) else f"{value:.4g}")
        else:
            display[column] = display[column].where(pd.notna(display[column]), "not applicable")
    return display.to_markdown(index=False)


if __name__ == "__main__":
    main()

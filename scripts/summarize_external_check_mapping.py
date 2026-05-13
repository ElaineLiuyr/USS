"""Summarize external-check mapping and SCL proxy sensitivity.

The output is a compact audit trail for manuscript/SI text. It does not rerun
the literature checks; it documents how the existing check outputs were mapped
and calibrated.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    lit_dir = ROOT / "results/literature"
    kanthale_points = pd.read_csv(lit_dir / "kanthale/kanthale_model_check_points.csv")
    kanthale_metrics = pd.read_csv(lit_dir / "kanthale/kanthale_model_check_metrics.csv")
    rsc_metrics = pd.read_csv(lit_dir / "rsc_2025/correlation_metrics.csv")
    rsc_sensitivity = pd.read_csv(lit_dir / "rsc_2025/scl_proxy_sensitivity.csv")
    rsc_envelope = pd.read_csv(lit_dir / "rsc_2025/correlation_proxy_envelope.csv")

    outdir = lit_dir / "external_mapping_audit"
    table_dir = ROOT / "manuscript/supplementary_tables"
    outdir.mkdir(parents=True, exist_ok=True)
    table_dir.mkdir(parents=True, exist_ok=True)

    mapping_rule = _kanthale_mapping_rule(kanthale_points)
    freq_mapping = _kanthale_frequency_mapping(kanthale_points)
    pressure_mapping = _kanthale_pressure_mapping(kanthale_points)
    calibration = _kanthale_calibration_summary(kanthale_points, kanthale_metrics)
    rsc_compact = _rsc_sensitivity_compact(rsc_sensitivity)
    rsc_summary = _rsc_summary(rsc_metrics, rsc_envelope, rsc_sensitivity)

    mapping_rule.to_csv(outdir / "kanthale_mapping_rule.csv", index=False)
    freq_mapping.to_csv(outdir / "kanthale_frequency_mapping.csv", index=False)
    pressure_mapping.to_csv(outdir / "kanthale_power_pressure_mapping.csv", index=False)
    calibration.to_csv(outdir / "kanthale_one_point_calibration_summary.csv", index=False)
    rsc_compact.to_csv(outdir / "rsc_scl_proxy_sensitivity_compact.csv", index=False)
    rsc_summary.to_csv(outdir / "rsc_summary_statistic_check.csv", index=False)

    markdown = _write_markdown(
        mapping_rule=mapping_rule,
        freq_mapping=freq_mapping,
        pressure_mapping=pressure_mapping,
        calibration=calibration,
        rsc_summary=rsc_summary,
        rsc_compact=rsc_compact,
    )
    (outdir / "summary.md").write_text(markdown, encoding="utf-8")
    (table_dir / "external_check_mapping_audit_v1.md").write_text(markdown, encoding="utf-8")

    combined = pd.concat(
        [
            _tag_table(mapping_rule, "kanthale_mapping_rule"),
            _tag_table(freq_mapping, "kanthale_frequency_mapping"),
            _tag_table(pressure_mapping, "kanthale_power_pressure_mapping"),
            _tag_table(calibration, "kanthale_one_point_calibration"),
            _tag_table(rsc_summary, "rsc_summary_statistic_check"),
            _tag_table(rsc_compact, "rsc_scl_proxy_sensitivity"),
        ],
        ignore_index=True,
        sort=False,
    )
    combined.to_csv(table_dir / "external_check_mapping_audit_v1.csv", index=False)


def _kanthale_mapping_rule(points: pd.DataFrame) -> pd.DataFrame:
    power_min = float(points["acoustic_power_raw"].min())
    power_max = float(points["acoustic_power_raw"].max())
    pressure_min = float(points["mapped_pressure_Pa"].min())
    pressure_max = float(points["mapped_pressure_Pa"].max())
    grid = sorted(points["model_pressure_Pa"].unique())
    return pd.DataFrame(
        [
            {
                "check": "Kanthale 2008",
                "reactor_proxy": str(points["model_reactor_type"].iloc[0]),
                "power_min_W": power_min,
                "power_max_W": power_max,
                "pressure_min_MPa": pressure_min / 1.0e6,
                "pressure_max_MPa": pressure_max / 1.0e6,
                "pressure_grid_MPa": ", ".join(f"{p / 1.0e6:.2f}" for p in grid),
                "mapping_formula": (
                    "P_map = P_min + clip((W-W_min)/(W_max-W_min),0,1)*(P_max-P_min); "
                    "nearest pressure grid point is then used"
                ),
                "primary_metrics": "global min-max normalized Spearman/RMSE; within-frequency trends reported separately",
                "one_point_rule": (
                    "one scale per observable-frequency series, using the first finite positive "
                    "experimental/model pair in ascending digitized power order; raw-scale diagnostic only"
                ),
            }
        ]
    )


def _kanthale_frequency_mapping(points: pd.DataFrame) -> pd.DataFrame:
    cols = ["observable", "series_id", "frequency_Hz", "model_frequency_Hz"]
    frame = points[cols].drop_duplicates().sort_values(["observable", "frequency_Hz"])
    frame["frequency_kHz"] = frame["frequency_Hz"] / 1.0e3
    frame["model_frequency_kHz"] = frame["model_frequency_Hz"] / 1.0e3
    frame["frequency_error_kHz"] = frame["model_frequency_kHz"] - frame["frequency_kHz"]
    return frame[
        ["observable", "series_id", "frequency_kHz", "model_frequency_kHz", "frequency_error_kHz"]
    ].reset_index(drop=True)


def _kanthale_pressure_mapping(points: pd.DataFrame) -> pd.DataFrame:
    frame = (
        points[["acoustic_power_raw", "mapped_pressure_Pa", "model_pressure_Pa"]]
        .drop_duplicates()
        .sort_values("acoustic_power_raw")
    )
    frame["mapped_pressure_MPa"] = frame["mapped_pressure_Pa"] / 1.0e6
    frame["model_pressure_MPa"] = frame["model_pressure_Pa"] / 1.0e6
    frame["pressure_rounding_error_MPa"] = frame["model_pressure_MPa"] - frame["mapped_pressure_MPa"]
    return frame[
        ["acoustic_power_raw", "mapped_pressure_MPa", "model_pressure_MPa", "pressure_rounding_error_MPa"]
    ].reset_index(drop=True)


def _kanthale_calibration_summary(points: pd.DataFrame, metrics: pd.DataFrame) -> pd.DataFrame:
    rows = []
    within = metrics[metrics["scope"] == "within_frequency_series"].copy()
    for (obs, series_id), group in points.groupby(["observable", "series_id"], sort=True):
        group = group.sort_values("acoustic_power_raw")
        mask = (
            np.isfinite(group["exp_raw"].to_numpy(dtype=float))
            & np.isfinite(group["model_median"].to_numpy(dtype=float))
            & (group["exp_raw"].to_numpy(dtype=float) > 0.0)
            & (group["model_median"].to_numpy(dtype=float) > 0.0)
        )
        calibration_row = group.iloc[int(np.flatnonzero(mask)[0])] if mask.any() else None
        metric = within[(within["observable"] == obs) & (within["series_id"] == series_id)]
        rows.append(
            {
                "observable": obs,
                "series_id": series_id,
                "rows": int(len(group)),
                "calibration_power_W": float(calibration_row["acoustic_power_raw"]) if calibration_row is not None else np.nan,
                "calibration_exp_raw": float(calibration_row["exp_raw"]) if calibration_row is not None else np.nan,
                "calibration_model_median": float(calibration_row["model_median"]) if calibration_row is not None else np.nan,
                "one_point_scale": float(calibration_row["model_calibration_scale"]) if calibration_row is not None else np.nan,
                "within_series_spearman": float(metric["spearman"].iloc[0]) if not metric.empty else np.nan,
                "within_series_norm_rmse": float(metric["normalized_rmse"].iloc[0]) if not metric.empty else np.nan,
                "within_series_trend_sign_accuracy": float(metric["trend_sign_accuracy"].iloc[0]) if not metric.empty else np.nan,
                "exp_peak_power_W": float(metric["peak_power_exp_W"].iloc[0]) if not metric.empty else np.nan,
                "model_peak_power_W": float(metric["peak_power_model_W"].iloc[0]) if not metric.empty else np.nan,
            }
        )
    return pd.DataFrame(rows)


def _rsc_sensitivity_compact(sensitivity: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "scl_variant",
        "correlation_type",
        "pair_mae",
        "matrix_frobenius_distance",
        "SCL_SL",
        "SCL_I3",
        "SCL_H2O2",
        "SCL_total_ROS",
    ]
    return sensitivity[cols].copy().sort_values(["correlation_type", "pair_mae"]).reset_index(drop=True)


def _rsc_summary(
    metrics: pd.DataFrame,
    envelope: pd.DataFrame,
    sensitivity: pd.DataFrame,
) -> pd.DataFrame:
    spearman = metrics[metrics["correlation_type"] == "Spearman_rho"].iloc[0]
    pearson = metrics[metrics["correlation_type"] == "Pearson_r"].iloc[0]
    env_spearman = envelope[envelope["correlation_type"] == "Spearman_rho"]
    env_pearson = envelope[envelope["correlation_type"] == "Pearson_r"]
    sens_s = sensitivity[sensitivity["correlation_type"] == "Spearman_rho"].copy()
    sens_p = sensitivity[sensitivity["correlation_type"] == "Pearson_r"].copy()
    return pd.DataFrame(
        [
            {
                "check": "RSC 2025",
                "data_level": "reported Fig. 15 summary correlations only",
                "variables": "SL, SCL, I3, H2O2, total ROS",
                "selected_display_proxy": "population_fraction_v2",
                "selection_reason": "predefined default relative s1 interfacial-ROS population fraction; all variants are reported",
                "spearman_pair_mae": float(spearman["pair_mae"]),
                "spearman_frobenius": float(spearman["matrix_frobenius_distance"]),
                "pearson_pair_mae": float(pearson["pair_mae"]),
                "pearson_frobenius": float(pearson["matrix_frobenius_distance"]),
                "spearman_proxy_variants": int(len(sens_s)),
                "spearman_pair_mae_range": f"{sens_s['pair_mae'].min():.3f}-{sens_s['pair_mae'].max():.3f}",
                "spearman_scl_envelope_inclusion": f"{int(env_spearman['included'].sum())}/{len(env_spearman)}",
                "pearson_proxy_variants": int(len(sens_p)),
                "pearson_pair_mae_range": f"{sens_p['pair_mae'].min():.3f}-{sens_p['pair_mae'].max():.3f}",
                "pearson_scl_envelope_inclusion": f"{int(env_pearson['included'].sum())}/{len(env_pearson)}",
                "interpretation": "summary-statistic correlation check, not setting-level validation of the 114 experiments",
            }
        ]
    )


def _write_markdown(
    mapping_rule: pd.DataFrame,
    freq_mapping: pd.DataFrame,
    pressure_mapping: pd.DataFrame,
    calibration: pd.DataFrame,
    rsc_summary: pd.DataFrame,
    rsc_compact: pd.DataFrame,
) -> str:
    pressure_preview = pressure_mapping.copy()
    if len(pressure_preview) > 16:
        pressure_preview = pd.concat([pressure_preview.head(8), pressure_preview.tail(8)], ignore_index=True)
    lines = [
        "# External Check Mapping Audit v1",
        "",
        "This audit documents how external literature checks are mapped to the simulated prior-world outputs. Literature values are not used for training.",
        "",
        "## Kanthale 2008 Mapping Rule",
        "",
        mapping_rule.to_markdown(index=False),
        "",
        "## Kanthale Frequency Mapping",
        "",
        freq_mapping.to_markdown(index=False),
        "",
        "## Kanthale Power-to-Pressure Mapping",
        "",
        "The full machine-readable table is stored in `results/literature/external_mapping_audit/kanthale_power_pressure_mapping.csv`. A compact preview is shown below.",
        "",
        pressure_preview.to_markdown(index=False),
        "",
        "## Kanthale One-Point Calibration Diagnostics",
        "",
        "One-point scales are diagnostics only; the primary reported trend metrics use normalized curves.",
        "",
        calibration.to_markdown(index=False),
        "",
        "## RSC 2025 Summary-Statistic Correlation Check",
        "",
        rsc_summary.to_markdown(index=False),
        "",
        "## RSC SCL Proxy Sensitivity",
        "",
        "All SCL proxies are predefined correlation-only diagnostics. They are not fitted SCL intensity heads.",
        "",
        rsc_compact.to_markdown(index=False),
        "",
    ]
    return "\n".join(lines)


def _tag_table(frame: pd.DataFrame, table_name: str) -> pd.DataFrame:
    out = frame.copy()
    out.insert(0, "table", table_name)
    return out


if __name__ == "__main__":
    main()

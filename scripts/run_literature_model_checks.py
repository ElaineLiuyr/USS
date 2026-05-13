"""Run external literature model-checking for LABP v1 outputs.

Literature data are not used for fitting here. The script maps the existing
virtual-world predictions to approximate literature coordinates, applies
normalization/one-point calibration diagnostics, and compares reported
correlation structure to model-derived correlation proxies.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.observables.scl_check import DEFAULT_SCL_PROXY_VARIANT, derive_scl_proxy_variants
from src.validation.literature_metrics import (
    correlation_matrix_distance,
    log10_floor,
    minmax_normalize,
    normalized_rmse,
    one_point_scale,
    spearman_corr,
    trend_sign_accuracy,
)


OBSERVABLES = {
    "SL": {
        "exp_raw": "SL_raw",
        "exp_norm": "SL_norm",
        "model": "Y_SL",
        "figure": "Fig. 1",
        "label": "SL",
    },
    "H2O2": {
        "exp_raw": "H2O2_raw",
        "exp_norm": "H2O2_norm",
        "model": "Y_H2O2",
        "figure": "Fig. 2",
        "label": "H2O2",
    },
}

RSC_VARIABLES = ["SL_intensity", "SCL_intensity", "I3_yield", "H2O2_yield", "total_ROS_yield"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--virtual-world-dir", default="data/virtual_worlds/population_prior_v1_2k")
    parser.add_argument("--kanthale-csv", default="data/literature/kanthale_2008.csv")
    parser.add_argument(
        "--rsc-correlation-csv",
        default="data/literature/extracted/rsc_2025_reported_correlations.csv",
    )
    parser.add_argument("--juretic-csv", default="data/literature/juretic_2015.csv")
    parser.add_argument("--kanthale-reactor", default="standing_wave")
    parser.add_argument("--scl-variant", default=DEFAULT_SCL_PROXY_VARIANT)
    parser.add_argument("--outdir", default="results/literature")
    parser.add_argument("--figdir", default="figures/draft")
    args = parser.parse_args()

    outdir = ROOT / args.outdir
    figdir = ROOT / args.figdir
    outdir.mkdir(parents=True, exist_ok=True)
    figdir.mkdir(parents=True, exist_ok=True)

    virtual = _load_virtual_worlds(ROOT / args.virtual_world_dir)

    kanthale_dir = outdir / "kanthale"
    rsc_dir = outdir / "rsc_2025"
    juretic_dir = outdir / "juretic"
    for path in [kanthale_dir, rsc_dir, juretic_dir]:
        path.mkdir(parents=True, exist_ok=True)

    kanthale_points, kanthale_metrics = run_kanthale_check(
        literature_path=ROOT / args.kanthale_csv,
        virtual_macro=virtual["macro"],
        reactor_type=args.kanthale_reactor,
        outdir=kanthale_dir,
    )
    rsc_results = run_rsc_correlation_check(
        correlation_path=ROOT / args.rsc_correlation_csv,
        virtual_macro=virtual["macro"],
        virtual_states=virtual["states"],
        virtual_radius=virtual["radius"],
        scl_variant=args.scl_variant,
        outdir=rsc_dir,
    )
    juretic_results = run_juretic_check(ROOT / args.juretic_csv, juretic_dir, figdir=figdir)

    figure_png = figdir / "Fig7_external_literature_checks_v1.png"
    figure_pdf = figdir / "Fig7_external_literature_checks_v1.pdf"
    plot_external_figure(
        kanthale_points=kanthale_points,
        juretic_points=juretic_results["points"],
        juretic_binned=juretic_results["binned"],
        rsc_reported_spearman=rsc_results["reported_matrices"]["Spearman_rho"],
        rsc_model_spearman=rsc_results["model_matrices"]["Spearman_rho"],
        rsc_metrics=rsc_results["metrics"],
        rsc_sensitivity=rsc_results["sensitivity"],
        scl_variant=args.scl_variant,
        path_png=figure_png,
        path_pdf=figure_pdf,
    )

    summary = write_summary(
        outdir=outdir,
        kanthale_metrics=kanthale_metrics,
        rsc_metrics=rsc_results["metrics"],
        rsc_sensitivity=rsc_results["sensitivity"],
        scl_variant=args.scl_variant,
        juretic_metrics=juretic_results["metrics"],
        juretic_flow_metrics=juretic_results["flow_metrics"],
        figure_png=figure_png,
        juretic_flow_png=juretic_results["flow_figure_png"],
    )
    print(summary)
    print(f"Wrote {outdir}")
    print(f"Wrote {figure_png}")


def _load_virtual_worlds(path: Path) -> dict[str, pd.DataFrame]:
    return {
        "macro": pd.read_csv(path / "macro_observables.csv"),
        "states": pd.read_csv(path / "latent_state_decomposition.csv"),
        "radius": pd.read_csv(path / "radius_state_decomposition.csv"),
    }


def run_kanthale_check(
    literature_path: Path,
    virtual_macro: pd.DataFrame,
    reactor_type: str,
    outdir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    literature = pd.read_csv(literature_path)
    model = virtual_macro[virtual_macro["reactor_type"] == reactor_type].copy()
    if model.empty:
        raise ValueError(f"No virtual worlds found for reactor_type={reactor_type!r}")

    model_freqs = np.sort(model["frequency_Hz"].unique())
    model_pressures = np.sort(model["pressure_Pa"].unique())
    power_min = float(literature["acoustic_power_raw"].min())
    power_max = float(literature["acoustic_power_raw"].max())

    rows = []
    for obs_name, spec in OBSERVABLES.items():
        subset = literature[literature["figure"] == spec["figure"]].copy()
        subset = subset[pd.to_numeric(subset[spec["exp_norm"]], errors="coerce").notna()].copy()
        for _, row in subset.iterrows():
            mapped_pressure = _map_power_to_pressure(
                float(row["acoustic_power_raw"]),
                power_min=power_min,
                power_max=power_max,
                pressure_min=float(model_pressures.min()),
                pressure_max=float(model_pressures.max()),
            )
            nearest_freq = _nearest(model_freqs, float(row["frequency_Hz"]))
            nearest_pressure = _nearest(model_pressures, mapped_pressure)
            group = model[(model["frequency_Hz"] == nearest_freq) & (model["pressure_Pa"] == nearest_pressure)]
            values = group[spec["model"]].to_numpy(dtype=float)
            rows.append(
                {
                    "observable": obs_name,
                    "series_id": row["series_id"],
                    "frequency_Hz": float(row["frequency_Hz"]),
                    "acoustic_power_raw": float(row["acoustic_power_raw"]),
                    "exp_raw": float(row[spec["exp_raw"]]) if pd.notna(row[spec["exp_raw"]]) else np.nan,
                    "exp_norm_global": float(row[spec["exp_norm"]]),
                    "model_frequency_Hz": nearest_freq,
                    "mapped_pressure_Pa": mapped_pressure,
                    "model_pressure_Pa": nearest_pressure,
                    "model_reactor_type": reactor_type,
                    "model_median": float(np.median(values)),
                    "model_q10": float(np.quantile(values, 0.1)),
                    "model_q90": float(np.quantile(values, 0.9)),
                }
            )
    points = pd.DataFrame(rows)
    points = _add_kanthale_normalizations(points)
    metrics = _kanthale_metrics(points)

    points.to_csv(outdir / "kanthale_model_check_points.csv", index=False)
    metrics.to_csv(outdir / "kanthale_model_check_metrics.csv", index=False)
    _write_kanthale_notes(outdir / "notes.md", reactor_type, metrics)
    return points, metrics


def _map_power_to_pressure(
    power: float,
    power_min: float,
    power_max: float,
    pressure_min: float,
    pressure_max: float,
) -> float:
    if np.isclose(power_max, power_min):
        return pressure_min
    fraction = (power - power_min) / (power_max - power_min)
    return float(pressure_min + np.clip(fraction, 0.0, 1.0) * (pressure_max - pressure_min))


def _nearest(values: np.ndarray, target: float) -> float:
    values = np.asarray(values, dtype=float)
    return float(values[np.argmin(np.abs(values - target))])


def _add_kanthale_normalizations(points: pd.DataFrame) -> pd.DataFrame:
    points = points.copy()
    points["model_norm_global"] = np.nan
    points["exp_norm_series"] = np.nan
    points["model_norm_series"] = np.nan
    points["model_calibration_scale"] = np.nan
    points["model_one_point_calibrated"] = np.nan

    for obs, obs_group in points.groupby("observable"):
        idx = obs_group.index
        model_log = log10_floor(obs_group["model_median"])
        points.loc[idx, "model_log10"] = model_log
        points.loc[idx, "model_norm_global"] = minmax_normalize(model_log)
        for series_id, group in obs_group.groupby("series_id"):
            series_idx = group.index
            series_log = points.loc[series_idx, "model_log10"]
            points.loc[series_idx, "exp_norm_series"] = minmax_normalize(group["exp_norm_global"])
            points.loc[series_idx, "model_norm_series"] = minmax_normalize(series_log)
            scale = one_point_scale(group["exp_raw"], group["model_median"])
            points.loc[series_idx, "model_calibration_scale"] = scale
            points.loc[series_idx, "model_one_point_calibrated"] = group["model_median"].to_numpy(dtype=float) * scale
    return points


def _kanthale_metrics(points: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for obs, group in points.groupby("observable"):
        rows.append(
            {
                "observable": obs,
                "scope": "global_observable",
                "series_id": "all",
                "rows": int(len(group)),
                "spearman": spearman_corr(group["exp_norm_global"], group["model_norm_global"]),
                "normalized_rmse": normalized_rmse(group["exp_norm_global"], group["model_norm_global"]),
                "trend_sign_accuracy": np.nan,
                "peak_power_exp_W": float(group.loc[group["exp_norm_global"].idxmax(), "acoustic_power_raw"]),
                "peak_power_model_W": float(group.loc[group["model_norm_global"].idxmax(), "acoustic_power_raw"]),
            }
        )
        for series_id, series in group.groupby("series_id"):
            rows.append(
                {
                    "observable": obs,
                    "scope": "within_frequency_series",
                    "series_id": series_id,
                    "rows": int(len(series)),
                    "spearman": spearman_corr(series["exp_norm_series"], series["model_norm_series"]),
                    "normalized_rmse": normalized_rmse(series["exp_norm_series"], series["model_norm_series"]),
                    "trend_sign_accuracy": trend_sign_accuracy(
                        series["acoustic_power_raw"],
                        series["exp_norm_series"],
                        series["model_norm_series"],
                    ),
                    "peak_power_exp_W": float(series.loc[series["exp_norm_series"].idxmax(), "acoustic_power_raw"]),
                    "peak_power_model_W": float(series.loc[series["model_norm_series"].idxmax(), "acoustic_power_raw"]),
                }
            )
    return pd.DataFrame(rows)


def _write_kanthale_notes(path: Path, reactor_type: str, metrics: pd.DataFrame) -> None:
    global_rows = metrics[metrics["scope"] == "global_observable"]
    lines = [
        "# Kanthale 2008 Model Check",
        "",
        f"- Literature points are approximate digitizations and are not used for training.",
        f"- Reported acoustic power is linearly mapped to the virtual-world pressure grid; primary reactor proxy: `{reactor_type}`.",
        "- Mapping rule: `P_map = P_min + clip((W-W_min)/(W_max-W_min),0,1)*(P_max-P_min)`, followed by nearest-neighbor selection on the simulated pressure grid.",
        "- For the current audit, `W_min=2.4 W`, `W_max=29 W`, `P_min=0.12 MPa`, `P_max=0.80 MPa`, and the pressure grid is `[0.12, 0.20, 0.35, 0.50, 0.65, 0.80] MPa`.",
        "- Literature frequencies are mapped to the nearest simulated frequencies: 213->150 kHz, 355->300 kHz, 647->500 kHz, and 1056->1000 kHz.",
        "- One-point calibration is reported only as a raw-scale diagnostic. It uses one scale per observable-frequency series from the first finite positive experimental/model pair in ascending digitized power order.",
        "- Metrics are therefore trend/model-check diagnostics, not absolute acoustic calibration.",
        "- Full mapping and calibration tables are stored in `results/literature/external_mapping_audit/` and `manuscript/supplementary_tables/external_check_mapping_audit_v1.*`.",
        "",
        "## Global normalized metrics",
        "",
        global_rows.to_markdown(index=False),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def run_rsc_correlation_check(
    correlation_path: Path,
    virtual_macro: pd.DataFrame,
    virtual_states: pd.DataFrame,
    virtual_radius: pd.DataFrame,
    scl_variant: str,
    outdir: Path,
) -> dict[str, object]:
    reported_pairs = pd.read_csv(correlation_path)
    scl_variants = derive_scl_proxy_variants(
        states=virtual_states,
        macro=virtual_macro,
        radius=virtual_radius,
    )
    model_variables = _model_rsc_variables(virtual_macro, scl_variants, scl_variant=scl_variant)

    model_matrices = {}
    reported_matrices = {}
    comparison_rows = []
    metrics_rows = []
    for corr_type, method in [("Pearson_r", "pearson"), ("Spearman_rho", "spearman")]:
        model_matrix = model_variables[RSC_VARIABLES].corr(method=method)
        reported_matrix = _reported_correlation_matrix(reported_pairs, corr_type)
        model_matrices[corr_type] = model_matrix
        reported_matrices[corr_type] = reported_matrix
        model_matrix.to_csv(outdir / f"model_{corr_type}_matrix.csv")
        reported_matrix.to_csv(outdir / f"reported_{corr_type}_matrix.csv")

        for _, row in reported_pairs[reported_pairs["correlation_type"] == corr_type].iterrows():
            x = row["variable_x"]
            y = row["variable_y"]
            model_value = float(model_matrix.loc[x, y])
            reported_value = float(row["value"])
            comparison_rows.append(
                {
                    "correlation_type": corr_type,
                    "variable_x": x,
                    "variable_y": y,
                    "reported_value": reported_value,
                    "model_value": model_value,
                    "abs_error": abs(model_value - reported_value),
                }
            )
        distance = correlation_matrix_distance(model_matrix, reported_matrix, RSC_VARIABLES)
        pair_frame = pd.DataFrame([row for row in comparison_rows if row["correlation_type"] == corr_type])
        metrics_rows.append(
            {
                "correlation_type": corr_type,
                "pair_count": int(len(pair_frame)),
                "pair_mae": float(pair_frame["abs_error"].mean()),
                "pair_rmse": float(np.sqrt(np.mean(pair_frame["abs_error"].to_numpy(dtype=float) ** 2))),
                **distance,
            }
        )

    comparison = pd.DataFrame(comparison_rows)
    metrics = pd.DataFrame(metrics_rows)
    sensitivity = _rsc_scl_proxy_sensitivity(reported_pairs, virtual_macro, scl_variants)
    scl_variants.to_csv(outdir / "scl_proxy_variants.csv", index=False)
    sensitivity.to_csv(outdir / "scl_proxy_sensitivity.csv", index=False)
    model_variables.to_csv(outdir / "model_rsc_proxy_variables.csv", index=False)
    comparison.to_csv(outdir / "correlation_pair_comparison.csv", index=False)
    metrics.to_csv(outdir / "correlation_metrics.csv", index=False)
    _write_rsc_notes(outdir / "notes.md", metrics, comparison, sensitivity, scl_variant)
    return {
        "model_variables": model_variables,
        "model_matrices": model_matrices,
        "reported_matrices": reported_matrices,
        "comparison": comparison,
        "metrics": metrics,
        "sensitivity": sensitivity,
    }


def _model_rsc_variables(virtual_macro: pd.DataFrame, scl_variants: pd.DataFrame, scl_variant: str) -> pd.DataFrame:
    keys = ["condition_id", "world_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]
    if scl_variant not in scl_variants.columns:
        available = [col for col in scl_variants.columns if col not in keys]
        raise ValueError(f"Unknown SCL variant {scl_variant!r}; available variants: {available}")
    scl = scl_variants[keys + [scl_variant]].rename(columns={scl_variant: "Y_SCL_proxy"})
    frame = virtual_macro[keys + ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]].merge(scl, on=keys, how="left")
    frame["Y_SCL_proxy"] = frame["Y_SCL_proxy"].fillna(0.0)

    out = frame[keys].copy()
    out["SL_intensity"] = log10_floor(frame["Y_SL"])
    out["SCL_intensity"] = log10_floor(frame["Y_SCL_proxy"])
    out["I3_yield"] = log10_floor(frame["Y_KI"])
    out["H2O2_yield"] = log10_floor(frame["Y_H2O2"])
    ros_total = frame["Y_OH"].clip(lower=0.0) + frame["Y_H2O2"].clip(lower=0.0) + frame["Y_KI"].clip(lower=0.0)
    out["total_ROS_yield"] = log10_floor(ros_total)
    return out


def _rsc_scl_proxy_sensitivity(
    reported_pairs: pd.DataFrame,
    virtual_macro: pd.DataFrame,
    scl_variants: pd.DataFrame,
) -> pd.DataFrame:
    keys = ["condition_id", "world_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]
    variant_cols = [col for col in scl_variants.columns if col not in keys]
    rows = []
    for variant in variant_cols:
        variables = _model_rsc_variables(virtual_macro, scl_variants, scl_variant=variant)
        for corr_type, method in [("Pearson_r", "pearson"), ("Spearman_rho", "spearman")]:
            matrix = variables[RSC_VARIABLES].corr(method=method)
            reported = _reported_correlation_matrix(reported_pairs, corr_type)
            comparison = _pairwise_correlation_comparison(reported_pairs, matrix, corr_type)
            distance = correlation_matrix_distance(matrix, reported, RSC_VARIABLES)
            rows.append(
                {
                    "scl_variant": variant,
                    "correlation_type": corr_type,
                    "pair_mae": float(comparison["abs_error"].mean()),
                    "pair_rmse": float(np.sqrt(np.mean(comparison["abs_error"].to_numpy(dtype=float) ** 2))),
                    "SCL_SL": float(matrix.loc["SCL_intensity", "SL_intensity"]),
                    "SCL_I3": float(matrix.loc["SCL_intensity", "I3_yield"]),
                    "SCL_H2O2": float(matrix.loc["SCL_intensity", "H2O2_yield"]),
                    "SCL_total_ROS": float(matrix.loc["SCL_intensity", "total_ROS_yield"]),
                    **distance,
                }
            )
    return pd.DataFrame(rows).sort_values(["correlation_type", "pair_mae"]).reset_index(drop=True)


def _pairwise_correlation_comparison(
    reported_pairs: pd.DataFrame,
    model_matrix: pd.DataFrame,
    corr_type: str,
) -> pd.DataFrame:
    rows = []
    for _, row in reported_pairs[reported_pairs["correlation_type"] == corr_type].iterrows():
        model_value = float(model_matrix.loc[row["variable_x"], row["variable_y"]])
        reported_value = float(row["value"])
        rows.append(
            {
                "variable_x": row["variable_x"],
                "variable_y": row["variable_y"],
                "reported_value": reported_value,
                "model_value": model_value,
                "abs_error": abs(model_value - reported_value),
            }
        )
    return pd.DataFrame(rows)


def _reported_correlation_matrix(reported_pairs: pd.DataFrame, corr_type: str) -> pd.DataFrame:
    matrix = pd.DataFrame(np.eye(len(RSC_VARIABLES)), index=RSC_VARIABLES, columns=RSC_VARIABLES)
    for _, row in reported_pairs[reported_pairs["correlation_type"] == corr_type].iterrows():
        x = row["variable_x"]
        y = row["variable_y"]
        value = float(row["value"])
        matrix.loc[x, y] = value
        matrix.loc[y, x] = value
    return matrix


def _write_rsc_notes(
    path: Path,
    metrics: pd.DataFrame,
    comparison: pd.DataFrame,
    sensitivity: pd.DataFrame,
    scl_variant: str,
) -> None:
    weak_scl = comparison[
        (comparison["correlation_type"] == "Spearman_rho")
        & (comparison["variable_x"].eq("SCL_intensity") | comparison["variable_y"].eq("SCL_intensity"))
    ].copy()
    lines = [
        "# RSC 2025 Correlation Model Check",
        "",
        "- Reported correlations are manually transcribed from Fig. 15.",
        "- This is a summary-statistic correlation check, not a setting-level validation of the 114 experimental settings.",
        f"- Model variables use log10 virtual-world observables; selected SCL proxy variant: `{scl_variant}`.",
        "- The selected display proxy is the predefined default relative s1 interfacial-ROS population fraction; all predefined SCL variants are reported below.",
        "- SCL variants are diagnostic proxies derived from interfacial state/radius information and are not trained quantitative heads.",
        "- This check targets correlation structure, not absolute SCL intensity.",
        "- Full proxy sensitivity and proxy-envelope tables are stored in `results/literature/rsc_2025/` and `manuscript/supplementary_tables/external_check_mapping_audit_v1.*`.",
        "",
        "## Metrics",
        "",
        metrics.to_markdown(index=False),
        "",
        "## SCL Spearman comparison",
        "",
        weak_scl.to_markdown(index=False),
        "",
        "## SCL proxy sensitivity",
        "",
        sensitivity.to_markdown(index=False),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def run_juretic_check(juretic_path: Path, outdir: Path, figdir: Path | None = None) -> dict[str, object]:
    outdir.mkdir(parents=True, exist_ok=True)
    if not juretic_path.exists():
        all_points = pd.DataFrame()
    else:
        all_points = pd.read_csv(juretic_path)
    if all_points.empty:
        fig9_points = pd.DataFrame()
        fig6_points = pd.DataFrame()
        metrics = pd.DataFrame([{"metric": "status", "value": "pending_digitization"}])
        binned = pd.DataFrame()
        flow_metrics = pd.DataFrame([{"metric": "status", "value": "pending_digitization"}])
        flow_pivot = pd.DataFrame()
    else:
        all_points = all_points.copy()
        for column in ["energy_density_raw", "OH_TA_raw", "amplitude_um", "flow_rate_L_min", "residence_time_s"]:
            all_points[column] = pd.to_numeric(all_points[column], errors="coerce")
        fig9_points = all_points[
            all_points["figure"].eq("Fig. 9")
            & all_points["energy_density_raw"].notna()
            & all_points["OH_TA_raw"].notna()
        ].copy()
        fig6_points = all_points[
            all_points["figure"].eq("Fig. 6")
            & all_points["amplitude_um"].notna()
            & all_points["flow_rate_L_min"].notna()
            & all_points["OH_TA_raw"].notna()
        ].copy()
        fig6_points, flow_metrics, flow_pivot = _juretic_flow_rate_analysis(fig6_points)
        metrics = pd.concat([_juretic_metrics(fig9_points), flow_metrics], ignore_index=True)
        binned = _juretic_binned(fig9_points)

    all_check_points = pd.concat([fig9_points, fig6_points], ignore_index=True, sort=False)
    all_check_points.to_csv(outdir / "juretic_model_check_points.csv", index=False)
    fig9_points.to_csv(outdir / "juretic_fig9_energy_points.csv", index=False)
    fig6_points.to_csv(outdir / "juretic_fig6_flow_points.csv", index=False)
    metrics.to_csv(outdir / "juretic_model_check_metrics.csv", index=False)
    binned.to_csv(outdir / "juretic_energy_bin_comparison.csv", index=False)
    flow_metrics.to_csv(outdir / "juretic_flow_rate_metrics.csv", index=False)
    flow_pivot.to_csv(outdir / "juretic_flow_rate_pivot.csv", index=False)

    flow_figure_png: Path | None = None
    flow_figure_pdf: Path | None = None
    if figdir is not None:
        flow_figure_png = figdir / "juretic_fig6_flow_rate_rtd_proxy_v1.png"
        flow_figure_pdf = figdir / "juretic_fig6_flow_rate_rtd_proxy_v1.pdf"
        _plot_juretic_flow_rate_figure(fig6_points, flow_metrics, flow_figure_png, flow_figure_pdf)

    _write_juretic_notes(
        outdir / "notes.md",
        fig9_points=fig9_points,
        metrics=metrics,
        binned=binned,
        fig6_points=fig6_points,
        flow_metrics=flow_metrics,
        flow_pivot=flow_pivot,
        flow_figure_png=flow_figure_png,
    )
    return {
        "points": fig9_points,
        "all_points": all_check_points,
        "metrics": metrics,
        "binned": binned,
        "flow_points": fig6_points,
        "flow_metrics": flow_metrics,
        "flow_pivot": flow_pivot,
        "flow_figure_png": flow_figure_png,
        "flow_figure_pdf": flow_figure_pdf,
    }


def _juretic_metrics(points: pd.DataFrame) -> pd.DataFrame:
    rows = []
    if points.empty:
        return pd.DataFrame([{"metric": "status", "value": "pending_digitization"}])
    for mode, group in points.groupby("reactor_mode"):
        rows.extend(
            [
                {"metric": "rows", "reactor_mode": mode, "value": float(len(group))},
                {"metric": "median_OH_TA_nmol_L", "reactor_mode": mode, "value": float(group["OH_TA_raw"].median())},
                {"metric": "max_OH_TA_nmol_L", "reactor_mode": mode, "value": float(group["OH_TA_raw"].max())},
                {
                    "metric": "spearman_energy_vs_OH",
                    "reactor_mode": mode,
                    "value": spearman_corr(group["energy_density_raw"], group["OH_TA_raw"]),
                },
            ]
        )
    batch = points[points["reactor_mode"].str.contains("batch", na=False)]
    flow = points[points["reactor_mode"].eq("continuous_flow")]
    if not batch.empty and not flow.empty:
        rows.extend(
            [
                {
                    "metric": "batch_to_flow_median_OH_ratio",
                    "reactor_mode": "batch_vs_flow",
                    "value": float(batch["OH_TA_raw"].median() / max(flow["OH_TA_raw"].median(), 1.0e-300)),
                },
                {
                    "metric": "batch_to_flow_max_OH_ratio",
                    "reactor_mode": "batch_vs_flow",
                    "value": float(batch["OH_TA_raw"].max() / max(flow["OH_TA_raw"].max(), 1.0e-300)),
                },
            ]
        )
    binned = _juretic_binned(points)
    if not binned.empty:
        rows.append(
            {
                "metric": "same_energy_bin_batch_gt_flow_fraction",
                "reactor_mode": "batch_vs_flow",
                "value": float((binned["batch_gt_flow"]).mean()),
            }
        )
    return pd.DataFrame(rows)


def _juretic_flow_rate_analysis(points: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if points.empty:
        metrics = pd.DataFrame([{"metric": "status", "scope": "fig6_flow_rate", "value": "pending_digitization"}])
        return points.copy(), metrics, pd.DataFrame()

    work = points.copy()
    work["residence_proxy_min_per_L"] = 1.0 / work["flow_rate_L_min"].clip(lower=1.0e-300)
    work = work.sort_values(["amplitude_um", "flow_rate_L_min"]).reset_index(drop=True)

    rows = [
        {
            "metric": "rows",
            "scope": "fig6_flow_rate",
            "reactor_mode": "continuous_flow",
            "amplitude_um": np.nan,
            "flow_rate_L_min": np.nan,
            "value": float(len(work)),
        },
        {
            "metric": "spearman_flow_rate_vs_OH_global",
            "scope": "fig6_flow_rate",
            "reactor_mode": "continuous_flow",
            "amplitude_um": np.nan,
            "flow_rate_L_min": np.nan,
            "value": spearman_corr(work["flow_rate_L_min"], work["OH_TA_raw"]),
        },
        {
            "metric": "spearman_residence_proxy_vs_OH_global",
            "scope": "fig6_flow_rate",
            "reactor_mode": "continuous_flow",
            "amplitude_um": np.nan,
            "flow_rate_L_min": np.nan,
            "value": spearman_corr(work["residence_proxy_min_per_L"], work["OH_TA_raw"]),
        },
    ]

    pair_count = 0
    low_flow_wins = 0
    for amplitude, group in work.groupby("amplitude_um"):
        group = group.sort_values("flow_rate_L_min")
        rows.extend(
            [
                {
                    "metric": "spearman_flow_rate_vs_OH_by_amplitude",
                    "scope": "fig6_flow_rate",
                    "reactor_mode": "continuous_flow",
                    "amplitude_um": float(amplitude),
                    "flow_rate_L_min": np.nan,
                    "value": spearman_corr(group["flow_rate_L_min"], group["OH_TA_raw"]),
                },
                {
                    "metric": "spearman_residence_proxy_vs_OH_by_amplitude",
                    "scope": "fig6_flow_rate",
                    "reactor_mode": "continuous_flow",
                    "amplitude_um": float(amplitude),
                    "flow_rate_L_min": np.nan,
                    "value": spearman_corr(group["residence_proxy_min_per_L"], group["OH_TA_raw"]),
                },
            ]
        )
        values = group[["flow_rate_L_min", "OH_TA_raw"]].to_numpy(dtype=float)
        for i in range(len(values)):
            for j in range(i + 1, len(values)):
                pair_count += 1
                low_flow_wins += int(values[i, 1] > values[j, 1])

    rows.extend(
        [
            {
                "metric": "low_flow_gt_high_flow_pair_fraction",
                "scope": "fig6_flow_rate",
                "reactor_mode": "continuous_flow",
                "amplitude_um": np.nan,
                "flow_rate_L_min": np.nan,
                "value": float(low_flow_wins / pair_count) if pair_count else np.nan,
            },
            {
                "metric": "low_flow_pair_count",
                "scope": "fig6_flow_rate",
                "reactor_mode": "continuous_flow",
                "amplitude_um": np.nan,
                "flow_rate_L_min": np.nan,
                "value": float(pair_count),
            },
        ]
    )

    for flow_rate, group in work.groupby("flow_rate_L_min"):
        peak = group.loc[group["OH_TA_raw"].idxmax()]
        rows.extend(
            [
                {
                    "metric": "peak_amplitude_um_by_flow_rate",
                    "scope": "fig6_flow_rate",
                    "reactor_mode": "continuous_flow",
                    "amplitude_um": np.nan,
                    "flow_rate_L_min": float(flow_rate),
                    "value": float(peak["amplitude_um"]),
                },
                {
                    "metric": "max_OH_TA_nmol_L_by_flow_rate",
                    "scope": "fig6_flow_rate",
                    "reactor_mode": "continuous_flow",
                    "amplitude_um": np.nan,
                    "flow_rate_L_min": float(flow_rate),
                    "value": float(peak["OH_TA_raw"]),
                },
            ]
        )

    pivot = (
        work.pivot_table(index="amplitude_um", columns="flow_rate_L_min", values="OH_TA_raw", aggfunc="mean")
        .reset_index()
        .sort_values("amplitude_um")
    )
    renamed = {"amplitude_um": "amplitude_um"}
    for column in pivot.columns:
        if column == "amplitude_um":
            continue
        renamed[column] = f"flow_{float(column):g}_L_min_OH_TA_nmol_L".replace(".", "p")
    pivot = pivot.rename(columns=renamed)
    return work, pd.DataFrame(rows), pivot


def _juretic_binned(points: pd.DataFrame) -> pd.DataFrame:
    if points.empty:
        return pd.DataFrame()
    bins = [0.0, 50.0, 100.0, 150.0, 250.0, 350.0]
    labels = ["0-50", "50-100", "100-150", "150-250", "250-350"]
    work = points.copy()
    work["energy_bin"] = pd.cut(work["energy_density_raw"], bins=bins, labels=labels, include_lowest=True, right=False)
    pivot = (
        work.groupby(["energy_bin", "reactor_mode"], observed=False)["OH_TA_raw"]
        .median()
        .unstack("reactor_mode")
        .reset_index()
    )
    if "batch_small_35mL" not in pivot or "continuous_flow" not in pivot:
        return pd.DataFrame()
    out = pivot.dropna(subset=["batch_small_35mL", "continuous_flow"]).copy()
    out = out.rename(columns={"batch_small_35mL": "batch_median_OH_TA", "continuous_flow": "flow_median_OH_TA"})
    out["batch_to_flow_ratio"] = out["batch_median_OH_TA"] / out["flow_median_OH_TA"].clip(lower=1.0e-300)
    out["batch_gt_flow"] = out["batch_median_OH_TA"] > out["flow_median_OH_TA"]
    return out


def _write_juretic_notes(
    path: Path,
    fig9_points: pd.DataFrame,
    metrics: pd.DataFrame,
    binned: pd.DataFrame,
    fig6_points: pd.DataFrame,
    flow_metrics: pd.DataFrame,
    flow_pivot: pd.DataFrame,
    flow_figure_png: Path | None,
) -> None:
    flow_figure_line = (
        f"- Flow-rate/residence proxy figure: `{flow_figure_png.relative_to(ROOT)}`."
        if flow_figure_png is not None
        else "- Flow-rate/residence proxy figure was not requested."
    )
    lines = [
        "# Juretic 2015 Batch/Flow OH Model Check",
        "",
        "- Points are approximate visual digitizations from Fig. 9 and Fig. 6.",
        "- This check targets the external trend that batch systems produce higher 2-HTA/OH signal than continuous-flow systems at comparable energy density.",
        "- Fig. 6 is used as a residence-time proxy check because lower volumetric flow rate implies longer residence in the continuous chamber.",
        "- This is still not a calibrated RTD flow-head validation because point-level residence-time distributions are not reported.",
        flow_figure_line,
        "",
        "## Fig. 9 points",
        "",
        f"- Digitized rows: {len(fig9_points)}.",
        "",
        "## Metrics",
        "",
        metrics.to_markdown(index=False),
        "",
        "## Same-energy-bin comparison",
        "",
        binned.to_markdown(index=False) if not binned.empty else "No paired bins available.",
        "",
        "## Fig. 6 flow-rate/residence proxy",
        "",
        f"- Digitized rows: {len(fig6_points)}.",
        "",
        flow_metrics.to_markdown(index=False),
        "",
        "## Fig. 6 OH by amplitude and flow rate",
        "",
        flow_pivot.to_markdown(index=False) if not flow_pivot.empty else "No Fig. 6 pivot available.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _plot_juretic_flow_rate_figure(
    points: pd.DataFrame,
    metrics: pd.DataFrame,
    path_png: Path,
    path_pdf: Path,
) -> None:
    path_png.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2), constrained_layout=True)
    if points.empty:
        for ax in axes:
            ax.text(0.5, 0.5, "pending digitization", ha="center", va="center", transform=ax.transAxes)
            ax.set_axis_off()
        fig.savefig(path_png, dpi=220)
        fig.savefig(path_pdf)
        plt.close(fig)
        return

    flow_values = sorted(points["flow_rate_L_min"].unique())
    colors = plt.cm.viridis(np.linspace(0.12, 0.88, len(flow_values)))
    for color, flow_rate in zip(colors, flow_values, strict=True):
        group = points[points["flow_rate_L_min"] == flow_rate].sort_values("amplitude_um")
        axes[0].plot(
            group["amplitude_um"],
            group["OH_TA_raw"],
            marker="o",
            linewidth=1.8,
            color=color,
            label=f"{flow_rate:g} L/min",
        )
    axes[0].set_title("Juretic Fig. 6 continuous-flow OH")
    axes[0].set_xlabel("amplitude (um)")
    axes[0].set_ylabel("2-HTA (nmol/L)")
    axes[0].grid(True, alpha=0.25)
    axes[0].legend(title="flow rate", fontsize=8, title_fontsize=8, frameon=False)

    amplitude_values = sorted(points["amplitude_um"].unique())
    amp_colors = plt.cm.plasma(np.linspace(0.14, 0.86, len(amplitude_values)))
    for color, amplitude in zip(amp_colors, amplitude_values, strict=True):
        group = points[points["amplitude_um"] == amplitude].sort_values("residence_proxy_min_per_L")
        axes[1].plot(
            group["residence_proxy_min_per_L"],
            group["OH_TA_raw"],
            marker="s",
            linewidth=1.4,
            color=color,
            label=f"{amplitude:g} um",
        )
    fraction = _metric_value(metrics, "low_flow_gt_high_flow_pair_fraction")
    pair_count = _metric_value(metrics, "low_flow_pair_count")
    axes[1].set_title("Residence proxy ordering")
    axes[1].set_xlabel("1 / flow rate (min/L)")
    axes[1].set_ylabel("2-HTA (nmol/L)")
    axes[1].grid(True, alpha=0.25)
    axes[1].legend(title="amplitude", fontsize=8, title_fontsize=8, frameon=False)
    if np.isfinite(fraction):
        axes[1].text(
            0.03,
            0.96,
            f"lower flow higher OH: {fraction:.2f}\npaired comparisons: {int(pair_count)}",
            transform=axes[1].transAxes,
            va="top",
            fontsize=8,
        )

    fig.suptitle("Juretic 2015 flow-rate / residence-time proxy check", fontsize=13)
    fig.savefig(path_png, dpi=220)
    fig.savefig(path_pdf)
    plt.close(fig)


def _metric_value(metrics: pd.DataFrame, metric: str) -> float:
    row = metrics[metrics["metric"] == metric]
    if row.empty:
        return np.nan
    return float(pd.to_numeric(row.iloc[0]["value"], errors="coerce"))


def plot_external_figure(
    kanthale_points: pd.DataFrame,
    juretic_points: pd.DataFrame,
    juretic_binned: pd.DataFrame,
    rsc_reported_spearman: pd.DataFrame,
    rsc_model_spearman: pd.DataFrame,
    rsc_metrics: pd.DataFrame,
    rsc_sensitivity: pd.DataFrame,
    scl_variant: str,
    path_png: Path,
    path_pdf: Path,
) -> None:
    path_png.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 3, figsize=(17, 8.7), constrained_layout=True)
    colors = {
        "213_kHz": "#3267a8",
        "355_kHz": "#2f8f5b",
        "647_kHz": "#b37a2a",
        "1056_kHz": "#8e4f9e",
    }
    _plot_kanthale_panel(axes[0, 0], kanthale_points, "SL", colors, "A  Kanthale SL trend")
    _plot_kanthale_panel(axes[0, 1], kanthale_points, "H2O2", colors, "B  Kanthale H2O2 trend")
    _plot_juretic_panel(axes[0, 2], juretic_points, juretic_binned)
    _plot_corr_heatmap(axes[1, 0], rsc_reported_spearman, "D  RSC reported Spearman")
    spearman_metric = rsc_metrics[rsc_metrics["correlation_type"] == "Spearman_rho"].iloc[0]
    _plot_corr_heatmap(
        axes[1, 1],
        rsc_model_spearman,
        f"E  LABP proxy Spearman\n{scl_variant}, Dcorr={spearman_metric['matrix_frobenius_distance']:.2f}",
    )
    _plot_scl_sensitivity_panel(axes[1, 2], rsc_sensitivity)
    fig.suptitle("External literature model-checking", fontsize=14)
    fig.savefig(path_png, dpi=220)
    fig.savefig(path_pdf)
    plt.close(fig)


def _plot_kanthale_panel(ax: plt.Axes, points: pd.DataFrame, observable: str, colors: dict[str, str], title: str) -> None:
    subset = points[points["observable"] == observable]
    for series_id, group in subset.groupby("series_id"):
        group = group.sort_values("acoustic_power_raw")
        color = colors.get(series_id, "#555555")
        label = series_id.replace("_", " ")
        ax.plot(
            group["acoustic_power_raw"],
            group["exp_norm_global"],
            marker="o",
            linestyle="-",
            color=color,
            label=f"{label} exp",
            alpha=0.95,
        )
        ax.plot(
            group["acoustic_power_raw"],
            group["model_norm_global"],
            marker="s",
            linestyle="--",
            color=color,
            label=f"{label} model",
            alpha=0.7,
        )
    ax.set_title(title)
    ax.set_xlabel("reported acoustic power (W)")
    ax.set_ylabel("global min-max normalized response")
    ax.set_ylim(-0.05, 1.05)
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=7, ncol=2, frameon=False)


def _plot_juretic_panel(ax: plt.Axes, points: pd.DataFrame, binned: pd.DataFrame) -> None:
    ax.set_title("C  Juretic batch vs flow OH")
    if points.empty:
        ax.text(0.5, 0.5, "pending digitization", ha="center", va="center", transform=ax.transAxes)
        return
    styles = {
        "batch_small_35mL": {"marker": "o", "facecolors": "none", "edgecolors": "#3267a8", "label": "batch 35 mL"},
        "continuous_flow": {"marker": "D", "facecolors": "#b35b45", "edgecolors": "#b35b45", "label": "continuous flow"},
    }
    for mode, group in points.groupby("reactor_mode"):
        style = styles.get(mode, {"marker": "o", "facecolors": "#555555", "edgecolors": "#555555", "label": mode})
        ax.scatter(
            group["energy_density_raw"],
            group["OH_TA_raw"],
            s=35,
            alpha=0.9,
            **style,
        )
    if not binned.empty:
        centers = binned["energy_bin"].astype(str).str.extract(r"(?P<low>[0-9.]+)-(?P<high>[0-9.]+)").astype(float)
        x = (centers["low"] + centers["high"]) / 2.0
        ax.plot(x, binned["batch_median_OH_TA"], color="#3267a8", linewidth=1.5, alpha=0.65)
        ax.plot(x, binned["flow_median_OH_TA"], color="#b35b45", linewidth=1.5, alpha=0.65)
        paired = int(binned["batch_gt_flow"].sum())
        total = int(len(binned))
        ax.text(0.02, 0.95, f"batch > flow in {paired}/{total} bins", transform=ax.transAxes, va="top", fontsize=8)
    ax.set_xlabel("energy density (J/mL)")
    ax.set_ylabel("2-HTA (nmol/L)")
    ax.set_xlim(0, 330)
    ax.set_ylim(0, 1600)
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8, frameon=False)


def _plot_corr_heatmap(ax: plt.Axes, matrix: pd.DataFrame, title: str) -> None:
    display_names = ["SL", "SCL", "I3", "H2O2", "ROS"]
    values = matrix.loc[RSC_VARIABLES, RSC_VARIABLES].to_numpy(dtype=float)
    image = ax.imshow(values, vmin=-1.0, vmax=1.0, cmap="coolwarm")
    ax.set_title(title)
    ax.set_xticks(range(len(display_names)), display_names, rotation=45, ha="right")
    ax.set_yticks(range(len(display_names)), display_names)
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            ax.text(j, i, f"{values[i, j]:.2f}", ha="center", va="center", fontsize=7)
    plt.colorbar(image, ax=ax, fraction=0.046, pad=0.04)


def _plot_scl_sensitivity_panel(ax: plt.Axes, sensitivity: pd.DataFrame) -> None:
    ax.set_title("F  SCL proxy sensitivity")
    frame = sensitivity[sensitivity["correlation_type"] == "Spearman_rho"].copy()
    if frame.empty:
        ax.text(0.5, 0.5, "no sensitivity data", ha="center", va="center", transform=ax.transAxes)
        return
    frame = frame.sort_values("pair_mae", ascending=True)
    labels = [name.replace("_v2", "").replace("_", "\n") for name in frame["scl_variant"]]
    ax.bar(np.arange(len(frame)), frame["pair_mae"], color="#5f7ea6")
    ax.set_xticks(np.arange(len(frame)), labels, rotation=0, fontsize=7)
    ax.set_ylabel("Spearman pair MAE")
    ax.grid(axis="y", alpha=0.25)


def write_summary(
    outdir: Path,
    kanthale_metrics: pd.DataFrame,
    rsc_metrics: pd.DataFrame,
    rsc_sensitivity: pd.DataFrame,
    scl_variant: str,
    juretic_metrics: pd.DataFrame,
    juretic_flow_metrics: pd.DataFrame,
    figure_png: Path,
    juretic_flow_png: Path | None,
) -> str:
    kanthale_global = kanthale_metrics[kanthale_metrics["scope"] == "global_observable"].copy()
    sensitivity_spearman = rsc_sensitivity[rsc_sensitivity["correlation_type"] == "Spearman_rho"].copy()
    flow_figure_line = f"- `{juretic_flow_png.relative_to(ROOT)}`" if juretic_flow_png is not None else ""
    lines = [
        "# Literature Model-Checking v1",
        "",
        "## Outputs",
        "",
        "- `kanthale/kanthale_model_check_points.csv` and `kanthale/kanthale_model_check_metrics.csv`",
        "- `rsc_2025/correlation_pair_comparison.csv` and `rsc_2025/correlation_metrics.csv`",
        "- `juretic/juretic_model_check_points.csv` and `juretic/juretic_model_check_metrics.csv`",
        "- `juretic/juretic_flow_rate_metrics.csv` and `juretic/juretic_flow_rate_pivot.csv`",
        f"- `{figure_png.relative_to(ROOT)}`",
        flow_figure_line,
        "",
        "## Kanthale 2008",
        "",
        "Mapping audit: reported power is linearly mapped to the virtual pressure grid before nearest-neighbor pressure selection; one-point calibration is reported only as a raw-scale diagnostic.",
        "",
        kanthale_global.to_markdown(index=False),
        "",
        "## RSC 2025",
        "",
        "This is a summary-statistic correlation check against reported Fig. 15 correlations, not a setting-level validation of the 114 settings.",
        "",
        f"Selected SCL proxy variant: `{scl_variant}`.",
        "",
        rsc_metrics.to_markdown(index=False),
        "",
        "SCL proxy sensitivity, Spearman rows:",
        "",
        sensitivity_spearman.to_markdown(index=False),
        "",
        "## Juretic 2015",
        "",
        juretic_metrics.to_markdown(index=False),
        "",
        "Fig. 6 flow-rate/residence proxy metrics:",
        "",
        juretic_flow_metrics.to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "- These checks use approximate literature extraction and idealized mapping from reported power to pressure.",
        "- SCL is checked only through predefined state-derived correlation proxies, consistent with the manuscript plan.",
        "- Full Kanthale mapping/calibration and RSC SCL proxy-sensitivity audits are stored in `results/literature/external_mapping_audit/`.",
        "- Juretic Fig. 6 now supports a residence-time proxy check through flow-rate ordering; a calibrated RTD head still needs chamber-volume/RTD details.",
        "",
    ]
    text = "\n".join(lines)
    (outdir / "summary.md").write_text(text, encoding="utf-8")
    return text


if __name__ == "__main__":
    main()

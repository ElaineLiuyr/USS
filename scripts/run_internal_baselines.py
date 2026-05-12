"""Package direct-MLP and representative single-bubble baselines."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.population.priors import minnaert_radius


OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]
STATE_COLS = [
    "pi_phys_s0_low_activity",
    "pi_phys_s1_interfacial_ros",
    "pi_phys_s2_radical_producing",
    "pi_phys_s3_sl_active",
    "pi_phys_s4_over_hot_consuming",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--closure-dataset-dir", default="data/virtual_worlds/labp_closure_v1")
    parser.add_argument("--single-bubble-csv", default="data/single_bubble/dataset_v1_100k_low_fidelity.csv")
    parser.add_argument("--direct-source-dir", default="results/ablations/no_states/labp_closure_v1")
    parser.add_argument("--labp-results-dir", default="results/labp/labp_closure_v1")
    parser.add_argument("--radius-labp-results-dir", default="results/labp/labp_closure_v1_radius")
    parser.add_argument("--outdir", default="results/baselines")
    args = parser.parse_args()

    closure_dir = ROOT / args.closure_dataset_dir
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)

    direct_summary = package_direct_mlp(ROOT / args.direct_source_dir, outdir / "direct_mlp")
    single_summary = run_single_bubble_baseline(
        closure_dir=closure_dir,
        single_bubble_csv=ROOT / args.single_bubble_csv,
        outdir=outdir / "single_bubble",
    )
    combined = build_combined_summary(
        direct_summary=direct_summary,
        single_summary=single_summary,
        labp_results_dir=ROOT / args.labp_results_dir,
        radius_labp_results_dir=ROOT / args.radius_labp_results_dir,
    )
    combined.to_csv(outdir / "summary.csv", index=False)
    (outdir / "summary.md").write_text(summary_markdown(combined), encoding="utf-8")
    print(combined.to_string(index=False))
    print(f"Wrote {outdir}")


def package_direct_mlp(source: Path, outdir: Path) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    files = [
        "eval.md",
        "metrics.csv",
        "metrics_by_observable.csv",
        "metrics_by_state.csv",
        "predictions_test.csv",
        "run_summary.json",
        "history.csv",
    ]
    copied = []
    for name in files:
        src = source / name
        if src.exists():
            shutil.copy2(src, outdir / name)
            copied.append(name)
    metrics = pd.read_csv(outdir / "metrics.csv")
    obs = pd.read_csv(outdir / "metrics_by_observable.csv")
    test = metrics[metrics["split"] == "test"].iloc[0].to_dict()
    corr = prediction_corr_distance(outdir / "predictions_test.csv")
    summary = {
        "model": "direct_mlp",
        "source": str(source.relative_to(ROOT)),
        "rows": int(test["rows"]),
        "obs_log10_mae_mean": float(test["obs_log10_mae_mean"]),
        "obs_log10_rmse_mean": float(test["obs_log10_rmse_mean"]),
        "obs_r2_mean": float(test["obs_r2_mean"]),
        "corr_frobenius_distance": corr["corr_frobenius_distance"],
        "corr_mean_abs_error": corr["corr_mean_abs_error"],
        "has_latent_decomposition": False,
        "notes": "Packaged from no-states direct MLP ablation; predicts observables only.",
    }
    pd.DataFrame([summary]).to_csv(outdir / "baseline_metrics.csv", index=False)
    lines = [
        "# Direct MLP Baseline",
        "",
        "This baseline is the no-states observable-only MLP repackaged as the formal direct-ML baseline.",
        "It uses the same operating and nuisance descriptors as LABP but predicts only macroscopic observables.",
        "It does not output latent state or radius-state decomposition.",
        "",
        f"- Source: `{source.relative_to(ROOT)}`",
        f"- Copied files: {', '.join(copied)}",
        "",
        "## Test Summary",
        "",
        pd.DataFrame([summary]).to_markdown(index=False),
        "",
        "## Test Observable Metrics",
        "",
        obs[obs["split"] == "test"].to_markdown(index=False),
        "",
    ]
    (outdir / "baseline_summary.md").write_text("\n".join(lines), encoding="utf-8")
    return summary


def run_single_bubble_baseline(closure_dir: Path, single_bubble_csv: Path, outdir: Path) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    transforms = json.loads((closure_dir / "transforms.json").read_text(encoding="utf-8"))
    floors = dict(zip(transforms["observable_targets"], transforms["observable_log10_floor"]))
    metadata = load_split_metadata(closure_dir)
    single = load_single_bubble_table(single_bubble_csv)
    queries = build_representative_queries(metadata)
    nearest = nearest_single_bubble_rows(single, queries)
    proxies = single_bubble_observable_proxy(nearest)
    prediction = metadata[["split", "world_id", "condition_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]].copy()
    for obs in OBSERVABLES:
        prediction[f"{obs}_true_raw"] = metadata[obs].to_numpy(dtype=float)
        prediction[f"{obs}_proxy_raw"] = proxies[obs].to_numpy(dtype=float)
    prediction["R0_representative_um"] = queries["R0_representative_m"] * 1.0e6
    prediction["Pa_representative_Pa"] = queries["Pa_representative_Pa"]
    prediction["nearest_sample_id"] = nearest["sample_id"].to_numpy(dtype=int)
    prediction["nearest_R0_um"] = nearest["R0_m"].to_numpy(dtype=float) * 1.0e6
    prediction["nearest_frequency_Hz"] = nearest["frequency_Hz"].to_numpy(dtype=float)
    prediction["nearest_pressure_Pa"] = nearest["pressure_amplitude_Pa"].to_numpy(dtype=float)

    proxy_floors = proxy_log_floors(prediction, OBSERVABLES)
    scale_rows = []
    train_mask = prediction["split"].eq("train").to_numpy()
    for obs in OBSERVABLES:
        true_log = np.log10(np.maximum(prediction[f"{obs}_true_raw"].to_numpy(dtype=float), floors[obs]))
        proxy_log = np.log10(np.maximum(prediction[f"{obs}_proxy_raw"].to_numpy(dtype=float), proxy_floors[obs]))
        intercept = float(np.mean(true_log[train_mask] - proxy_log[train_mask]))
        prediction[f"{obs}_true_log10"] = true_log
        prediction[f"{obs}_proxy_log10"] = proxy_log
        prediction[f"{obs}_pred_log10"] = proxy_log + intercept
        prediction[f"{obs}_pred_raw"] = np.power(10.0, np.clip(prediction[f"{obs}_pred_log10"], -300.0, 300.0))
        scale_rows.append(
            {
                "observable": obs,
                "proxy_log10_floor": proxy_floors[obs],
                "target_log10_floor": floors[obs],
                "train_log10_intercept": intercept,
            }
        )

    metrics, obs_metrics, corr_metrics = baseline_metrics(prediction)
    metrics.to_csv(outdir / "metrics.csv", index=False)
    obs_metrics.to_csv(outdir / "metrics_by_observable.csv", index=False)
    corr_metrics.to_csv(outdir / "correlation_metrics.csv", index=False)
    pd.DataFrame(scale_rows).to_csv(outdir / "calibration.csv", index=False)
    prediction.to_csv(outdir / "predictions_all_splits.csv", index=False)
    prediction[prediction["split"] == "test"].to_csv(outdir / "predictions_test.csv", index=False)
    diagnostics = nearest_diagnostics(prediction)
    diagnostics.to_csv(outdir / "nearest_response_diagnostics.csv", index=False)

    test_row = metrics[metrics["split"] == "test"].iloc[0].to_dict()
    test_corr = corr_metrics[corr_metrics["split"] == "test"].iloc[0].to_dict()
    summary = {
        "model": "single_bubble_representative",
        "source": str(single_bubble_csv.relative_to(ROOT)),
        "rows": int(test_row["rows"]),
        "obs_log10_mae_mean": float(test_row["obs_log10_mae_mean"]),
        "obs_log10_rmse_mean": float(test_row["obs_log10_rmse_mean"]),
        "obs_r2_mean": float(test_row["obs_r2_mean"]),
        "corr_frobenius_distance": float(test_corr["corr_frobenius_distance"]),
        "corr_mean_abs_error": float(test_corr["corr_mean_abs_error"]),
        "has_latent_decomposition": False,
        "notes": "Minnaert-radius representative bubble at Pa_eff_max; one train-split log-scale intercept per observable.",
    }
    pd.DataFrame([summary]).to_csv(outdir / "baseline_metrics.csv", index=False)
    (outdir / "baseline_summary.md").write_text(
        single_bubble_markdown(summary, metrics, obs_metrics, corr_metrics, diagnostics),
        encoding="utf-8",
    )
    return summary


def load_split_metadata(closure_dir: Path) -> pd.DataFrame:
    frames = []
    for split in ["train", "val", "test"]:
        frame = pd.read_csv(closure_dir / f"{split}_metadata.csv")
        frame.insert(0, "split", split)
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def load_single_bubble_table(path: Path) -> pd.DataFrame:
    usecols = [
        "sample_id",
        "frequency_Hz",
        "pressure_amplitude_Pa",
        "R0_m",
        "failure_flag",
        "Phi_OH_low",
        "Phi_H2O2_low",
        "Phi_H2O2_recomb_low",
        "Phi_SL_low",
        "Phi_interface_low",
        "Phi_red_low",
        "Phi_consume_low",
        *STATE_COLS,
    ]
    table = pd.read_csv(path, usecols=usecols)
    table = table[~table["failure_flag"].astype(bool)].copy()
    numeric = [col for col in table.columns if col != "failure_flag"]
    table = table[np.isfinite(table[numeric].to_numpy(dtype=float)).all(axis=1)].reset_index(drop=True)
    if table.empty:
        raise RuntimeError("No finite successful single-bubble rows available for representative baseline")
    return table


def build_representative_queries(metadata: pd.DataFrame) -> pd.DataFrame:
    frequency = metadata["frequency_Hz"].to_numpy(dtype=float)
    r_res = np.asarray(minnaert_radius(frequency), dtype=float)
    r_rep = np.clip(r_res, 1.0e-7, 3.0e-5)
    pa_rep = np.clip(metadata["Pa_eff_max"].to_numpy(dtype=float), 5.0e4, 8.0e5)
    return pd.DataFrame(
        {
            "log10_frequency_Hz": np.log10(frequency),
            "pressure_MPa": pa_rep / 1.0e6,
            "log10_R0_m": np.log10(r_rep),
            "R0_representative_m": r_rep,
            "Pa_representative_Pa": pa_rep,
        }
    )


def nearest_single_bubble_rows(single: pd.DataFrame, queries: pd.DataFrame) -> pd.DataFrame:
    train_features = pd.DataFrame(
        {
            "log10_frequency_Hz": np.log10(single["frequency_Hz"].to_numpy(dtype=float)),
            "pressure_MPa": single["pressure_amplitude_Pa"].to_numpy(dtype=float) / 1.0e6,
            "log10_R0_m": np.log10(single["R0_m"].to_numpy(dtype=float)),
        }
    )
    cols = ["log10_frequency_Hz", "pressure_MPa", "log10_R0_m"]
    mean = train_features[cols].mean(axis=0).to_numpy(dtype=float)
    std = train_features[cols].std(axis=0, ddof=0).replace(0.0, 1.0).to_numpy(dtype=float)
    x_train = (train_features[cols].to_numpy(dtype=float) - mean) / std
    x_query = (queries[cols].to_numpy(dtype=float) - mean) / std
    try:
        from sklearn.neighbors import NearestNeighbors

        nn = NearestNeighbors(n_neighbors=1, algorithm="auto")
        nn.fit(x_train)
        _dist, idx = nn.kneighbors(x_query)
        nearest_idx = idx[:, 0]
    except Exception:
        nearest_idx = np.empty(len(x_query), dtype=int)
        for i, row in enumerate(x_query):
            nearest_idx[i] = int(np.argmin(np.sum((x_train - row) ** 2, axis=1)))
    return single.iloc[nearest_idx].reset_index(drop=True)


def single_bubble_observable_proxy(single: pd.DataFrame) -> pd.DataFrame:
    p0, p1, p2, p3, p4 = [single[col].to_numpy(dtype=float) for col in STATE_COLS]
    _ = p0
    phi_sl = single["Phi_SL_low"].to_numpy(dtype=float)
    phi_oh = single["Phi_OH_low"].to_numpy(dtype=float)
    phi_h2o2 = single["Phi_H2O2_low"].to_numpy(dtype=float)
    phi_h2o2_recomb = single["Phi_H2O2_recomb_low"].to_numpy(dtype=float)
    phi_red = single["Phi_red_low"].to_numpy(dtype=float)
    phi_consume = single["Phi_consume_low"].to_numpy(dtype=float)
    h2o2_source = phi_h2o2 + 0.15 * phi_h2o2_recomb
    return pd.DataFrame(
        {
            "Y_SL": (p3 + 0.65 * p4) * phi_sl,
            "Y_OH": (0.65 * p1 + p2 + 0.25 * p3) * phi_oh,
            "Y_H2O2": np.maximum((p1 + p2 + 0.25 * p3) * h2o2_source - 0.25 * p4 * phi_consume, 0.0),
            "Y_KI": (p1 + p2 + 0.20 * p3) * np.maximum(phi_oh + phi_h2o2 - 0.35 * phi_red, 0.0),
        }
    )


def proxy_log_floors(prediction: pd.DataFrame, observables: list[str]) -> dict[str, float]:
    floors = {}
    for obs in observables:
        values = prediction[f"{obs}_proxy_raw"].to_numpy(dtype=float)
        positive = values[values > 0.0]
        floors[obs] = max(float(positive.min()) * 0.1, 1.0e-300) if len(positive) else 1.0e-300
    return floors


def baseline_metrics(prediction: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    metrics = []
    obs_rows = []
    corr_rows = []
    for split, frame in prediction.groupby("split", sort=False):
        true = frame[[f"{obs}_true_log10" for obs in OBSERVABLES]].to_numpy(dtype=float)
        pred = frame[[f"{obs}_pred_log10" for obs in OBSERVABLES]].to_numpy(dtype=float)
        error = pred - true
        mae = np.mean(np.abs(error), axis=0)
        rmse = np.sqrt(np.mean(error**2, axis=0))
        r2 = r2_score(true, pred)
        corr = corr_distance(true, pred)
        metrics.append(
            {
                "split": split,
                "rows": int(len(frame)),
                "obs_log10_mae_mean": float(np.mean(mae)),
                "obs_log10_rmse_mean": float(np.mean(rmse)),
                "obs_r2_mean": float(np.mean(r2)),
            }
        )
        corr_rows.append({"split": split, **corr})
        for idx, obs in enumerate(OBSERVABLES):
            obs_rows.append(
                {
                    "split": split,
                    "observable": obs,
                    "log10_mae": float(mae[idx]),
                    "log10_rmse": float(rmse[idx]),
                    "r2_log10": float(r2[idx]),
                }
            )
    return pd.DataFrame(metrics), pd.DataFrame(obs_rows), pd.DataFrame(corr_rows)


def prediction_corr_distance(path: Path) -> dict[str, float]:
    frame = pd.read_csv(path)
    true = frame[[f"{obs}_true_log10" for obs in OBSERVABLES]].to_numpy(dtype=float)
    pred = frame[[f"{obs}_pred_log10" for obs in OBSERVABLES]].to_numpy(dtype=float)
    return corr_distance(true, pred)


def corr_distance(true: np.ndarray, pred: np.ndarray) -> dict[str, float]:
    true_corr = safe_corrcoef(true)
    pred_corr = safe_corrcoef(pred)
    diff = pred_corr - true_corr
    return {
        "corr_frobenius_distance": float(np.linalg.norm(diff)),
        "corr_mean_abs_error": float(np.mean(np.abs(diff))),
    }


def safe_corrcoef(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    corr = np.eye(values.shape[1], dtype=float)
    for i in range(values.shape[1]):
        for j in range(i + 1, values.shape[1]):
            xi = values[:, i]
            xj = values[:, j]
            if np.std(xi) <= 1.0e-12 or np.std(xj) <= 1.0e-12:
                c = 0.0
            else:
                c = float(np.corrcoef(xi, xj)[0, 1])
            corr[i, j] = corr[j, i] = c
    return corr


def r2_score(true: np.ndarray, pred: np.ndarray) -> np.ndarray:
    ss_res = np.sum((true - pred) ** 2, axis=0)
    ss_tot = np.sum((true - np.mean(true, axis=0, keepdims=True)) ** 2, axis=0)
    return 1.0 - ss_res / np.maximum(ss_tot, 1.0e-12)


def nearest_diagnostics(prediction: pd.DataFrame) -> pd.DataFrame:
    frame = prediction.copy()
    frame["abs_log10_frequency_error"] = np.abs(
        np.log10(frame["nearest_frequency_Hz"].to_numpy(dtype=float))
        - np.log10(frame["frequency_Hz"].to_numpy(dtype=float))
    )
    frame["abs_log10_pressure_error"] = np.abs(
        np.log10(np.maximum(frame["nearest_pressure_Pa"].to_numpy(dtype=float), 1.0))
        - np.log10(np.maximum(frame["Pa_representative_Pa"].to_numpy(dtype=float), 1.0))
    )
    frame["abs_log10_radius_error"] = np.abs(
        np.log10(np.maximum(frame["nearest_R0_um"].to_numpy(dtype=float), 1.0e-12))
        - np.log10(np.maximum(frame["R0_representative_um"].to_numpy(dtype=float), 1.0e-12))
    )
    rows = []
    for split, group in frame.groupby("split", sort=False):
        rows.append(
            {
                "split": split,
                "rows": int(len(group)),
                "median_abs_log10_frequency_error": float(group["abs_log10_frequency_error"].median()),
                "median_abs_log10_pressure_error": float(group["abs_log10_pressure_error"].median()),
                "median_abs_log10_radius_error": float(group["abs_log10_radius_error"].median()),
                "median_representative_R0_um": float(group["R0_representative_um"].median()),
                "median_nearest_R0_um": float(group["nearest_R0_um"].median()),
            }
        )
    return pd.DataFrame(rows)


def build_combined_summary(
    direct_summary: dict,
    single_summary: dict,
    labp_results_dir: Path,
    radius_labp_results_dir: Path,
) -> pd.DataFrame:
    rows = []
    for model, path, latent in [
        ("state_resolved_labp_v1", labp_results_dir, True),
        ("radius_binned_labp_v1", radius_labp_results_dir, True),
    ]:
        metrics = pd.read_csv(path / "metrics.csv")
        test = metrics[metrics["split"] == "test"].iloc[0].to_dict()
        corr = prediction_corr_distance(path / "predictions_test.csv")
        rows.append(
            {
                "model": model,
                "rows": int(test["rows"]),
                "obs_log10_mae_mean": float(test["obs_log10_mae_mean"]),
                "obs_log10_rmse_mean": float(test["obs_log10_rmse_mean"]),
                "obs_r2_mean": float(test["obs_r2_mean"]),
                "corr_frobenius_distance": corr["corr_frobenius_distance"],
                "corr_mean_abs_error": corr["corr_mean_abs_error"],
                "has_latent_decomposition": latent,
                "notes": "Reference LABP model for baseline comparison.",
                "source": str(path.relative_to(ROOT)),
            }
        )
    rows.append(direct_summary)
    rows.append(single_summary)
    order = {
        "state_resolved_labp_v1": 0,
        "radius_binned_labp_v1": 1,
        "direct_mlp": 2,
        "single_bubble_representative": 3,
    }
    frame = pd.DataFrame(rows)
    frame["order"] = frame["model"].map(order)
    return frame.sort_values("order").drop(columns=["order"]).reset_index(drop=True)


def summary_markdown(summary: pd.DataFrame) -> str:
    return "\n".join(
        [
            "# Internal Baseline Summary",
            "",
            "This table packages the current direct-MLP baseline and adds a representative single-bubble baseline.",
            "All rows use the LABP closure v1 split convention. The single-bubble baseline uses the Minnaert resonance radius and Pa_eff_max for each world, then fits one train-split log-scale intercept per observable.",
            "",
            summary.to_markdown(index=False),
            "",
            "Interpretation:",
            "",
            "- Direct MLP can match observable accuracy but has no latent decomposition.",
            "- Representative single-bubble response is expected to be weak because it cannot represent nuisance-dependent population redistribution.",
            "",
        ]
    )


def single_bubble_markdown(
    summary: dict,
    metrics: pd.DataFrame,
    obs_metrics: pd.DataFrame,
    corr_metrics: pd.DataFrame,
    diagnostics: pd.DataFrame,
) -> str:
    return "\n".join(
        [
            "# Representative Single-Bubble Baseline",
            "",
            "Definition: for each virtual world, choose the Minnaert resonance radius clipped to 0.1-30 um and evaluate the nearest successful single-bubble simulation at Pa_eff_max. The resulting single-bubble proxy is calibrated with one train-split log-scale intercept per observable.",
            "",
            "This is intentionally not a population model. It tests whether one representative bubble response can explain macro observables.",
            "",
            "## Test Summary",
            "",
            pd.DataFrame([summary]).to_markdown(index=False),
            "",
            "## Split Metrics",
            "",
            metrics.to_markdown(index=False),
            "",
            "## Test Observable Metrics",
            "",
            obs_metrics[obs_metrics["split"] == "test"].to_markdown(index=False),
            "",
            "## Correlation Metrics",
            "",
            corr_metrics.to_markdown(index=False),
            "",
            "## Nearest-Response Diagnostics",
            "",
            diagnostics.to_markdown(index=False),
            "",
        ]
    )


if __name__ == "__main__":
    main()

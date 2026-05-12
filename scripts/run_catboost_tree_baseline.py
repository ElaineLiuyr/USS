"""Train CatBoost/tree baselines for LABP internal validation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.population.priors import P_ATM, minnaert_radius


OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--closure-dataset-dir", default="data/virtual_worlds/labp_closure_v1")
    parser.add_argument("--outdir", default="results/baselines/catboost_pi")
    parser.add_argument("--baseline-summary", default="results/baselines/summary.csv")
    parser.add_argument("--seed", type=int, default=20260624)
    args = parser.parse_args()

    closure_dir = ROOT / args.closure_dataset_dir
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)

    transforms = json.loads((closure_dir / "transforms.json").read_text(encoding="utf-8"))
    floors = dict(zip(transforms["observable_targets"], transforms["observable_log10_floor"]))
    data = load_metadata(closure_dir, floors)

    model_specs = []
    if catboost_available():
        model_specs.extend(
            [
                ("catboost_raw", "catboost", "raw"),
                ("catboost_pi_like", "catboost", "pi_like"),
            ]
        )
    model_specs.extend(
        [
            ("hgb_raw", "hist_gradient_boosting", "raw"),
            ("hgb_pi_like", "hist_gradient_boosting", "pi_like"),
        ]
    )

    summary_rows = []
    all_obs_rows = []
    all_corr_rows = []
    for model_name, model_family, feature_set in model_specs:
        model_outdir = outdir / model_name
        model_outdir.mkdir(parents=True, exist_ok=True)
        result = train_tree_model(
            data=data,
            model_name=model_name,
            model_family=model_family,
            feature_set=feature_set,
            seed=args.seed,
            outdir=model_outdir,
        )
        summary_rows.append(result["summary"])
        all_obs_rows.extend(result["observable_rows"])
        all_corr_rows.extend(result["corr_rows"])

    summary = pd.DataFrame(summary_rows)
    obs_metrics = pd.DataFrame(all_obs_rows)
    corr_metrics = pd.DataFrame(all_corr_rows)
    summary.to_csv(outdir / "baseline_metrics.csv", index=False)
    obs_metrics.to_csv(outdir / "metrics_by_observable.csv", index=False)
    corr_metrics.to_csv(outdir / "correlation_metrics.csv", index=False)
    (outdir / "baseline_summary.md").write_text(summary_markdown(summary, obs_metrics, corr_metrics), encoding="utf-8")
    update_global_baseline_summary(ROOT / args.baseline_summary, summary)
    print(summary.to_string(index=False))
    print(f"Wrote {outdir}")


def load_metadata(closure_dir: Path, floors: dict[str, float]) -> pd.DataFrame:
    frames = []
    for split in ["train", "val", "test"]:
        frame = pd.read_csv(closure_dir / f"{split}_metadata.csv")
        frame.insert(0, "split", split)
        frames.append(frame)
    data = pd.concat(frames, ignore_index=True)
    for obs in OBSERVABLES:
        data[f"{obs}_log10"] = np.log10(np.maximum(data[obs].to_numpy(dtype=float), floors[obs]))
    return data


def train_tree_model(
    data: pd.DataFrame,
    model_name: str,
    model_family: str,
    feature_set: str,
    seed: int,
    outdir: Path,
) -> dict:
    features = build_features(data, feature_set)
    target_cols = [f"{obs}_log10" for obs in OBSERVABLES]
    train_mask = data["split"].eq("train").to_numpy()
    val_mask = data["split"].eq("val").to_numpy()
    predictions = data[["split", "world_id", "condition_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]].copy()
    for obs in OBSERVABLES:
        predictions[f"{obs}_true_log10"] = data[f"{obs}_log10"].to_numpy(dtype=float)

    feature_info = {
        "model": model_name,
        "model_family": model_family,
        "feature_set": feature_set,
        "feature_columns": features.columns.tolist(),
    }

    for obs, target in zip(OBSERVABLES, target_cols):
        if model_family == "catboost":
            pred = fit_catboost(features, data[target], train_mask, val_mask, seed)
        elif model_family == "hist_gradient_boosting":
            pred = fit_hgb(features, data[target], train_mask, seed)
        else:
            raise ValueError(f"Unsupported model family: {model_family}")
        predictions[f"{obs}_pred_log10"] = pred

    metrics, obs_rows, corr_rows = metrics_for_predictions(predictions, model_name, model_family, feature_set)
    predictions.to_csv(outdir / "predictions_all_splits.csv", index=False)
    predictions[predictions["split"] == "test"].to_csv(outdir / "predictions_test.csv", index=False)
    metrics.to_csv(outdir / "metrics.csv", index=False)
    pd.DataFrame(obs_rows).to_csv(outdir / "metrics_by_observable.csv", index=False)
    pd.DataFrame(corr_rows).to_csv(outdir / "correlation_metrics.csv", index=False)
    (outdir / "feature_info.json").write_text(json.dumps(feature_info, indent=2), encoding="utf-8")

    test = metrics[metrics["split"] == "test"].iloc[0].to_dict()
    test_corr = [row for row in corr_rows if row["split"] == "test"][0]
    summary = {
        "model": model_name,
        "rows": int(test["rows"]),
        "obs_log10_mae_mean": float(test["obs_log10_mae_mean"]),
        "obs_log10_rmse_mean": float(test["obs_log10_rmse_mean"]),
        "obs_r2_mean": float(test["obs_r2_mean"]),
        "corr_frobenius_distance": float(test_corr["corr_frobenius_distance"]),
        "corr_mean_abs_error": float(test_corr["corr_mean_abs_error"]),
        "has_latent_decomposition": False,
        "notes": f"{model_family} direct observable baseline using {feature_set} descriptors.",
        "source": str(outdir.relative_to(ROOT)),
    }
    return {"summary": summary, "observable_rows": obs_rows, "corr_rows": corr_rows}


def build_features(data: pd.DataFrame, feature_set: str) -> pd.DataFrame:
    if feature_set == "raw":
        frame = pd.DataFrame(
            {
                "log10_frequency_Hz": np.log10(data["frequency_Hz"].to_numpy(dtype=float)),
                "pressure_MPa": data["pressure_Pa"].to_numpy(dtype=float) / 1.0e6,
                "log10_number_density_m3": np.log10(data["number_density_m3"].to_numpy(dtype=float)),
                "eta_ac": data["eta_ac"].to_numpy(dtype=float),
                "attenuation_strength": data["attenuation_strength"].to_numpy(dtype=float),
                "spatial_focus": data["spatial_focus"].to_numpy(dtype=float),
                "fragmentation_strength": data["fragmentation_strength"].to_numpy(dtype=float),
                "Pa_eff_mean_over_pressure": data["Pa_eff_mean"].to_numpy(dtype=float)
                / np.maximum(data["pressure_Pa"].to_numpy(dtype=float), 1.0),
                "Pa_eff_max_over_pressure": data["Pa_eff_max"].to_numpy(dtype=float)
                / np.maximum(data["pressure_Pa"].to_numpy(dtype=float), 1.0),
                "failure_risk_weighted_mean": data["failure_risk_weighted_mean"].to_numpy(dtype=float),
                "reactor_type": data["reactor_type"].astype(str).to_numpy(),
                "nuclei_mode": data["nuclei_mode"].astype(str).to_numpy(),
            }
        )
        return frame
    if feature_set != "pi_like":
        raise ValueError(f"Unsupported feature set: {feature_set}")
    frequency = data["frequency_Hz"].to_numpy(dtype=float)
    pressure = data["pressure_Pa"].to_numpy(dtype=float)
    r_res = np.asarray(minnaert_radius(frequency), dtype=float)
    number_density = data["number_density_m3"].to_numpy(dtype=float)
    eta = data["eta_ac"].to_numpy(dtype=float)
    pa_eff_mean = data["Pa_eff_mean"].to_numpy(dtype=float)
    pa_eff_max = data["Pa_eff_max"].to_numpy(dtype=float)
    frame = pd.DataFrame(
        {
            "pressure_ratio": pressure / P_ATM,
            "coupled_pressure_ratio": eta * pressure / P_ATM,
            "pa_eff_mean_ratio": pa_eff_mean / P_ATM,
            "pa_eff_max_ratio": pa_eff_max / P_ATM,
            "pa_eff_mean_over_drive": pa_eff_mean / np.maximum(pressure, 1.0),
            "pa_eff_max_over_drive": pa_eff_max / np.maximum(pressure, 1.0),
            "log10_frequency_Hz": np.log10(frequency),
            "log10_minnaert_radius_m": np.log10(r_res),
            "log10_nRres3": np.log10(np.maximum(number_density * r_res**3, 1.0e-300)),
            "attenuation_strength": data["attenuation_strength"].to_numpy(dtype=float),
            "shielding_number": data["attenuation_strength"].to_numpy(dtype=float)
            * np.log10(np.maximum(number_density, 1.0)),
            "fragmentation_pressure_number": data["fragmentation_strength"].to_numpy(dtype=float) * pressure / P_ATM,
            "focus_coupling_number": data["spatial_focus"].to_numpy(dtype=float) * eta,
            "failure_risk_weighted_mean": data["failure_risk_weighted_mean"].to_numpy(dtype=float),
            "reactor_type": data["reactor_type"].astype(str).to_numpy(),
            "nuclei_mode": data["nuclei_mode"].astype(str).to_numpy(),
        }
    )
    return frame


def fit_catboost(features: pd.DataFrame, target: pd.Series, train_mask: np.ndarray, val_mask: np.ndarray, seed: int) -> np.ndarray:
    from catboost import CatBoostRegressor, Pool

    cat_cols = [idx for idx, col in enumerate(features.columns) if features[col].dtype == object]
    train_pool = Pool(features.loc[train_mask], target.loc[train_mask], cat_features=cat_cols)
    val_pool = Pool(features.loc[val_mask], target.loc[val_mask], cat_features=cat_cols)
    model = CatBoostRegressor(
        iterations=1200,
        depth=6,
        learning_rate=0.035,
        loss_function="RMSE",
        random_seed=seed,
        l2_leaf_reg=3.0,
        verbose=False,
        allow_writing_files=False,
    )
    model.fit(train_pool, eval_set=val_pool, early_stopping_rounds=100, use_best_model=True)
    return np.asarray(model.predict(Pool(features, cat_features=cat_cols)), dtype=float)


def fit_hgb(features: pd.DataFrame, target: pd.Series, train_mask: np.ndarray, seed: int) -> np.ndarray:
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    categorical = [col for col in features.columns if features[col].dtype == object]
    numeric = [col for col in features.columns if col not in categorical]
    preprocess = ColumnTransformer(
        [
            ("num", StandardScaler(), numeric),
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
        ]
    )
    model = HistGradientBoostingRegressor(
        loss="squared_error",
        max_iter=700,
        learning_rate=0.045,
        max_leaf_nodes=31,
        l2_regularization=1.0e-3,
        early_stopping=True,
        random_state=seed,
    )
    pipe = Pipeline([("preprocess", preprocess), ("model", model)])
    pipe.fit(features.loc[train_mask], target.loc[train_mask])
    return np.asarray(pipe.predict(features), dtype=float)


def metrics_for_predictions(
    predictions: pd.DataFrame,
    model: str,
    model_family: str,
    feature_set: str,
) -> tuple[pd.DataFrame, list[dict], list[dict]]:
    metric_rows = []
    obs_rows = []
    corr_rows = []
    for split, frame in predictions.groupby("split", sort=False):
        true = frame[[f"{obs}_true_log10" for obs in OBSERVABLES]].to_numpy(dtype=float)
        pred = frame[[f"{obs}_pred_log10" for obs in OBSERVABLES]].to_numpy(dtype=float)
        error = pred - true
        mae = np.mean(np.abs(error), axis=0)
        rmse = np.sqrt(np.mean(error**2, axis=0))
        r2 = r2_score(true, pred)
        metric_rows.append(
            {
                "model": model,
                "model_family": model_family,
                "feature_set": feature_set,
                "split": split,
                "rows": int(len(frame)),
                "obs_log10_mae_mean": float(np.mean(mae)),
                "obs_log10_rmse_mean": float(np.mean(rmse)),
                "obs_r2_mean": float(np.mean(r2)),
            }
        )
        corr_rows.append(
            {
                "model": model,
                "model_family": model_family,
                "feature_set": feature_set,
                "split": split,
                **corr_distance(true, pred),
            }
        )
        for idx, obs in enumerate(OBSERVABLES):
            obs_rows.append(
                {
                    "model": model,
                    "model_family": model_family,
                    "feature_set": feature_set,
                    "split": split,
                    "observable": obs,
                    "log10_mae": float(mae[idx]),
                    "log10_rmse": float(rmse[idx]),
                    "r2_log10": float(r2[idx]),
                }
            )
    return pd.DataFrame(metric_rows), obs_rows, corr_rows


def update_global_baseline_summary(path: Path, tree_summary: pd.DataFrame) -> None:
    if path.exists():
        base = pd.read_csv(path)
        base = base[~base["model"].astype(str).isin(tree_summary["model"].astype(str))]
        combined = pd.concat([base, tree_summary], ignore_index=True, sort=False)
    else:
        combined = tree_summary.copy()
    order = {
        "state_resolved_labp_v1": 0,
        "radius_binned_labp_v1": 1,
        "direct_mlp": 2,
        "catboost_raw": 3,
        "catboost_pi_like": 4,
        "hgb_raw": 5,
        "hgb_pi_like": 6,
        "single_bubble_representative": 7,
    }
    combined["_order"] = combined["model"].map(order).fillna(999)
    combined = combined.sort_values("_order").drop(columns=["_order"]).reset_index(drop=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(path, index=False)
    (path.with_suffix(".md")).write_text(global_summary_markdown(combined), encoding="utf-8")


def catboost_available() -> bool:
    try:
        import catboost  # noqa: F401

        return True
    except Exception:
        return False


def r2_score(true: np.ndarray, pred: np.ndarray) -> np.ndarray:
    ss_res = np.sum((true - pred) ** 2, axis=0)
    ss_tot = np.sum((true - np.mean(true, axis=0, keepdims=True)) ** 2, axis=0)
    return 1.0 - ss_res / np.maximum(ss_tot, 1.0e-12)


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


def summary_markdown(summary: pd.DataFrame, obs: pd.DataFrame, corr: pd.DataFrame) -> str:
    test_obs = obs[obs["split"] == "test"]
    return "\n".join(
        [
            "# CatBoost / Tree Baselines",
            "",
            "These are direct observable baselines. They do not predict latent states or radius-state decomposition.",
            "`pi_like` descriptors are dimensionless-inspired engineered groups for internal comparison; they are not a full reproduction of Zhu 2025 Pi groups.",
            "",
            "## Test Summary",
            "",
            summary.to_markdown(index=False),
            "",
            "## Test Observable Metrics",
            "",
            test_obs.to_markdown(index=False),
            "",
            "## Correlation Metrics",
            "",
            corr[corr["split"] == "test"].to_markdown(index=False),
            "",
        ]
    )


def global_summary_markdown(summary: pd.DataFrame) -> str:
    return "\n".join(
        [
            "# Internal Baseline Summary",
            "",
            "This table combines LABP reference models, direct MLP, CatBoost/tree direct baselines, and the representative single-bubble baseline.",
            "Direct baselines may match observable prediction but do not provide latent decomposition.",
            "",
            summary.to_markdown(index=False),
            "",
        ]
    )


if __name__ == "__main__":
    main()

"""Apply residual correction to multi-frequency single-bubble phase maps."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import joblib
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models import append_state_priors  # noqa: E402
from src.models.residual_correction import LOG_EPS, prepare_features  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/residual_correction_v0.yaml")
    args = parser.parse_args()

    cfg = load_yaml(ROOT / args.config)
    phase_path = ROOT / cfg["inputs"]["phase_maps"]
    artifact_path = ROOT / cfg["outputs"]["model_file"]
    output_path = ROOT / cfg["outputs"]["corrected_phase_maps"]
    summary_path = ROOT / cfg["outputs"]["corrected_phase_map_summary"]
    figure_png = ROOT / cfg["outputs"]["corrected_phase_map_figure_png"]
    figure_pdf = ROOT / cfg["outputs"]["corrected_phase_map_figure_pdf"]

    phase = pd.read_csv(phase_path)
    artifact = joblib.load(artifact_path)
    corrected = apply_correction(phase, artifact)
    summary = summarize(corrected)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    figure_png.parent.mkdir(parents=True, exist_ok=True)
    corrected.to_csv(output_path, index=False)
    summary.to_csv(summary_path, index=False)
    plot_corrected_maps(corrected, figure_png, figure_pdf)
    write_notes(summary_path.with_suffix(".md"), summary, output_path, figure_png)

    print(f"Wrote {output_path}")
    print(f"Wrote {summary_path}")
    print(f"Wrote {figure_png}")


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def apply_correction(phase: pd.DataFrame, artifact: dict) -> pd.DataFrame:
    output = phase.copy()
    features = prepare_features(output)
    target_to_obs = {
        "Delta_log10_OH_high_minus_low": "OH",
        "Delta_log10_H2O2_high_minus_low": "H2O2",
    }
    for target, obs in target_to_obs.items():
        model = artifact["models"][target]
        pred_delta = np.clip(
            model.predict(features),
            float(artifact["target_clip_min"]),
            float(artifact["target_clip_max"]),
        )
        low_col = f"Phi_{obs}_low"
        corrected_log = np.log10(np.clip(output[low_col].to_numpy(dtype=float), LOG_EPS, None)) + pred_delta
        corrected_value = np.power(10.0, np.clip(corrected_log, -300.0, 300.0))
        output[f"Delta_log10_{obs}_residual_pred"] = pred_delta
        output[f"log10_Phi_{obs}_corrected"] = corrected_log
        output[f"Phi_{obs}_corrected"] = corrected_value

    corrected_for_state = output.copy()
    corrected_for_state["Phi_OH_low"] = corrected_for_state["Phi_OH_corrected"]
    corrected_for_state["Phi_H2O2_low"] = corrected_for_state["Phi_H2O2_corrected"]
    corrected_for_state = append_state_priors(corrected_for_state, prefix="pi_corrected")
    corrected_cols = [column for column in corrected_for_state.columns if column.startswith("pi_corrected")]
    for column in corrected_cols:
        output[column] = corrected_for_state[column]
    return output


def summarize(frame: pd.DataFrame) -> pd.DataFrame:
    rows = [summary_row(frame, "overall", "all")]
    for frequency, group in frame.groupby("frequency_Hz"):
        rows.append(summary_row(group, "frequency", f"{frequency:g}"))
    for state, group in frame.groupby("pi_phys_dominant_state"):
        rows.append(summary_row(group, "low_state", state))
    for state, group in frame.groupby("pi_corrected_dominant_state"):
        rows.append(summary_row(group, "corrected_state", state))
    return pd.DataFrame(rows)


def summary_row(group: pd.DataFrame, summary_type: str, label: str) -> dict[str, object]:
    return {
        "summary_type": summary_type,
        "label": label,
        "count": int(len(group)),
        "median_delta_log10_OH_pred": float(group["Delta_log10_OH_residual_pred"].median()),
        "median_delta_log10_H2O2_pred": float(group["Delta_log10_H2O2_residual_pred"].median()),
        "median_log10_OH_low": float(np.log10(np.clip(group["Phi_OH_low"], LOG_EPS, None)).median()),
        "median_log10_OH_corrected": float(group["log10_Phi_OH_corrected"].median()),
        "median_log10_H2O2_low": float(np.log10(np.clip(group["Phi_H2O2_low"], LOG_EPS, None)).median()),
        "median_log10_H2O2_corrected": float(group["log10_Phi_H2O2_corrected"].median()),
        "state_changed_fraction": float((group["pi_phys_dominant_state"] != group["pi_corrected_dominant_state"]).mean()),
    }


def plot_corrected_maps(frame: pd.DataFrame, path_png: Path, path_pdf: Path) -> None:
    frequencies = sorted(frame["frequency_Hz"].unique())
    r0_values = np.sort(frame["R0_m"].unique())
    pressure_values = np.sort(frame["pressure_amplitude_Pa"].unique())
    panels = [
        ("Phi_OH_low", "OH low", True),
        ("Phi_OH_corrected", "OH corrected", True),
        ("Phi_H2O2_low", "H2O2 low", True),
        ("Phi_H2O2_corrected", "H2O2 corrected", True),
    ]
    fig, axes = plt.subplots(len(frequencies), len(panels), figsize=(15.0, 2.65 * len(frequencies)), constrained_layout=True)
    axes = np.asarray(axes).reshape(len(frequencies), len(panels))
    extent = [r0_values.min() * 1e6, r0_values.max() * 1e6, pressure_values.min() / 1e6, pressure_values.max() / 1e6]

    norms = {}
    for low_key, corrected_key in [("Phi_OH_low", "Phi_OH_corrected"), ("Phi_H2O2_low", "Phi_H2O2_corrected")]:
        values = np.concatenate(
            [
                np.log10(np.clip(frame[low_key].to_numpy(dtype=float), LOG_EPS, None)),
                np.log10(np.clip(frame[corrected_key].to_numpy(dtype=float), LOG_EPS, None)),
            ]
        )
        finite = values[np.isfinite(values)]
        norms[low_key] = norms[corrected_key] = mcolors.Normalize(vmin=float(np.nanpercentile(finite, 2)), vmax=float(np.nanpercentile(finite, 98)))

    last_images = {}
    for row_idx, frequency in enumerate(frequencies):
        subset = frame[frame["frequency_Hz"] == frequency]
        for col_idx, (key, title, log_scale) in enumerate(panels):
            ax = axes[row_idx, col_idx]
            grid = feature_grid(subset, r0_values, pressure_values, key, log_scale)
            image = ax.imshow(grid, origin="lower", aspect="auto", extent=extent, norm=norms[key])
            last_images[col_idx] = image
            ax.set_xscale("log")
            if row_idx == 0:
                ax.set_title(title)
            ax.set_ylabel(f"{frequency / 1e3:g} kHz\nPa (MPa)" if col_idx == 0 else "Pa (MPa)")
            if row_idx == len(frequencies) - 1:
                ax.set_xlabel("R0 (um)")
    for col_idx in range(len(panels)):
        fig.colorbar(last_images[col_idx], ax=axes[:, col_idx], shrink=0.82)
    fig.suptitle("Residual-corrected multi-frequency single-bubble phase maps", fontsize=14)
    fig.savefig(path_png, dpi=180)
    fig.savefig(path_pdf)
    plt.close(fig)


def feature_grid(df: pd.DataFrame, r0_values: np.ndarray, pressure_values: np.ndarray, key: str, log_scale: bool) -> np.ndarray:
    grid = np.full((len(pressure_values), len(r0_values)), np.nan)
    r0_index = {value: idx for idx, value in enumerate(r0_values)}
    pressure_index = {value: idx for idx, value in enumerate(pressure_values)}
    for row in df.itertuples(index=False):
        value = getattr(row, key)
        grid[pressure_index[row.pressure_amplitude_Pa], r0_index[row.R0_m]] = value
    if log_scale:
        grid = np.log10(np.clip(grid, LOG_EPS, None))
    return grid


def write_notes(path: Path, summary: pd.DataFrame, output_path: Path, figure_png: Path) -> None:
    overall = summary[(summary["summary_type"] == "overall") & (summary["label"] == "all")].iloc[0]
    lines = [
        "# Corrected Phase Maps v0",
        "",
        f"- Corrected phase-map CSV: `{output_path.relative_to(ROOT)}`.",
        f"- Corrected phase-map figure: `{figure_png.relative_to(ROOT)}`.",
        f"- Median predicted Delta log10 OH: {overall['median_delta_log10_OH_pred']:.3f}.",
        f"- Median predicted Delta log10 H2O2: {overall['median_delta_log10_H2O2_pred']:.3f}.",
        f"- Dominant state changed fraction after replacing OH/H2O2 proxies: {overall['state_changed_fraction']:.3f}.",
        "",
        "## Summary",
        "",
        summary.to_markdown(index=False),
        "",
        "These corrected maps are mechanism-sensitivity maps from the reduced air-chemistry v0 residual model. They should not be treated as calibrated absolute yields.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

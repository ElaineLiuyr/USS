"""Plot Fig4-style radius-binned latent population predictions."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
TARGET_RE = re.compile(r"bin(?P<bin>\d+)_(?P<state>s\d_.+)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", default="data/virtual_worlds/labp_closure_v1_radius")
    parser.add_argument("--results-dir", default="results/labp/labp_closure_v1_radius")
    parser.add_argument("--output", default="figures/draft/Fig4_radius_binned_latent_population_v1.png")
    parser.add_argument("--output-v2", default="figures/draft/Fig4_radius_binned_latent_population_v2.png")
    parser.add_argument("--output-v2-pdf", default="figures/draft/Fig4_radius_binned_latent_population_v2.pdf")
    parser.add_argument("--fig4-results-dir", default="results/figures/fig4_radius_binned_latent_population_v2")
    args = parser.parse_args()

    dataset_dir = ROOT / args.dataset_dir
    results_dir = ROOT / args.results_dir
    output = ROOT / args.output
    output_v2 = ROOT / args.output_v2
    output_v2_pdf = ROOT / args.output_v2_pdf
    fig4_results_dir = ROOT / args.fig4_results_dir
    output.parent.mkdir(parents=True, exist_ok=True)
    output_v2.parent.mkdir(parents=True, exist_ok=True)
    fig4_results_dir.mkdir(parents=True, exist_ok=True)

    transforms = json.loads((dataset_dir / "transforms.json").read_text(encoding="utf-8"))
    predictions = pd.read_csv(results_dir / "predictions_test.csv")
    metadata = pd.read_csv(dataset_dir / "test_metadata.csv")
    frame = predictions.merge(metadata, on="world_id", how="left", suffixes=("", "_meta"))

    target_info = _parse_targets(transforms["radius_state_targets"])
    state_order = transforms["state_targets"]
    radius_bins = transforms["radius_bins"]
    selected = _select_conditions(frame)

    condition_data = _condition_matrices(frame, target_info, state_order, radius_bins, selected)
    _plot_legacy(condition_data, state_order, radius_bins, output)
    _plot_main(condition_data, state_order, radius_bins, output_v2, output_v2_pdf)

    summary = pd.DataFrame(
        [
            row
            for condition in condition_data
            for kind in ["true", "pred", "abs_error"]
            for row in _summary_rows(
                condition,
                kind,
                condition[kind],
                state_order,
                radius_bins,
            )
        ]
    )
    metrics = pd.DataFrame([_condition_metric_row(condition) for condition in condition_data])
    summary_path = results_dir / "radius_state_condition_summary.csv"
    summary.to_csv(summary_path, index=False)
    summary.to_csv(fig4_results_dir / "panel_data_radius_state_condition_summary.csv", index=False)
    metrics.to_csv(fig4_results_dir / "condition_metrics.csv", index=False)
    (fig4_results_dir / "caption_and_notes.md").write_text(
        _caption_and_notes(metrics, output_v2, output_v2_pdf),
        encoding="utf-8",
    )
    print(f"Wrote {output}")
    print(f"Wrote {output_v2}")
    print(f"Wrote {output_v2_pdf}")
    print(f"Wrote {summary_path}")
    print(f"Wrote {fig4_results_dir}")
    print(summary.head().to_string(index=False))


def _parse_targets(targets: list[str]) -> list[dict]:
    info = []
    for idx, target in enumerate(targets):
        match = TARGET_RE.fullmatch(target)
        if not match:
            raise ValueError(f"Unexpected radius-state target name: {target}")
        info.append({"index": idx, "target": target, "bin": int(match.group("bin")), "state": match.group("state")})
    return info


def _select_conditions(frame: pd.DataFrame) -> list[dict]:
    candidates = [
        (20_000.0, 120_000.0),
        (20_000.0, 800_000.0),
        (500_000.0, 120_000.0),
        (500_000.0, 800_000.0),
        (2_000_000.0, 800_000.0),
    ]
    selected = []
    for frequency, pressure in candidates:
        count = int(((frame["frequency_Hz"] == frequency) & (frame["pressure_Pa"] == pressure)).sum())
        if count > 0:
            selected.append({"frequency_Hz": frequency, "pressure_Pa": pressure, "rows": count})
        if len(selected) >= 4:
            return selected
    counts = (
        frame.groupby(["frequency_Hz", "pressure_Pa"])
        .size()
        .reset_index(name="rows")
        .sort_values("rows", ascending=False)
        .head(4)
    )
    return counts.to_dict("records")


def _condition_matrices(
    frame: pd.DataFrame,
    target_info: list[dict],
    state_order: list[str],
    radius_bins: list[dict],
    selected: list[dict],
) -> list[dict]:
    conditions = []
    for condition in selected:
        mask = (
            (frame["frequency_Hz"] == condition["frequency_Hz"])
            & (frame["pressure_Pa"] == condition["pressure_Pa"])
        )
        group = frame[mask]
        true = _aggregate_matrix(group, target_info, state_order, len(radius_bins), "true")
        pred = _aggregate_matrix(group, target_info, state_order, len(radius_bins), "pred")
        condition = dict(condition)
        condition["rows"] = int(len(group))
        condition["true"] = true
        condition["pred"] = pred
        condition["abs_error"] = np.abs(pred - true)
        condition.update(_condition_metric_row(condition))
        returnable = condition
        conditions.append(returnable)
    return conditions


def _plot_legacy(
    condition_data: list[dict],
    state_order: list[str],
    radius_bins: list[dict],
    output: Path,
) -> None:
    fig, axes = plt.subplots(2, len(condition_data), figsize=(4.0 * len(condition_data), 6.2), constrained_layout=True)
    if len(condition_data) == 1:
        axes = np.asarray(axes).reshape(2, 1)
    vmin, vmax = -5.0, -0.2
    im = None
    for col, condition in enumerate(condition_data):
        for row_idx, kind in enumerate(["true", "pred"]):
            image = np.log10(condition[kind] + 1.0e-5)
            ax = axes[row_idx, col]
            im = ax.imshow(image, aspect="auto", vmin=vmin, vmax=vmax, cmap="viridis")
            ax.set_title(
                f"{kind}: {condition['frequency_Hz']/1000:.0f} kHz, "
                f"{condition['pressure_Pa']/1000:.0f} kPa\nn={condition['rows']}"
            )
            _format_matrix_axis(ax, state_order, radius_bins, show_ylabel=(col == 0))
    fig.colorbar(im, ax=axes.ravel().tolist(), label="log10 population fraction")
    fig.suptitle("Radius-binned latent active bubble population: held-out virtual worlds")
    fig.savefig(output, dpi=180)
    plt.close(fig)


def _plot_main(
    condition_data: list[dict],
    state_order: list[str],
    radius_bins: list[dict],
    output_png: Path,
    output_pdf: Path,
) -> None:
    fig, axes = plt.subplots(3, len(condition_data), figsize=(3.65 * len(condition_data), 8.1), constrained_layout=True)
    if len(condition_data) == 1:
        axes = np.asarray(axes).reshape(3, 1)

    fraction_vmin, fraction_vmax = -5.0, -0.2
    error_vmin, error_vmax = -5.0, -1.0
    fraction_im = None
    error_im = None
    for col, condition in enumerate(condition_data):
        title = f"{condition['frequency_Hz']/1000:.0f} kHz, {condition['pressure_Pa']/1000:.0f} kPa"
        for row, kind in enumerate(["true", "pred", "abs_error"]):
            ax = axes[row, col]
            matrix = condition[kind]
            if kind == "abs_error":
                image = np.log10(matrix + 1.0e-5)
                error_im = ax.imshow(image, aspect="auto", vmin=error_vmin, vmax=error_vmax, cmap="magma")
                ax.set_title(
                    f"absolute error\nMAE={condition['radius_state_mae']:.4f}",
                    fontsize=10,
                )
            else:
                image = np.log10(matrix + 1.0e-5)
                fraction_im = ax.imshow(image, aspect="auto", vmin=fraction_vmin, vmax=fraction_vmax, cmap="viridis")
                label = "simulation" if kind == "true" else "LABP prediction"
                ax.set_title(f"{title}\n{label}, n={condition['rows']}", fontsize=10)
            _format_matrix_axis(ax, state_order, radius_bins, show_ylabel=(col == 0))
            if row < 2:
                ax.set_xlabel("")
                ax.set_xticklabels([])

    fig.colorbar(fraction_im, ax=axes[:2, :].ravel().tolist(), label="log10 population fraction")
    fig.colorbar(error_im, ax=axes[2, :].ravel().tolist(), label="log10 absolute fraction error")
    fig.suptitle("Figure 4. Radius-binned latent active bubble population on held-out virtual worlds", fontsize=13)
    fig.savefig(output_png, dpi=220)
    fig.savefig(output_pdf)
    plt.close(fig)


def _format_matrix_axis(
    ax: plt.Axes,
    state_order: list[str],
    radius_bins: list[dict],
    show_ylabel: bool,
) -> None:
    ax.set_yticks(np.arange(len(state_order)))
    labels = {
        "s0_low_activity": "s0 low",
        "s1_interfacial_ros": "s1 interface",
        "s2_radical_producing": "s2 radical",
        "s3_sl_active": "s3 SL",
        "s4_over_hot_consuming": "s4 over-hot",
    }
    ax.set_yticklabels([labels.get(state, state) for state in state_order])
    centers_um = np.asarray([b["radius_center_m"] for b in radius_bins]) * 1.0e6
    tick_idx = np.linspace(0, len(centers_um) - 1, 4, dtype=int)
    ax.set_xticks(tick_idx)
    ax.set_xticklabels([f"{centers_um[i]:.2g}" for i in tick_idx])
    ax.set_xlabel("R0 (um)")
    if show_ylabel:
        ax.set_ylabel("latent state")
    else:
        ax.set_yticklabels([])


def _aggregate_matrix(
    group: pd.DataFrame,
    target_info: list[dict],
    state_order: list[str],
    bin_count: int,
    kind: str,
) -> np.ndarray:
    matrix = np.zeros((len(state_order), bin_count), dtype=float)
    if group.empty:
        return matrix
    state_index = {state: idx for idx, state in enumerate(state_order)}
    for info in target_info:
        col = f"{info['target']}_{kind}_fraction"
        if col not in group:
            continue
        matrix[state_index[info["state"]], info["bin"]] = float(group[col].mean())
    total = matrix.sum()
    return matrix / total if total > 0.0 else matrix


def _summary_rows(
    condition: dict,
    kind: str,
    matrix: np.ndarray,
    state_order: list[str],
    radius_bins: list[dict],
) -> list[dict]:
    rows = []
    for state_idx, state in enumerate(state_order):
        for bin_idx, bin_info in enumerate(radius_bins):
            rows.append(
                {
                    "kind": kind,
                    "frequency_Hz": condition["frequency_Hz"],
                    "pressure_Pa": condition["pressure_Pa"],
                    "state": state,
                    "radius_bin": bin_idx,
                    "radius_center_um": float(bin_info["radius_center_m"]) * 1.0e6,
                    "mean_population_fraction": float(matrix[state_idx, bin_idx]),
                }
            )
    return rows


def _condition_metric_row(condition: dict) -> dict:
    true = condition["true"]
    pred = condition["pred"]
    abs_error = condition["abs_error"]
    return {
        "frequency_Hz": condition["frequency_Hz"],
        "pressure_Pa": condition["pressure_Pa"],
        "rows": condition["rows"],
        "radius_state_mae": float(abs_error.mean()),
        "radius_state_rmse": float(np.sqrt(np.mean(np.square(pred - true)))),
        "radius_state_total_variation": float(0.5 * abs_error.sum()),
        "max_abs_error": float(abs_error.max()),
        "true_s4_fraction": float(true[-1, :].sum()),
        "pred_s4_fraction": float(pred[-1, :].sum()),
    }


def _caption_and_notes(metrics: pd.DataFrame, output_png: Path, output_pdf: Path) -> str:
    mean_mae = metrics["radius_state_mae"].mean()
    mean_tv = metrics["radius_state_total_variation"].mean()
    return "\n".join(
        [
            "# Figure 4 Radius-Binned Latent Population",
            "",
            "## Files",
            "",
            f"- PNG: `{output_png.relative_to(ROOT)}`",
            f"- PDF: `{output_pdf.relative_to(ROOT)}`",
            "- Panel data: `results/figures/fig4_radius_binned_latent_population_v2/panel_data_radius_state_condition_summary.csv`",
            "- Condition metrics: `results/figures/fig4_radius_binned_latent_population_v2/condition_metrics.csv`",
            "",
            "## Caption Draft",
            "",
            "Radius-binned latent active bubble population predicted by the LABP closure on held-out virtual worlds. "
            "Columns show representative low/high-pressure conditions at low and mid ultrasound frequencies. "
            "The first row shows the simulation-generated latent distribution, the second row shows the amortized LABP prediction, "
            "and the third row shows the absolute fraction error on the same radius-state grid. "
            "The figure is intended to demonstrate that the closure recovers not only integrated observables but also the interpretable "
            "radius-state decomposition used by the state-resolved model.",
            "",
            "## Numeric Summary",
            "",
            f"- Mean radius-state MAE across displayed conditions: {mean_mae:.5f}.",
            f"- Mean radius-state total variation across displayed conditions: {mean_tv:.5f}.",
            "",
            metrics.to_markdown(index=False),
            "",
            "## Interpretation Guardrail",
            "",
            "The plotted distribution is a physically constrained latent closure, not a direct recovery of a uniquely true experimental bubble population.",
            "",
        ]
    )


if __name__ == "__main__":
    main()

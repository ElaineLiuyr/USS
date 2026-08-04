#!/usr/bin/env python3
"""Build the state-free, dimensionless, radius-only manuscript figure suite.

Only the corrected v3 artifacts are admitted:

* the independent 100k single-bubble reference ensemble;
* state-free macroscopic targets and their radius-only quadrature bookkeeping;
* five condition-grouped prediction splits for the compact LABP model;
* the parameter-matched direct network used as an internal architectural control;
* frozen normalization and target-separation audit records.

No diagnostic ``pi_*`` field, state decomposition, generator response-factor
label, legacy aggregate H2O2 proxy, or old radius--state model result is read.
The script writes vector PDF and 600 dpi PNG figures plus a machine-readable
panel/source/conclusion manifest.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterable

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.chemistry.dimensionless_proxies import append_dimensionless_proxies  # noqa: E402
from plot_style import (  # noqa: E402
    ACADEMIC_PALETTE,
    DOUBLE_COLUMN,
    add_panel_label,
    apply_academic_style,
    clean_axes,
    save_figure,
)


DATA_ROOT = ROOT / "data/virtual_worlds/population_prior_v3_statefree"
COMPARISON_ROOT = ROOT / "results/labp/statefree_primary_comparison"
PROXY_AUDIT = ROOT / "results/proxy_normalization/dimensionless_proxy_reference_audit.json"
SEPARATION_AUDIT = ROOT / "results/proxy_normalization/statefree_target_separation_audit.json"
SINGLE_BUBBLE = ROOT / "data/single_bubble/dataset_v1_100k_low_fidelity.csv"

OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]
OBS_LABEL = {
    "Y_SL": "SL",
    "Y_OH": "OH",
    "Y_H2O2": "H$_2$O$_2$",
    "Y_KI": "KI",
}
OBS_COLORS = dict(zip(OBSERVABLES, ACADEMIC_PALETTE[:4]))
MODEL_COLORS = {
    "population_integral": ACADEMIC_PALETTE[0],
    "direct_capacity_matched": ACADEMIC_PALETTE[1],
}
MODEL_LABELS = {
    "population_integral": "Compact LABP model",
    "direct_capacity_matched": "Direct network",
}
MODEL_MARKERS = {"population_integral": "o", "direct_capacity_matched": "s"}
REACTORS = ["uniform", "standing_wave", "horn_near_field"]
REACTOR_LABELS = ["Uniform", "Standing wave", "Horn near field"]

CHANNELS = [
    ("OH", "Z_OH_low", r"$L^2T$", r"$A_*T_w$"),
    ("H$_2$O$_2$-b", "Z_H2O2_bubble_low", r"$L^2T$", r"$A_*T_w$"),
    ("H$_2$O$_2$-r", "Z_H2O2_recomb_low", r"$L^4T$", r"$A_*^2T_w$"),
    ("SL", "Z_SL_low", r"$L^3T$", r"$V_*T_w$"),
    ("Interface", "Z_interface_low", r"$L^2T$", r"$A_*T_w$"),
    ("Hot loss", "Z_hot_loss_low", r"$L^3T$", r"$V_*T_w$"),
    ("Collapse work", "Z_collapse_work_low", r"$L$", r"$U_*T_w$"),
]
CHANNEL_COLORS = [
    ACADEMIC_PALETTE[2],
    ACADEMIC_PALETTE[4],
    ACADEMIC_PALETTE[3],
    ACADEMIC_PALETTE[0],
    ACADEMIC_PALETTE[5],
    ACADEMIC_PALETTE[1],
    ACADEMIC_PALETTE[6],
]


FIGURE_MANIFEST: dict[str, dict[str, object]] = {
    "Fig1_statefree_workflow": {
        "panels": {
            "a": {
                "source": "src/chemistry/dimensionless_proxies.py and manuscript equations",
                "conclusion": "Unlike native trajectory integrals are normalized by matching measures before any cross-channel sum.",
            },
            "b": {
                "source": "configs/labp_v3_statefree_condition.yaml and src/models/labp_closure.py",
                "conclusion": "The compact LABP model uses a 12-bin nonnegative population integral as its sole output path.",
            },
            "c": {
                "source": "results/proxy_normalization/statefree_target_separation_audit.json",
                "conclusion": "The study design connects the fine-grid LABP formulation with a compact 12-cell model across five held-condition splits.",
            },
        }
    },
    "Fig2_dimensionless_proxy_audit": {
        "panels": {
            "a": {
                "source": "data/single_bubble/dataset_v1_100k_low_fidelity.csv; valid rows after canonical Phi-to-Psi-to-Z conversion",
                "conclusion": "The positive-value 95th percentile is ln(2) for all seven frozen channels by construction.",
            },
            "b": {
                "source": "same canonical Z fields, Spearman correlations over 99,830 valid trajectories",
                "conclusion": "Normalization makes scores dimensionless but does not force identical response structure; hot loss is especially distinct.",
            },
        }
    },
    "Fig3_statefree_target_landscape": {
        "panels": {
            "all": {
                "source": "data/virtual_worlds/population_prior_v3_statefree/macro_observables.csv; median over 15 nuisance worlds per reactor-frequency-pressure condition",
                "conclusion": "The four dimensionless signals have related but non-identical operating maps across reactor templates; inactive zero medians are shown explicitly rather than logged.",
            }
        }
    },
    "Fig4_statefree_prediction_agreement": {
        "panels": {
            "a-d": {
                "source": "five seed-specific results/labp/labp_v3_statefree_condition*/predictions_test.csv files listed by seed_metrics.csv",
                "conclusion": "The compact LABP model generalizes to held-out complete conditions across all four signals, with the widest error and split variability for SL.",
            }
        }
    },
    "Fig5_statefree_architectural_control": {
        "panels": {
            "a": {
                "source": "results/labp/statefree_primary_comparison/seed_metrics.csv",
                "conclusion": "The compact LABP model has lower aggregate test MAE on all five paired condition splits.",
            },
            "b": {
                "source": "same paired seed metrics",
                "conclusion": "The aggregate R2 advantage is positive on all five splits, although smaller and variable.",
            },
            "c": {
                "source": "results/labp/statefree_primary_comparison/observable_seed_metrics.csv",
                "conclusion": "The direct-minus-quadrature MAE difference is positive for every signal on average; this is an internal architectural control, not an external benchmark.",
            },
        }
    },
    "Fig6_statefree_radius_contributions": {
        "panels": {
            "a": {
                "source": "data/virtual_worlds/population_prior_v3_statefree/radius_observable_decomposition.csv; observable curves condition on a positive world total",
                "conclusion": "Signal contribution is more concentrated in large-radius cells than population mass alone.",
            },
            "b": {
                "source": "same radius fractions; per-world radius at 50 percent cumulative contribution",
                "conclusion": "OH, H2O2 and KI generally have larger median contributing radii than the population distribution.",
            },
            "c": {
                "source": "same fractions grouped by frequency; contribution-weighted geometric radius",
                "conclusion": "The effective contributing radius decreases strongly with increasing frequency.",
            },
        }
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "manuscript_short/figures",
        help="Destination for PDF and PNG figures.",
    )
    parser.add_argument(
        "--manifest-dir",
        type=Path,
        default=ROOT / "results/figures/statefree_manuscript_suite",
        help="Destination for panel provenance and derived audit summaries.",
    )
    return parser.parse_args()


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _require_columns(frame: pd.DataFrame, required: Iterable[str], path: Path) -> None:
    missing = sorted(set(required) - set(frame.columns))
    if missing:
        raise ValueError(f"{path} is missing required columns: {missing}")


def _save(fig: plt.Figure, output_dir: Path, stem: str) -> None:
    save_figure(
        fig,
        output_dir / f"{stem}.png",
        output_dir / f"{stem}.pdf",
        dpi=600,
    )
    plt.close(fig)


def _box(ax: plt.Axes, xy: tuple[float, float], wh: tuple[float, float], text: str,
         *, fc: str = "#F8FAFC", ec: str = "#64748B", fontsize: float = 7.0,
         lw: float = 0.9, radius: float = 0.015) -> FancyBboxPatch:
    patch = FancyBboxPatch(
        xy,
        wh[0],
        wh[1],
        boxstyle=f"round,pad=0.012,rounding_size={radius}",
        transform=ax.transAxes,
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        clip_on=False,
    )
    ax.add_patch(patch)
    ax.text(
        xy[0] + wh[0] / 2,
        xy[1] + wh[1] / 2,
        text,
        transform=ax.transAxes,
        ha="center",
        va="center",
        fontsize=fontsize,
        color="#172033",
    )
    return patch


def _arrow(ax: plt.Axes, start: tuple[float, float], end: tuple[float, float],
           *, color: str = "#64748B", style: str = "-|>", lw: float = 1.0) -> None:
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            transform=ax.transAxes,
            arrowstyle=style,
            mutation_scale=8,
            linewidth=lw,
            color=color,
            clip_on=False,
        )
    )


def plot_workflow(output_dir: Path, separation: dict) -> None:
    fig = plt.figure(figsize=(DOUBLE_COLUMN, 0.68 * DOUBLE_COLUMN), constrained_layout=True)
    grid = fig.add_gridspec(3, 1, height_ratios=[0.92, 0.92, 0.68], hspace=0.12)
    ax_target = fig.add_subplot(grid[0, 0])
    ax_model = fig.add_subplot(grid[1, 0])
    ax_audit = fig.add_subplot(grid[2, 0])
    for ax in (ax_target, ax_model, ax_audit):
        ax.set_axis_off()

    # Detailed LABP formulation.
    ax_target.set_title("Detailed LABP calculation", loc="left")
    _box(ax_target, (0.01, 0.34), (0.14, 0.35), "Simulated bubble\nmotion\n$(R_0,x,f,P_a)$", fc="#EFF6FF", ec="#3B82F6", fontsize=6.3)
    _box(ax_target, (0.19, 0.34), (0.16, 0.35), "Bubble-motion\nsummaries $\\Phi_j$\n$L^2T$ | $L^4T$ | $L^3T$ | $L$", fc="#FFF7ED", ec="#EA580C", fontsize=6.1)
    _box(ax_target, (0.39, 0.30), (0.22, 0.43), "$\\Psi_j=\\Phi_j/D_j$\nremove units with\nmatching references\n$A_*T_w$, $V_*T_w$, ...", fc="#F0FDF4", ec="#16A34A", fontsize=6.2)
    _box(ax_target, (0.65, 0.34), (0.18, 0.35), "Signal-specific\nresponse kernels\n$Q_m=h_m(Z)$", fc="#F5F3FF", ec="#7C3AED", fontsize=6.1)
    _box(ax_target, (0.87, 0.34), (0.12, 0.35), "Sum across the\nbubble population\n$Y_m=\\sum_i\\bar W_iQ_{m,i}$", fc="#ECFDF5", ec="#059669", fontsize=5.8)
    for x0, x1 in [(0.15, 0.19), (0.35, 0.39), (0.61, 0.65), (0.83, 0.87)]:
        _arrow(ax_target, (x0, 0.515), (x1, 0.515))
    ax_target.text(0.01, 0.08, "Each signal is a separate response-kernel projection of the same bubble population.", transform=ax_target.transAxes, fontsize=6.6, color="#475569")

    # Computational realization.
    ax_model.set_title("Compact 12-cell LABP model", loc="left")
    _box(ax_model, (0.04, 0.35), (0.17, 0.34), "Reactor and\nbubble-population\ninputs", fc="#EFF6FF", ec="#3B82F6", fontsize=6.3)
    _box(ax_model, (0.29, 0.35), (0.15, 0.34), "Shared input-\nprocessing layers", fc="#F8FAFC", ec="#64748B", fontsize=6.4)
    _box(ax_model, (0.52, 0.27), (0.22, 0.50), "$p=\\log_{10}\\nu$\n$g_b=\\mathrm{softmax}(\\ell_b)$\n12 fixed radius bins\n$q_{b,m}=\\log_{10}\\rho_{b,m}$", fc="#ECFDF5", ec="#059669", fontsize=6.3)
    _box(ax_model, (0.82, 0.35), (0.16, 0.34), "$\\widehat Y_m=10^p\\sum_b$\n$g_b10^{q_{b,m}}$\nfour predicted proxies", fc="#FFF7ED", ec="#EA580C", fontsize=6.2)
    for x0, x1 in [(0.21, 0.29), (0.44, 0.52), (0.74, 0.82)]:
        _arrow(ax_model, (x0, 0.52), (x1, 0.52))
    ax_model.text(0.04, 0.08, "The compact model learns four projections while preserving the shared-population sum.", transform=ax_model.transAxes, fontsize=6.5, color="#475569")

    # Computational study design strip.
    ax_audit.set_title("Computational study design", loc="left")
    generation = separation["generation"]
    stats = [
        (f"{generation['worlds']:,}", "simulated\ncases"),
        (f"{generation['conditions']}", "operating\nconditions"),
        ("4", "dosimetry\nresponses"),
        ("12", "bubble-radius\ncells"),
        ("5", "train-test\ndivisions"),
    ]
    for i, (value, label) in enumerate(stats):
        x = 0.01 + i * 0.198
        _box(ax_audit, (x, 0.20), (0.176, 0.50), f"{value}\n{label}", fc="#F8FAFC", ec="#CBD5E1", fontsize=6.0)
    ax_audit.text(0.01, 0.01, "The detailed formulation defines the projection targets used to test the compact approximation.", transform=ax_audit.transAxes, fontsize=6.5, color="#475569")

    for label, ax in zip("abc", (ax_target, ax_model, ax_audit)):
        add_panel_label(ax, label)
    fig.suptitle("Shared-population projections and their compact implementation", fontsize=9.0, fontweight="semibold")
    _save(fig, output_dir, "Fig1_statefree_workflow")


def load_dimensionless_reference() -> pd.DataFrame:
    columns = [
        "frequency_Hz",
        "failure_flag",
        "Phi_OH_low",
        "Phi_H2O2_bubble_low",
        "Phi_H2O2_recomb_low",
        "Phi_SL_low",
        "Phi_interface_low",
        "Phi_red_low",
        "Phi_collapse_work_low",
    ]
    source = pd.read_csv(SINGLE_BUBBLE, usecols=columns)
    source = source.loc[~source["failure_flag"].astype(bool)].copy()
    normalized = append_dimensionless_proxies(source, analyzed_cycles=3.0)
    forbidden = [c for c in normalized.columns if c.startswith("pi_")]
    if forbidden:
        raise AssertionError(f"Unexpected diagnostic-state fields loaded: {forbidden}")
    return normalized


def plot_dimensionless_audit(output_dir: Path, normalized: pd.DataFrame) -> None:
    fig = plt.figure(
        figsize=(DOUBLE_COLUMN, 0.47 * DOUBLE_COLUMN),
        constrained_layout=True,
    )
    gs = fig.add_gridspec(
        2,
        2,
        height_ratios=[0.10, 1.0],
        width_ratios=[1.12, 0.88],
    )
    ax_legend = fig.add_subplot(gs[0, :])
    ax_ecdf = fig.add_subplot(gs[1, 0])
    ax_corr = fig.add_subplot(gs[1, 1])
    ax_legend.set_axis_off()

    # Panel a: positive-value ECDFs; q95 maps to ln(2).
    probabilities = np.linspace(0.001, 0.999, 500)
    for (label, column, _, _), color in zip(CHANNELS, CHANNEL_COLORS):
        values = normalized[column].to_numpy(dtype=float)
        values = values[np.isfinite(values) & (values > 0.0)]
        quantiles = np.quantile(values, probabilities)
        ax_ecdf.plot(quantiles, 100.0 * probabilities, color=color, label=label, linewidth=1.15)
    ax_ecdf.axvline(np.log(2.0), color="#111827", linestyle="--", linewidth=0.9)
    ax_ecdf.text(np.log(2.0) + 0.05, 6, "$\\ln 2$\n95th percentile", fontsize=6.3, color="#111827")
    ax_ecdf.set_xscale("symlog", linthresh=1e-4, linscale=0.8)
    ax_ecdf.set_xlim(0, max(12.5, normalized[[c[1] for c in CHANNELS]].max().max() * 1.03))
    ax_ecdf.set_ylim(0, 100)
    ax_ecdf.set_xlabel("Unit-free scaled score, $Z_j$ (positive values)")
    ax_ecdf.set_ylabel("Within-channel percentile (%)")
    ax_ecdf.set_title(
        f"A  Single-bubble reference data (n={len(normalized):,})",
        loc="left",
    )
    clean_axes(ax_ecdf, grid="both")

    # Panel b: rank structure, intentionally not interpreted as chemistry calibration.
    zcols = [c[1] for c in CHANNELS]
    corr = normalized[zcols].corr(method="spearman").to_numpy(dtype=float)
    image = ax_corr.imshow(corr, vmin=-1, vmax=1, cmap="coolwarm", aspect="equal")
    short_labels = ["OH", "H2O2-b", "H2O2-r", "SL", "Int.", "Loss", "Work"]
    ax_corr.set_xticks(range(len(short_labels)), short_labels, rotation=45, ha="right")
    ax_corr.set_yticks(range(len(short_labels)), short_labels)
    for i in range(len(short_labels)):
        for j in range(len(short_labels)):
            value = corr[i, j]
            ax_corr.text(j, i, f"{value:.2f}", ha="center", va="center", fontsize=5.2, color="white" if abs(value) > 0.62 else "#111827")
    cbar = fig.colorbar(image, ax=ax_corr, fraction=0.045, pad=0.03)
    cbar.set_label("Rank correlation")
    ax_corr.set_title("B  Rank correlations after scaling", loc="left")
    ax_corr.tick_params(length=0)

    handles, labels = ax_ecdf.get_legend_handles_labels()
    ax_legend.legend(
        handles,
        labels,
        loc="center",
        ncol=len(CHANNELS),
        columnspacing=1.4,
        handlelength=1.6,
        frameon=False,
        fontsize=5.8,
    )

    fig.suptitle("Putting LABP response kernels on common unit-free scales", fontsize=9.0, fontweight="semibold")
    _save(fig, output_dir, "Fig2_dimensionless_proxy_audit")


def plot_target_landscape(output_dir: Path, macro: pd.DataFrame) -> None:
    needed = {"reactor_type", "frequency_Hz", "pressure_Pa", *OBSERVABLES}
    _require_columns(macro, needed, DATA_ROOT / "macro_observables.csv")
    grouped = (
        macro.groupby(["reactor_type", "frequency_Hz", "pressure_Pa"], as_index=False)[OBSERVABLES]
        .median()
    )
    frequencies = np.sort(grouped["frequency_Hz"].unique())
    pressures = np.sort(grouped["pressure_Pa"].unique())

    fig, axes = plt.subplots(3, 4, figsize=(DOUBLE_COLUMN, 0.76 * DOUBLE_COLUMN), constrained_layout=True, squeeze=False)
    cmap = mpl.colormaps["viridis"].copy()
    cmap.set_bad("#E5E7EB")
    scales: dict[str, tuple[float, float]] = {}
    for obs in OBSERVABLES:
        positive = grouped.loc[grouped[obs] > 0, obs].to_numpy(dtype=float)
        logs = np.log10(positive)
        scales[obs] = (float(np.quantile(logs, 0.05)), float(np.quantile(logs, 0.95)))

    images: dict[str, mpl.image.AxesImage] = {}
    for row, (reactor, reactor_label) in enumerate(zip(REACTORS, REACTOR_LABELS)):
        subset = grouped.loc[grouped["reactor_type"].eq(reactor)]
        for col, obs in enumerate(OBSERVABLES):
            ax = axes[row, col]
            pivot = subset.pivot(index="pressure_Pa", columns="frequency_Hz", values=obs).reindex(index=pressures, columns=frequencies)
            raw = pivot.to_numpy(dtype=float)
            log_values = np.ma.masked_where(raw <= 0.0, np.log10(np.clip(raw, np.finfo(float).tiny, None)))
            vmin, vmax = scales[obs]
            image = ax.imshow(log_values, origin="lower", aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax)
            images[obs] = image
            if row == 0:
                ax.set_title(OBS_LABEL[obs])
            if col == 0:
                ax.set_ylabel(f"{reactor_label}\nPressure (MPa)")
            elif row == 2:
                ax.set_ylabel("")
            if row == 2:
                ax.set_xlabel("Frequency (kHz)")
            ax.set_xticks(range(len(frequencies)))
            ax.set_xticklabels([f"{f/1e3:g}" for f in frequencies], rotation=45, ha="right")
            if row < 2:
                ax.set_xticklabels([])
            ax.set_yticks(range(len(pressures)))
            ax.set_yticklabels([f"{p/1e6:.2g}" for p in pressures] if col == 0 else [])
            ax.tick_params(length=0)
            if row == 0:
                add_panel_label(ax, chr(ord("a") + col))
    # One colorbar per observable column, shared across reactor rows.
    for col, obs in enumerate(OBSERVABLES):
        cbar = fig.colorbar(images[obs], ax=axes[:, col], location="bottom", shrink=0.78, pad=0.08, aspect=25)
        cbar.set_label("log$_{10}$ median across 15 variations", fontsize=5.8)
        cbar.ax.tick_params(labelsize=5.7)
    fig.suptitle("Simulated dosimetry signals across operating conditions", fontsize=9.0, fontweight="semibold")
    _save(fig, output_dir, "Fig3_statefree_target_landscape")


def summarize_target_landscape(macro: pd.DataFrame, manifest_dir: Path) -> dict[str, object]:
    """Write reproducible rank-reversal and operating-optimum summaries."""

    grouped = (
        macro.groupby(["reactor_type", "frequency_Hz", "pressure_Pa"], as_index=False)[OBSERVABLES]
        .median()
    )
    pair_records: list[dict[str, float | int | str]] = []
    for left_index, left in enumerate(OBSERVABLES):
        for right in OBSERVABLES[left_index + 1:]:
            a = grouped[left].to_numpy(dtype=float)
            b = grouped[right].to_numpy(dtype=float)
            comparable = 0
            discordant = 0
            for index in range(len(grouped) - 1):
                delta_a = a[index + 1:] - a[index]
                delta_b = b[index + 1:] - b[index]
                non_tied = (delta_a != 0.0) & (delta_b != 0.0)
                comparable += int(non_tied.sum())
                discordant += int(((delta_a[non_tied] * delta_b[non_tied]) < 0.0).sum())
            top_count = int(np.ceil(0.10 * len(grouped)))
            top_left = set(np.argsort(a)[-top_count:].tolist())
            top_right = set(np.argsort(b)[-top_count:].tolist())
            pair_records.append(
                {
                    "observable_left": left,
                    "observable_right": right,
                    "comparable_condition_pairs": comparable,
                    "discordant_condition_pairs": discordant,
                    "discordant_fraction": discordant / comparable,
                    "top_decile_count": top_count,
                    "top_decile_overlap_count": len(top_left & top_right),
                    "top_decile_overlap_fraction": len(top_left & top_right) / top_count,
                }
            )
    pairwise = pd.DataFrame.from_records(pair_records)
    pairwise.to_csv(manifest_dir / "target_landscape_pairwise_ordering.csv", index=False)

    optimum_records: list[dict[str, float | str]] = []
    for observable in OBSERVABLES:
        maxima = grouped.loc[
            grouped.groupby(["reactor_type", "pressure_Pa"])[observable].idxmax(),
            ["reactor_type", "pressure_Pa", "frequency_Hz"],
        ].copy()
        maxima["observable"] = observable
        optimum_records.extend(maxima.to_dict("records"))
    optimum = pd.DataFrame.from_records(optimum_records)
    optimum.to_csv(manifest_dir / "target_landscape_optimum_frequency.csv", index=False)
    optimum_counts: dict[str, dict[str, int]] = {}
    for observable in OBSERVABLES:
        counts = (
            optimum.loc[optimum["observable"].eq(observable), "frequency_Hz"]
            .value_counts()
            .sort_index()
        )
        optimum_counts[observable] = {
            f"{frequency / 1e3:g}": int(count) for frequency, count in counts.items()
        }
    return {
        "condition_medians": int(len(grouped)),
        "nuisance_worlds_per_condition": int(
            macro.groupby(["reactor_type", "frequency_Hz", "pressure_Pa"]).size().iloc[0]
        ),
        "positive_condition_medians": {
            observable: int((grouped[observable] > 0.0).sum()) for observable in OBSERVABLES
        },
        "pairwise_ordering_definition": (
            "For each observable pair, compare all condition pairs for which neither "
            "observable is tied; a reversal has opposite-signed median differences."
        ),
        "pairwise_ordering": pair_records,
        "top_decile_definition": "The top 15=ceil(0.10*144) condition medians per observable.",
        "optimum_frequency_definition": (
            "Frequency maximizing the 15-world nuisance median within each of 18 "
            "reactor-template by pressure groups; frequencies are reported in kHz."
        ),
        "optimum_frequency_counts_kHz": optimum_counts,
        "pairwise_ordering_csv": "target_landscape_pairwise_ordering.csv",
        "optimum_frequency_csv": "target_landscape_optimum_frequency.csv",
    }


def load_seed_predictions(seed_metrics: pd.DataFrame, model: str) -> pd.DataFrame:
    pieces: list[pd.DataFrame] = []
    rows = seed_metrics.loc[seed_metrics["model"].eq(model)].sort_values("seed")
    if len(rows) != 5:
        raise ValueError(f"Expected five paired runs for {model}, found {len(rows)}")
    for row in rows.itertuples(index=False):
        path = ROOT / str(row.result_dir) / "predictions_test.csv"
        frame = pd.read_csv(path)
        _require_columns(
            frame,
            {"world_id", "condition_id", *[f"{o}_true_log10" for o in OBSERVABLES], *[f"{o}_pred_log10" for o in OBSERVABLES]},
            path,
        )
        frame["seed"] = int(row.seed)
        pieces.append(frame)
    return pd.concat(pieces, ignore_index=True)


def plot_prediction_agreement(output_dir: Path, predictions: pd.DataFrame, observable_metrics: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(DOUBLE_COLUMN, 0.72 * DOUBLE_COLUMN), constrained_layout=True)
    for label, obs, ax in zip("abcd", OBSERVABLES, axes.flat):
        x = predictions[f"{obs}_true_log10"].to_numpy(dtype=float)
        y = predictions[f"{obs}_pred_log10"].to_numpy(dtype=float)
        finite = np.isfinite(x) & np.isfinite(y)
        x, y = x[finite], y[finite]
        low = float(min(np.quantile(x, 0.001), np.quantile(y, 0.001)))
        high = float(max(np.quantile(x, 0.999), np.quantile(y, 0.999)))
        pad = 0.03 * (high - low)
        low, high = low - pad, high + pad
        hb = ax.hexbin(x, y, gridsize=43, mincnt=1, bins="log", cmap="Blues", linewidths=0.0, extent=(low, high, low, high))
        ax.plot([low, high], [low, high], linestyle="--", color="#D55E00", linewidth=0.9)
        metrics = observable_metrics.loc[
            observable_metrics["model"].eq("population_integral") & observable_metrics["observable"].eq(obs)
        ]
        mae_mean = metrics["test_log10_mae"].mean()
        mae_sd = metrics["test_log10_mae"].std(ddof=1)
        r2_mean = metrics["test_log10_r2"].mean()
        r2_sd = metrics["test_log10_r2"].std(ddof=1)
        ax.text(
            0.04,
            0.96,
            f"MAE {mae_mean:.3f} ± {mae_sd:.3f}\n$R^2$ {r2_mean:.3f} ± {r2_sd:.3f}",
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=6.6,
            bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": "#CBD5E1", "alpha": 0.88},
        )
        ax.set_xlim(low, high)
        ax.set_ylim(low, high)
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(OBS_LABEL[obs])
        ax.set_xlabel("Simulated log$_{10}$ signal")
        ax.set_ylabel("Predicted log$_{10}$ signal")
        add_panel_label(ax, label)
        clean_axes(ax, grid="both")
    fig.suptitle("Predictions for operating conditions excluded from training", fontsize=9.0, fontweight="semibold")
    fig.text(0.5, -0.01, "Hexagons combine five test sets (360 cases each); statistics are mean ± SD across the five tests.", ha="center", fontsize=6.3, color="#475569")
    _save(fig, output_dir, "Fig4_statefree_prediction_agreement")


def _paired_slope(ax: plt.Axes, seed_metrics: pd.DataFrame, metric: str, ylabel: str, title: str) -> None:
    order = ["population_integral", "direct_capacity_matched"]
    paired = seed_metrics.pivot(index="seed", columns="model", values=metric).sort_index().reindex(columns=order)
    for _, row in paired.iterrows():
        ax.plot([0, 1], row.to_numpy(dtype=float), color="#94A3B8", linewidth=0.9, zorder=1)
    for idx, model in enumerate(order):
        vals = paired[model].to_numpy(dtype=float)
        ax.scatter(np.full(len(vals), idx), vals, s=27, marker=MODEL_MARKERS[model], facecolor=MODEL_COLORS[model], edgecolor="white", linewidth=0.5, zorder=3)
        ax.errorbar(idx, vals.mean(), yerr=vals.std(ddof=1), marker="D", markersize=4.5, markerfacecolor="white", markeredgecolor="#111827", color="#111827", linewidth=0.8, capsize=3, zorder=4)
    ax.set_xticks([0, 1], ["Compact LABP\nmodel", "Direct\nnetwork"])
    ax.set_xlim(-0.25, 1.25)
    ax.set_ylabel(ylabel)
    ax.set_title(title, loc="left")
    clean_axes(ax, grid="y")


def plot_architectural_control(output_dir: Path, seed_metrics: pd.DataFrame, observable_metrics: pd.DataFrame, paired_contrasts: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(DOUBLE_COLUMN, 0.42 * DOUBLE_COLUMN), constrained_layout=True, gridspec_kw={"width_ratios": [0.82, 0.82, 1.36]})
    _paired_slope(axes[0], seed_metrics, "test_log10_mae", "Test log$_{10}$ MAE", "A  Overall prediction error")
    _paired_slope(axes[1], seed_metrics, "test_log10_r2", "Test log-scale $R^2$", "B  Overall explained variance")

    pivot = observable_metrics.pivot_table(index=["seed", "observable"], columns="model", values="test_log10_mae").reset_index()
    pivot["difference"] = pivot["direct_capacity_matched"] - pivot["population_integral"]
    positions = np.arange(len(OBSERVABLES))
    for idx, obs in enumerate(OBSERVABLES):
        values = pivot.loc[pivot["observable"].eq(obs)].sort_values("seed")["difference"].to_numpy(dtype=float)
        jitter = np.linspace(-0.07, 0.07, len(values))
        axes[2].scatter(np.full(len(values), idx) + jitter, values, s=20, facecolor=OBS_COLORS[obs], edgecolor="white", linewidth=0.4, alpha=0.75, zorder=2)
        axes[2].errorbar(idx, values.mean(), yerr=values.std(ddof=1), marker="D", markersize=4.5, markerfacecolor="white", markeredgecolor=OBS_COLORS[obs], color=OBS_COLORS[obs], linewidth=1.0, capsize=3, zorder=3)
    axes[2].axhline(0, color="#111827", linewidth=0.8)
    axes[2].set_xticks(positions, [OBS_LABEL[o] for o in OBSERVABLES])
    axes[2].set_ylabel("Direct − LABP test MAE")
    axes[2].set_title("C  Error reduction for each signal", loc="left")
    axes[2].text(0.98, 0.96, "positive = lower LABP error", transform=axes[2].transAxes, ha="right", va="top", fontsize=6.2, color="#475569")
    clean_axes(axes[2], grid="y")

    aggregate = paired_contrasts.loc[paired_contrasts["record_type"].eq("aggregate")]
    if len(aggregate) == 1:
        row = aggregate.iloc[0]
        fig.text(0.5, -0.015, f"Mean MAE reduction with LABP = {row['mae_difference_comparator_minus_integral']:+.3f}; 95% interval {row['mae_bootstrap_ci_low']:.3f} to {row['mae_bootstrap_ci_high']:.3f}.", ha="center", fontsize=6.3, color="#475569")
    fig.suptitle("Compact LABP model versus a same-size direct network", fontsize=9.0, fontweight="semibold")
    _save(fig, output_dir, "Fig5_statefree_architectural_control")


def _per_world_radius_summaries(radius: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    keys = ["condition_id", "world_id"]
    fraction_columns = ["population_fraction", *[f"{o}_fraction" for o in OBSERVABLES]]
    records: list[dict[str, float | int | str]] = []
    for (condition_id, world_id), group in radius.groupby(keys, sort=False):
        group = group.sort_values("radius_bin")
        centers_um = group["radius_center_m"].to_numpy(dtype=float) * 1e6
        meta = {
            "condition_id": int(condition_id),
            "world_id": int(world_id),
            "frequency_Hz": float(group["frequency_Hz"].iloc[0]),
            "pressure_Pa": float(group["pressure_Pa"].iloc[0]),
            "reactor_type": str(group["reactor_type"].iloc[0]),
        }
        for column in fraction_columns:
            fractions = group[column].to_numpy(dtype=float)
            total = float(np.nansum(fractions))
            if not np.isfinite(total) or total < 0.99:
                continue
            fractions = fractions / total
            cumulative = np.cumsum(fractions)
            index = min(int(np.searchsorted(cumulative, 0.5)), len(centers_um) - 1)
            records.append(
                meta
                | {
                    "component": column,
                    "r50_um": float(centers_um[index]),
                    "geometric_radius_um": float(np.exp(np.sum(fractions * np.log(centers_um)))),
                }
            )
    summary = pd.DataFrame.from_records(records)

    mean_records: list[dict[str, float | str]] = []
    for column in fraction_columns:
        totals = radius.groupby(keys)[column].transform("sum")
        valid = totals >= 0.99
        subset = radius.loc[valid]
        means = subset.groupby("radius_bin", as_index=False).agg(
            radius_center_m=("radius_center_m", "first"),
            mean_fraction=(column, "mean"),
        )
        means["component"] = column
        mean_records.extend(means.to_dict("records"))
    means = pd.DataFrame.from_records(mean_records)
    return summary, means


def plot_radius_contributions(output_dir: Path, radius: pd.DataFrame, separation: dict, manifest_dir: Path) -> dict[str, object]:
    required = {
        "condition_id", "world_id", "reactor_type", "frequency_Hz", "pressure_Pa",
        "radius_bin", "radius_center_m", "population_fraction", *[f"{o}_fraction" for o in OBSERVABLES],
    }
    _require_columns(radius, required, DATA_ROOT / "radius_observable_decomposition.csv")
    summary, means = _per_world_radius_summaries(radius)
    summary.to_csv(manifest_dir / "radius_contribution_world_summaries.csv", index=False)

    component_order = ["population_fraction", *[f"{o}_fraction" for o in OBSERVABLES]]
    component_labels = {"population_fraction": "Population mass", **{f"{o}_fraction": OBS_LABEL[o] for o in OBSERVABLES}}
    component_colors = {"population_fraction": "#64748B", **{f"{o}_fraction": OBS_COLORS[o] for o in OBSERVABLES}}

    r50_statistics: dict[str, dict[str, float | int]] = {}
    large_radius_statistics: dict[str, dict[str, float | int]] = {}
    large_center_threshold_um = 7.2
    keys = ["condition_id", "world_id"]
    for component in component_order:
        values = summary.loc[summary["component"].eq(component), "r50_um"].to_numpy(dtype=float)
        r50_statistics[component] = {
            "valid_worlds": int(len(values)),
            "median_um": float(np.median(values)),
            "q25_um": float(np.quantile(values, 0.25)),
            "q75_um": float(np.quantile(values, 0.75)),
        }
        totals = radius.groupby(keys)[component].sum()
        large = (
            radius.loc[radius["radius_center_m"] * 1e6 >= large_center_threshold_um]
            .groupby(keys)[component]
            .sum()
        )
        fractions = pd.DataFrame({"total": totals, "large": large}).fillna(0.0)
        fractions = fractions.loc[fractions["total"] >= 0.99]
        shares = fractions["large"].to_numpy(dtype=float) / fractions["total"].to_numpy(dtype=float)
        large_radius_statistics[component] = {
            "valid_worlds": int(len(shares)),
            "median_fraction": float(np.median(shares)),
            "q25_fraction": float(np.quantile(shares, 0.25)),
            "q75_fraction": float(np.quantile(shares, 0.75)),
        }

    fig = plt.figure(figsize=(DOUBLE_COLUMN, 0.66 * DOUBLE_COLUMN), constrained_layout=True)
    gs = fig.add_gridspec(
        3,
        2,
        height_ratios=[0.10, 1.0, 0.90],
        width_ratios=[1.16, 0.84],
    )
    ax_legend = fig.add_subplot(gs[0, :])
    ax_frac = fig.add_subplot(gs[1, 0])
    ax_r50 = fig.add_subplot(gs[1, 1])
    ax_freq = fig.add_subplot(gs[2, :])
    ax_legend.set_axis_off()

    for component in component_order:
        part = means.loc[means["component"].eq(component)].sort_values("radius_center_m")
        ax_frac.plot(part["radius_center_m"] * 1e6, part["mean_fraction"], marker="o", markersize=3.0, color=component_colors[component], label=component_labels[component])
    ax_frac.set_xscale("log")
    ax_frac.set_xticks([0.1, 0.3, 1, 3, 10, 30], ["0.1", "0.3", "1", "3", "10", "30"])
    ax_frac.set_xlabel("Bubble-radius interval center ($\\mu$m)")
    ax_frac.set_ylabel("Mean fraction of total contribution")
    ax_frac.set_title("A  Signals emphasize different bubble sizes", loc="left")
    clean_axes(ax_frac, grid="both")

    box_values = [summary.loc[summary["component"].eq(c), "r50_um"].to_numpy(dtype=float) for c in component_order]
    box = ax_r50.boxplot(box_values, positions=np.arange(len(component_order)), widths=0.55, showfliers=False, patch_artist=True, medianprops={"color": "#111827", "linewidth": 1.0})
    for patch, component in zip(box["boxes"], component_order):
        patch.set_facecolor(component_colors[component])
        patch.set_alpha(0.68)
        patch.set_edgecolor("#334155")
    ax_r50.set_yscale("log")
    ax_r50.set_yticks([1, 3, 10, 30], ["1", "3", "10", "30"])
    ax_r50.set_xticks(np.arange(len(component_order)), [component_labels[c] for c in component_order], rotation=35, ha="right")
    ax_r50.set_ylabel("Radius below 50% contribution ($\\mu$m)")
    ax_r50.set_title("B  Radius at 50% cumulative contribution", loc="left")
    clean_axes(ax_r50, grid="y")

    for component in component_order:
        part = summary.loc[summary["component"].eq(component)]
        grouped = part.groupby("frequency_Hz")["geometric_radius_um"]
        centers = grouped.median()
        low = grouped.quantile(0.25)
        high = grouped.quantile(0.75)
        x = centers.index.to_numpy(dtype=float) / 1e3
        ax_freq.plot(x, centers.to_numpy(dtype=float), marker="o", markersize=3.0, color=component_colors[component], label=component_labels[component])
        ax_freq.fill_between(x, low.to_numpy(dtype=float), high.to_numpy(dtype=float), color=component_colors[component], alpha=0.10, linewidth=0)
    ax_freq.set_xscale("log")
    ax_freq.set_yscale("log")
    ax_freq.set_xticks([20, 40, 80, 150, 300, 500, 1000, 2000], ["20", "40", "80", "150", "300", "500", "1000", "2000"], rotation=35, ha="right")
    ax_freq.set_yticks([1, 3, 10, 30], ["1", "3", "10", "30"])
    ax_freq.set_xlabel("Frequency (kHz)")
    ax_freq.set_ylabel("Geometric-mean radius ($\\mu$m)")
    ax_freq.set_title("C  Frequency shifts the contributing radius range", loc="left")
    clean_axes(ax_freq, grid="both")

    handles, labels = ax_frac.get_legend_handles_labels()
    ax_legend.legend(
        handles,
        labels,
        loc="center",
        ncol=len(component_order),
        columnspacing=1.8,
        handlelength=1.6,
        frameon=False,
    )

    fig.suptitle("Bubble sizes contributing to each LABP signal", fontsize=9.0, fontweight="semibold")
    _save(fig, output_dir, "Fig6_statefree_radius_contributions")
    return {
        "r50_definition": (
            "Per-world discrete radius-bin center where cumulative normalized "
            "population or observable contribution first reaches 0.5."
        ),
        "r50_by_component": r50_statistics,
        "large_radius_definition": (
            f"Per-world contribution share from cells with radius_center_um >= "
            f"{large_center_threshold_um:g}; observable summaries condition on a positive total."
        ),
        "large_radius_share_by_component": large_radius_statistics,
        "fraction_sum_max_absolute_error": float(
            separation["decomposition"]["max_fraction_sum_error"]
        ),
        "macro_reconstruction_max_relative_error": float(
            separation["decomposition"]["max_relative_macro_reconstruction_error"]
        ),
    }


def write_manifest(manifest_dir: Path, derived: dict[str, object]) -> None:
    manifest_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "scope": "state-free, dimensionless, radius-only primary manuscript figures",
        "forbidden_inputs_not_read": [
            "diagnostic pi_* columns",
            "latent_state_decomposition.csv",
            "radius_state_decomposition.csv",
            "generator cell-response or factor labels",
            "legacy Phi_H2O2_low aggregate",
            "old 12x5 radius-state model results",
        ],
        "figures": FIGURE_MANIFEST,
        "derived_checks": derived,
    }
    (manifest_dir / "figure_manifest.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [
        "# State-free manuscript figure suite",
        "",
        "All panels use the corrected dimensionless, state-free, radius-only pathway. Diagnostic state columns and generator-factor labels are not read.",
        "",
    ]
    for stem, record in FIGURE_MANIFEST.items():
        lines.extend([f"## {stem}", ""])
        for panel, detail in record["panels"].items():
            lines.extend([
                f"- Panel {panel} source: {detail['source']}",
                f"- Panel {panel} conclusion: {detail['conclusion']}",
                "",
            ])
    (manifest_dir / "README.md").write_text("\n".join(lines), encoding="utf-8")


def write_derived_statistics(
    manifest_dir: Path,
    landscape: dict[str, object],
    radius: dict[str, object],
) -> None:
    """Persist every numeric statement used to interpret Figs. 3 and 6."""

    payload = {
        "generated_by": "scripts/plot_statefree_manuscript_suite.py",
        "scope": "state-free virtual-target landscapes and radius-only target decomposition",
        "target_landscape": landscape,
        "radius_contributions": radius,
    }
    (manifest_dir / "derived_statistics.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    args = parse_args()
    output_dir = args.output_dir.resolve()
    manifest_dir = args.manifest_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    apply_academic_style(1.0)

    proxy_audit = _read_json(PROXY_AUDIT)
    separation = _read_json(SEPARATION_AUDIT)
    if not proxy_audit.get("audit_pass") or not separation.get("audit_pass"):
        raise RuntimeError("Refusing to plot a manuscript suite from a failed corrected-path audit.")

    macro = pd.read_csv(DATA_ROOT / "macro_observables.csv")
    radius = pd.read_csv(DATA_ROOT / "radius_observable_decomposition.csv")
    seed_metrics = pd.read_csv(COMPARISON_ROOT / "seed_metrics.csv")
    observable_metrics = pd.read_csv(COMPARISON_ROOT / "observable_seed_metrics.csv")
    paired_contrasts = pd.read_csv(COMPARISON_ROOT / "paired_contrasts.csv")
    normalized = load_dimensionless_reference()
    predictions = load_seed_predictions(seed_metrics, "population_integral")
    landscape_summary = summarize_target_landscape(macro, manifest_dir)

    plot_workflow(output_dir, separation)
    plot_dimensionless_audit(output_dir, normalized)
    plot_target_landscape(output_dir, macro)
    plot_prediction_agreement(output_dir, predictions, observable_metrics)
    plot_architectural_control(output_dir, seed_metrics, observable_metrics, paired_contrasts)
    radius_statistics = plot_radius_contributions(
        output_dir, radius, separation, manifest_dir
    )
    write_derived_statistics(manifest_dir, landscape_summary, radius_statistics)

    generated = [stem for stem in FIGURE_MANIFEST]
    derived = {
        "proxy_audit_pass": bool(proxy_audit["audit_pass"]),
        "target_separation_audit_pass": bool(separation["audit_pass"]),
        "single_bubble_valid_rows": int(len(normalized)),
        "virtual_world_rows": int(len(macro)),
        "virtual_conditions": int(macro["condition_id"].nunique()),
        "pooled_integral_test_rows": int(len(predictions)),
        "paired_split_seeds": int(seed_metrics["seed"].nunique()),
        "target_landscape_summary": landscape_summary,
        "derived_statistics_json": "derived_statistics.json",
        "generated_stems": generated,
    }
    write_manifest(manifest_dir, derived)
    print(json.dumps(derived, indent=2))


if __name__ == "__main__":
    main()

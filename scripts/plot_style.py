"""Shared Seaborn/Matplotlib helpers for Elsevier-ready LABP figures.

Figures are drawn at their intended final width so that type, line weights and
markers are not unintentionally reduced during manuscript layout.  Statistical
graphics use Seaborn's paper context; schematic and heat-map layers remain in
Matplotlib so that their geometry and vector output are preserved.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

try:
    import seaborn as sns
except ImportError:  # pragma: no cover - fallback for minimal environments.
    sns = None


MM_TO_INCH = 1.0 / 25.4
SINGLE_COLUMN = 90 * MM_TO_INCH
ONE_AND_HALF_COLUMN = 140 * MM_TO_INCH
DOUBLE_COLUMN = 190 * MM_TO_INCH

# Okabe--Ito-derived ordering: distinct under the common red/green colour-
# vision deficiencies and still separable in greyscale by luminance/geometry.
ACADEMIC_PALETTE = [
    "#0072B2",  # blue
    "#D55E00",  # vermillion
    "#009E73",  # bluish green
    "#CC79A7",  # reddish purple
    "#E69F00",  # orange
    "#56B4E9",  # sky blue
    "#707070",  # neutral grey
]

STATE_PALETTE = {
    "s0_low_activity": "#858B90",
    "s1_interfacial_ros": "#009E73",
    "s2_radical_producing": "#E69F00",
    "s3_sl_active": "#0072B2",
    "s4_over_hot_consuming": "#D55E00",
}


def apply_academic_style(font_scale: float = 1.0) -> None:
    """Apply the common Seaborn paper theme used by all manuscript figures."""
    rc = {
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 7.5 * font_scale,
        "axes.titlesize": 8.2 * font_scale,
        "axes.titleweight": "semibold",
        "axes.titlepad": 5.0,
        "axes.labelsize": 7.5 * font_scale,
        "xtick.labelsize": 6.8 * font_scale,
        "ytick.labelsize": 6.8 * font_scale,
        "legend.fontsize": 6.8 * font_scale,
        "figure.titlesize": 9.0 * font_scale,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.linewidth": 0.7,
        "axes.edgecolor": "#2f3437",
        "axes.labelcolor": "#1f2326",
        "xtick.color": "#2f3437",
        "ytick.color": "#2f3437",
        "xtick.major.width": 0.55,
        "ytick.major.width": 0.55,
        "xtick.major.size": 2.8,
        "ytick.major.size": 2.8,
        "grid.color": "#d9dde1",
        "grid.linewidth": 0.45,
        "grid.alpha": 0.75,
        "lines.linewidth": 1.2,
        "lines.markersize": 4.0,
        "lines.markeredgewidth": 0.45,
        "patch.linewidth": 0.45,
        "legend.frameon": False,
        "legend.handlelength": 1.4,
        "legend.handletextpad": 0.35,
        "legend.borderaxespad": 0.3,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "mathtext.fontset": "dejavusans",
        "savefig.dpi": 600,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.04,
    }
    if sns is not None:
        sns.set_theme(context="paper", style="ticks", palette=ACADEMIC_PALETTE, rc=rc)
    else:
        plt.rcParams.update(rc)


def clean_axes(ax: plt.Axes, grid: str | None = "y", despine: bool = True) -> None:
    """Apply consistent axis cleanup after plotting."""
    if grid == "both":
        ax.grid(True, axis="both")
    elif grid in {"x", "y"}:
        ax.grid(True, axis=grid)
    else:
        ax.grid(False)
    ax.set_axisbelow(True)
    if despine and sns is not None:
        sns.despine(ax=ax)


def add_panel_label(
    ax: plt.Axes,
    label: str,
    *,
    x: float = -0.10,
    y: float = 1.04,
) -> None:
    ax.text(
        x,
        y,
        label.upper(),
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=8.4,
        fontweight="bold",
        color="#111827",
    )


def save_figure(
    fig: plt.Figure,
    png: str | Path | None = None,
    pdf: str | Path | None = None,
    *,
    dpi: int = 600,
    bbox_inches: str = "tight",
    pad_inches: float = 0.04,
) -> None:
    """Save figure in journal-friendly raster and vector formats."""
    if png is not None:
        Path(png).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(png, dpi=dpi, bbox_inches=bbox_inches, pad_inches=pad_inches)
    if pdf is not None:
        Path(pdf).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(pdf, bbox_inches=bbox_inches, pad_inches=pad_inches)

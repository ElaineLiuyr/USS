"""Plot Figure 1 framework for the LABP manuscript draft."""

from __future__ import annotations

from pathlib import Path
import json

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


ROOT = Path(__file__).resolve().parents[1]
FIGDIR = ROOT / "figures" / "draft"
OUTDIR = ROOT / "results" / "figures" / "fig1_framework_v1"


def main() -> None:
    FIGDIR.mkdir(parents=True, exist_ok=True)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(15.5, 8.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    colors = {
        "input": "#e8eef6",
        "physics": "#e6f1ec",
        "latent": "#fff3d7",
        "observable": "#f7e6e2",
        "validation": "#ece8f5",
        "constraint": "#f4f4f4",
        "edge": "#374151",
        "arrow": "#4b5563",
    }

    boxes = {
        "inputs": box(ax, 0.045, 0.69, 0.16, 0.18, "Operating conditions\nand uncertainty", "f, P, reactor, fluid\nnuclei, gas saturation\nacoustic coupling", colors["input"]),
        "field": box(ax, 0.255, 0.69, 0.17, 0.18, "Idealized acoustic field", "uniform / standing wave / horn\nPa0(x) + attenuation\nPa_eff(x)", colors["physics"]),
        "single": box(ax, 0.475, 0.69, 0.18, 0.18, "Single-bubble\nchemo-dynamics", "Keller-Miksis + thermal proxy\nS_phi(R0, Pa_eff, f) -> q_phi\nfailure-risk flag", colors["physics"]),
        "states": box(ax, 0.705, 0.69, 0.18, 0.18, "Physics-defined states", "s0 low activity\ns1 interfacial ROS\ns2 radical producing\ns3 SL-active\ns4 over-hot consuming", colors["latent"]),
        "labp": box(ax, 0.315, 0.39, 0.34, 0.19, "State-resolved LABP closure", "n_theta(x, R0, s | xi, u)\nmixture-lognormal radius density\nstate prior: pi_theta proportional to pi_phys exp(r_theta)", colors["latent"]),
        "constraints": box(ax, 0.045, 0.36, 0.20, 0.22, "Physical constraints", "energy budget\ncavitation threshold\nshielding / attenuation\nstate-prior KL\nspatial smoothness", colors["constraint"]),
        "heads": box(ax, 0.725, 0.36, 0.22, 0.22, "Observable heads", "SL: hot collapse emission\nOH/TA: escaping radicals\nH2O2: generation - consumption\nKI/I3-: net oxidation\nSCL: correlation-only check", colors["observable"]),
        "training": box(ax, 0.185, 0.10, 0.26, 0.17, "Simulation-only training", "single-bubble maps -> surrogate\npopulation-prior worlds -> closure\nablations test state, shielding,\nradius dynamics and scalar activity", colors["physics"]),
        "lit": box(ax, 0.555, 0.10, 0.29, 0.17, "External literature model checking", "Kanthale: SL / H2O2 trends\nRSC 2025: correlation matrix\nJuretic: OH/TA batch-flow and flow-rate proxy\nNo literature fitting", colors["validation"]),
    }

    arrow(ax, boxes["inputs"], boxes["field"])
    arrow(ax, boxes["field"], boxes["single"])
    arrow(ax, boxes["single"], boxes["states"])
    arrow(ax, boxes["single"], boxes["labp"], start="bottom", end="top")
    arrow(ax, boxes["states"], boxes["labp"], start="bottom", end="top")
    arrow(ax, boxes["constraints"], boxes["labp"])
    arrow(ax, boxes["labp"], boxes["heads"])
    arrow(ax, boxes["training"], boxes["labp"], start="top", end="bottom")
    arrow(ax, boxes["heads"], boxes["lit"], start="bottom", end="top")
    arrow(ax, boxes["labp"], boxes["lit"], start="bottom", end="top")

    ax.text(
        0.5,
        0.955,
        "A physics-constrained latent active bubble population closure for non-equivalent sonochemical observables",
        ha="center",
        va="center",
        fontsize=14,
        fontweight="bold",
        color="#111827",
    )
    ax.text(
        0.5,
        0.925,
        "Core hypothesis: SL, OH, H2O2, KI and SCL are state-dependent integrals over hidden bubble subpopulations, not a single activity scalar.",
        ha="center",
        va="center",
        fontsize=10,
        color="#374151",
    )

    panel_data = {
        "title": "LABP framework",
        "training_rule": "literature data are not used for fitting",
        "observables": ["SL", "OH/TA", "H2O2", "KI/I3-", "SCL correlation check"],
        "latent_states": ["s0_low_activity", "s1_interfacial_ros", "s2_radical_producing", "s3_sl_active", "s4_over_hot_consuming"],
        "constraints": ["energy_budget", "cavitation_threshold", "shielding_attenuation", "state_prior_KL", "spatial_smoothness"],
        "external_checks": ["Kanthale_2008", "RSC_2025", "Juretic_2015"],
    }
    (OUTDIR / "panel_data.json").write_text(json.dumps(panel_data, indent=2), encoding="utf-8")

    png = FIGDIR / "Fig1_framework_v1.png"
    pdf = FIGDIR / "Fig1_framework_v1.pdf"
    fig.savefig(png, dpi=240, bbox_inches="tight")
    fig.savefig(pdf, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {png}")
    print(f"Wrote {pdf}")
    print(f"Wrote {OUTDIR / 'panel_data.json'}")


def box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    body: str,
    facecolor: str,
) -> tuple[float, float, float, float]:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.012,rounding_size=0.012",
        linewidth=1.25,
        edgecolor="#334155",
        facecolor=facecolor,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h - 0.036, title, ha="center", va="top", fontsize=10.2, fontweight="bold", color="#111827")
    ax.text(x + w / 2, y + h - 0.078, body, ha="center", va="top", fontsize=8.4, color="#374151", linespacing=1.25)
    return (x, y, w, h)


def anchor(rect: tuple[float, float, float, float], side: str) -> tuple[float, float]:
    x, y, w, h = rect
    if side == "left":
        return (x, y + h / 2)
    if side == "right":
        return (x + w, y + h / 2)
    if side == "top":
        return (x + w / 2, y + h)
    if side == "bottom":
        return (x + w / 2, y)
    raise ValueError(side)


def arrow(
    ax: plt.Axes,
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
    start: str = "right",
    end: str = "left",
) -> None:
    x0, y0 = anchor(a, start)
    x1, y1 = anchor(b, end)
    patch = FancyArrowPatch(
        (x0, y0),
        (x1, y1),
        arrowstyle="-|>",
        mutation_scale=13,
        linewidth=1.25,
        color="#4b5563",
        connectionstyle="arc3,rad=0.0",
        shrinkA=6,
        shrinkB=6,
    )
    ax.add_patch(patch)


if __name__ == "__main__":
    main()

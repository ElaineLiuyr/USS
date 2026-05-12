"""Analyze the spatial smoothness constraint on population-prior worlds."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.acoustics.fields import apply_mean_field_attenuation, build_acoustic_points  # noqa: E402
from src.constraints.smoothness import (  # noqa: E402
    SpatialSmoothnessParams,
    smoothness_penalty_from_population_table,
    spatial_smoothness_penalty,
)
from src.population.priors import (  # noqa: E402
    build_population_table,
    density_proxy_by_point,
    radius_grid,
    sample_prior_worlds,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/population_prior_v1_2k.yaml")
    parser.add_argument("--outdir", default="results/acoustics")
    parser.add_argument("--figdir", default="figures/draft")
    args = parser.parse_args()

    cfg = load_yaml(ROOT / args.config)
    outdir = ROOT / args.outdir
    figdir = ROOT / args.figdir
    outdir.mkdir(parents=True, exist_ok=True)
    figdir.mkdir(parents=True, exist_ok=True)

    params = SpatialSmoothnessParams()
    rows = compute_smoothness_rows(cfg, params)
    metrics = pd.DataFrame(rows)
    summary = summarize(metrics, cfg, params)
    constant = constant_field_sanity(cfg, params)

    metrics.to_csv(outdir / "spatial_smoothness_metrics.csv", index=False)
    summary.to_csv(outdir / "spatial_smoothness_summary.csv", index=False)
    constant.to_csv(outdir / "spatial_smoothness_constant_sanity.csv", index=False)
    write_summary(outdir / "spatial_smoothness.md", metrics, summary, constant, params)
    plot(metrics, summary, constant, figdir / "spatial_smoothness_v1.png", figdir / "spatial_smoothness_v1.pdf")

    print(f"Wrote {outdir / 'spatial_smoothness.md'}")
    print(f"Wrote {figdir / 'spatial_smoothness_v1.png'}")


def compute_smoothness_rows(cfg: dict, params: SpatialSmoothnessParams) -> list[dict[str, object]]:
    rng = np.random.default_rng(int(cfg["run"]["seed"]))
    radii_m, dR_m = radius_grid(
        int(cfg["radius_grid"]["count"]),
        float(cfg["radius_grid"]["min_m"]),
        float(cfg["radius_grid"]["max_m"]),
    )
    rows = []
    condition_id = 0
    for reactor_type in cfg["conditions"]["reactor_types"]:
        points = build_acoustic_points(
            reactor_type=reactor_type,
            points_per_reactor=int(cfg["space"]["points_per_reactor"]),
            height_m=float(cfg["space"]["height_m"]),
            radius_m=float(cfg["space"]["radius_m"]),
            horn_lz_m=float(cfg["space"]["horn_lz_m"]),
            horn_lr_m=float(cfg["space"]["horn_lr_m"]),
        )
        for frequency_Hz in cfg["conditions"]["frequencies_Hz"]:
            for pressure_Pa in cfg["conditions"]["pressures_Pa"]:
                worlds = sample_prior_worlds(
                    count=int(cfg["worlds"]["count_per_condition"]),
                    nuclei_modes=list(cfg["worlds"]["nuclei_modes"]),
                    number_density_range_m3=tuple(cfg["worlds"]["number_density_range_m3"]),
                    eta_ac_range=tuple(cfg["worlds"]["eta_ac_range"]),
                    attenuation_strength_range=tuple(cfg["worlds"]["attenuation_strength_range"]),
                    spatial_focus_range=tuple(cfg["worlds"]["spatial_focus_range"]),
                    fragmentation_strength_range=tuple(cfg["worlds"]["fragmentation_strength_range"]),
                    rng=rng,
                )
                for local_world_id, world in enumerate(worlds):
                    pa_nominal = float(world.eta_ac) * float(pressure_Pa) * points["pressure_shape"].to_numpy(dtype=float)
                    density_proxy = density_proxy_by_point(
                        points,
                        radii_m,
                        dR_m,
                        float(frequency_Hz),
                        pa_nominal,
                        world,
                    )
                    pa_eff = apply_mean_field_attenuation(
                        points,
                        float(world.eta_ac) * float(pressure_Pa),
                        world.attenuation_strength,
                        density_proxy,
                    )
                    population = build_population_table(points, radii_m, dR_m, float(frequency_Hz), pa_eff, world)
                    metrics = smoothness_penalty_from_population_table(
                        points=points,
                        table=population,
                        reactor_type=reactor_type,
                        params=params,
                    )
                    rows.append(
                        {
                            "condition_id": condition_id,
                            "local_world_id": local_world_id,
                            "reactor_type": reactor_type,
                            "frequency_Hz": float(frequency_Hz),
                            "pressure_Pa": float(pressure_Pa),
                            "nuclei_mode": world.nuclei_mode,
                            "number_density_m3": world.number_density_m3,
                            "eta_ac": world.eta_ac,
                            "attenuation_strength": world.attenuation_strength,
                            "spatial_focus": world.spatial_focus,
                            "fragmentation_strength": world.fragmentation_strength,
                            "Pa_eff_max": float(pa_eff.max()),
                            **metrics,
                        }
                    )
                condition_id += 1
    return rows


def summarize(metrics: pd.DataFrame, cfg: dict, params: SpatialSmoothnessParams) -> pd.DataFrame:
    rows = []
    for reactor_type, group in metrics.groupby("reactor_type"):
        rows.append(
            {
                "reactor_type": reactor_type,
                "rows": int(len(group)),
                "smoothness_weight": params.weight_for(reactor_type),
                "raw_penalty_median": float(group["smoothness_raw_penalty"].median()),
                "raw_penalty_p90": float(group["smoothness_raw_penalty"].quantile(0.9)),
                "weighted_penalty_median": float(group["smoothness_weighted_penalty"].median()),
                "weighted_penalty_p90": float(group["smoothness_weighted_penalty"].quantile(0.9)),
                "log_value_range_median": float(group["smoothness_log_value_range"].median()),
                "edge_count_median": float(group["smoothness_edge_count"].median()),
            }
        )
    for (reactor_type, pressure), group in metrics.groupby(["reactor_type", "pressure_Pa"]):
        rows.append(
            {
                "reactor_type": reactor_type,
                "pressure_Pa": float(pressure),
                "rows": int(len(group)),
                "smoothness_weight": params.weight_for(reactor_type),
                "raw_penalty_median": float(group["smoothness_raw_penalty"].median()),
                "weighted_penalty_median": float(group["smoothness_weighted_penalty"].median()),
                "scope": "by_pressure",
            }
        )
    return pd.DataFrame(rows)


def constant_field_sanity(cfg: dict, params: SpatialSmoothnessParams) -> pd.DataFrame:
    rows = []
    for reactor_type in cfg["conditions"]["reactor_types"]:
        points = build_acoustic_points(
            reactor_type=reactor_type,
            points_per_reactor=int(cfg["space"]["points_per_reactor"]),
            height_m=float(cfg["space"]["height_m"]),
            radius_m=float(cfg["space"]["radius_m"]),
            horn_lz_m=float(cfg["space"]["horn_lz_m"]),
            horn_lr_m=float(cfg["space"]["horn_lr_m"]),
        )
        result = spatial_smoothness_penalty(
            points,
            np.ones(len(points), dtype=float),
            reactor_type=reactor_type,
            params=params,
        )
        rows.append(result)
    return pd.DataFrame(rows)


def write_summary(
    path: Path,
    metrics: pd.DataFrame,
    summary: pd.DataFrame,
    constant: pd.DataFrame,
    params: SpatialSmoothnessParams,
) -> None:
    reactor_summary = summary[summary["pressure_Pa"].isna()] if "pressure_Pa" in summary else summary
    lookup = reactor_summary.set_index("reactor_type")
    lines = [
        "# Spatial Smoothness Constraint",
        "",
        "## Purpose",
        "",
        "This diagnostic implements the spatial smoothness constraint for the latent population density `N_theta(x) = int n_theta(x,R0)dR0`. The penalty is computed on log-transformed pointwise population density using finite-difference graph edges. It is intended as a regularization/diagnostic term rather than a hard smoothing operation on generated data.",
        "",
        "## Default reactor weights",
        "",
        f"- Uniform: {params.uniform_weight:g}.",
        f"- Standing-wave: {params.standing_wave_weight:g}.",
        f"- Horn near-field: {params.horn_near_field_weight:g}.",
        "",
        "The horn weight is deliberately lower because the idealized horn near-field is expected to contain strong axial/radial gradients. Standing-wave worlds use a higher weight because their spatial density should vary more smoothly at the scale of the coarse reactor grid.",
        "",
        "## Key results",
        "",
    ]
    for reactor_type in ["uniform", "standing_wave", "horn_near_field"]:
        row = lookup.loc[reactor_type]
        lines.append(
            f"- {reactor_type}: raw median {row['raw_penalty_median']:.3f}, weighted median {row['weighted_penalty_median']:.3f}, edge count {row['edge_count_median']:.0f}."
        )
    constant_max = float(constant["smoothness_weighted_penalty"].max())
    lines.extend(
        [
            f"- Constant-field sanity max weighted penalty: {constant_max:.3e}.",
            "",
            "## Reactor summary",
            "",
            reactor_summary.to_markdown(index=False),
            "",
            "## Constant-field sanity",
            "",
            constant.to_markdown(index=False),
            "",
            "## Interpretation",
            "",
            "The constraint is now implemented with reactor-specific weights. It can be passed to the formal LABP loss through the existing `smoothness_penalty` hook, or used as a virtual-world diagnostic. Current results show that horn worlds have larger raw spatial roughness, but the lower horn weight prevents the constraint from erasing the intended near-field localization.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def plot(metrics: pd.DataFrame, summary: pd.DataFrame, constant: pd.DataFrame, path_png: Path, path_pdf: Path) -> None:
    reactor_summary = summary[summary["pressure_Pa"].isna()] if "pressure_Pa" in summary else summary
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.0), constrained_layout=True)

    order = ["uniform", "standing_wave", "horn_near_field"]
    colors = ["#4C78A8", "#F58518", "#54A24B"]
    ax = axes[0, 0]
    data = [metrics.loc[metrics["reactor_type"].eq(reactor), "smoothness_raw_penalty"] for reactor in order]
    ax.boxplot(data, tick_labels=order, showfliers=False)
    ax.set_yscale("log")
    ax.set_title("A  Raw smoothness penalty")
    ax.set_ylabel("raw penalty")
    ax.grid(True, axis="y", alpha=0.25)
    ax.tick_params(axis="x", rotation=20)

    ax = axes[0, 1]
    x = np.arange(len(order))
    ax.bar(
        x,
        [reactor_summary.set_index("reactor_type").loc[reactor, "weighted_penalty_median"] for reactor in order],
        color=colors,
    )
    ax.set_xticks(x, order, rotation=20)
    ax.set_title("B  Weighted median penalty")
    ax.set_ylabel("weighted penalty")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[1, 0]
    by_pressure = summary[summary.get("scope", pd.Series(index=summary.index, dtype=object)).eq("by_pressure")]
    for reactor, color in zip(order, colors, strict=True):
        group = by_pressure[by_pressure["reactor_type"].eq(reactor)].sort_values("pressure_Pa")
        ax.plot(group["pressure_Pa"] / 1000.0, group["weighted_penalty_median"], marker="o", color=color, label=reactor)
    ax.set_title("C  Pressure dependence")
    ax.set_xlabel("pressure (kPa)")
    ax.set_ylabel("weighted median penalty")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8)

    ax = axes[1, 1]
    ax.bar(
        constant["reactor_type"],
        constant["smoothness_weighted_penalty"],
        color=colors,
    )
    ax.set_title("D  Constant-field sanity")
    ax.set_ylabel("weighted penalty")
    ax.grid(True, axis="y", alpha=0.25)
    ax.tick_params(axis="x", rotation=20)

    fig.savefig(path_png, dpi=220)
    fig.savefig(path_pdf)
    plt.close(fig)


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


if __name__ == "__main__":
    main()

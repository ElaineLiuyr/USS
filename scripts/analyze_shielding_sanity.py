"""Standalone shielding sanity analysis for idealized acoustic fields."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]
PAIR_KEYS = ["condition_id", "world_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full-macro", default="data/virtual_worlds/population_prior_v1_2k/macro_observables.csv")
    parser.add_argument(
        "--no-shield-macro",
        default="data/virtual_worlds/population_prior_v1_no_shielding/macro_observables.csv",
    )
    parser.add_argument("--outdir", default="results/acoustics")
    parser.add_argument("--figdir", default="figures/draft")
    parser.add_argument("--high-attenuation-min", type=float, default=1.0)
    parser.add_argument("--high-pressure-min-Pa", type=float, default=650_000.0)
    args = parser.parse_args()

    outdir = ROOT / args.outdir
    figdir = ROOT / args.figdir
    outdir.mkdir(parents=True, exist_ok=True)
    figdir.mkdir(parents=True, exist_ok=True)

    full = pd.read_csv(ROOT / args.full_macro)
    no_shield = pd.read_csv(ROOT / args.no_shield_macro)
    floors = observable_floors(full, no_shield)
    paired = pair_worlds(full, no_shield, floors)

    attenuation_bins = attenuation_factor_by_bin(paired)
    high_subset = high_subset_shifts(
        paired,
        high_attenuation_min=args.high_attenuation_min,
        high_pressure_min_pa=args.high_pressure_min_Pa,
    )
    pressure_response = pressure_response_metrics(
        paired,
        high_attenuation_min=args.high_attenuation_min,
        floors=floors,
    )
    metrics = summary_metrics(
        paired=paired,
        attenuation_bins=attenuation_bins,
        high_subset=high_subset,
        pressure_response=pressure_response,
        high_attenuation_min=args.high_attenuation_min,
        high_pressure_min_pa=args.high_pressure_min_Pa,
    )

    paired.to_csv(outdir / "shielding_sanity_paired_worlds.csv", index=False)
    attenuation_bins.to_csv(outdir / "shielding_attenuation_factor_by_bin.csv", index=False)
    high_subset.to_csv(outdir / "shielding_high_pressure_shifts.csv", index=False)
    pressure_response.to_csv(outdir / "shielding_pressure_response.csv", index=False)
    metrics.to_csv(outdir / "shielding_sanity_metrics.csv", index=False)
    write_summary(
        outdir / "shielding_sanity.md",
        metrics=metrics,
        attenuation_bins=attenuation_bins,
        high_subset=high_subset,
        pressure_response=pressure_response,
        high_attenuation_min=args.high_attenuation_min,
        high_pressure_min_pa=args.high_pressure_min_Pa,
    )
    plot(
        paired=paired,
        attenuation_bins=attenuation_bins,
        high_subset=high_subset,
        pressure_response=pressure_response,
        path_png=figdir / "shielding_sanity_v1.png",
        path_pdf=figdir / "shielding_sanity_v1.pdf",
        high_attenuation_min=args.high_attenuation_min,
    )

    print(f"Wrote {outdir / 'shielding_sanity.md'}")
    print(f"Wrote {figdir / 'shielding_sanity_v1.png'}")


def observable_floors(full: pd.DataFrame, no_shield: pd.DataFrame) -> dict[str, float]:
    floors = {}
    for obs in OBSERVABLES:
        values = np.concatenate([full[obs].to_numpy(dtype=float), no_shield[obs].to_numpy(dtype=float)])
        positive = values[values > 0.0]
        floors[obs] = max(float(positive.min()) * 0.1, 1.0e-80) if len(positive) else 1.0e-80
    return floors


def pair_worlds(full: pd.DataFrame, no_shield: pd.DataFrame, floors: dict[str, float]) -> pd.DataFrame:
    paired = full.merge(no_shield, on=PAIR_KEYS, suffixes=("_full", "_no_shield"))
    paired["shield_factor_full"] = paired["Pa_eff_max_full"] / paired["pressure_Pa"].clip(lower=1.0)
    paired["shield_factor_no_shield"] = paired["Pa_eff_max_no_shield"] / paired["pressure_Pa"].clip(lower=1.0)
    paired["Pa_eff_max_log10_shift_no_shield_minus_full"] = log10_ratio(
        paired["Pa_eff_max_no_shield"],
        paired["Pa_eff_max_full"],
        floor=1.0,
    )
    for obs in OBSERVABLES:
        paired[f"{obs}_log10_shift_no_shield_minus_full"] = log10_ratio(
            paired[f"{obs}_no_shield"],
            paired[f"{obs}_full"],
            floor=floors[obs],
        )
    return paired


def log10_ratio(numerator: pd.Series, denominator: pd.Series, floor: float) -> np.ndarray:
    return np.log10(np.maximum(numerator.to_numpy(dtype=float), floor)) - np.log10(
        np.maximum(denominator.to_numpy(dtype=float), floor)
    )


def attenuation_factor_by_bin(paired: pd.DataFrame) -> pd.DataFrame:
    edges = [0.0, 0.5, 1.0, 1.25, np.inf]
    labels = ["0-0.5", "0.5-1.0", "1.0-1.25", ">=1.25"]
    work = paired.copy()
    work["attenuation_bin"] = pd.cut(
        work["attenuation_strength_full"],
        bins=edges,
        labels=labels,
        include_lowest=True,
        right=False,
    )
    rows = []
    for (reactor, attenuation_bin), group in work.groupby(["reactor_type", "attenuation_bin"], observed=False):
        if group.empty:
            continue
        rows.append(
            {
                "reactor_type": reactor,
                "attenuation_bin": str(attenuation_bin),
                "rows": int(len(group)),
                "full_median_Pa_eff_max_over_Pa": float(group["shield_factor_full"].median()),
                "full_p10_Pa_eff_max_over_Pa": float(group["shield_factor_full"].quantile(0.1)),
                "no_shield_median_Pa_eff_max_over_Pa": float(group["shield_factor_no_shield"].median()),
                "Pa_eff_max_median_log10_shift": float(
                    group["Pa_eff_max_log10_shift_no_shield_minus_full"].median()
                ),
            }
        )
    return pd.DataFrame(rows)


def high_subset_shifts(
    paired: pd.DataFrame,
    high_attenuation_min: float,
    high_pressure_min_pa: float,
) -> pd.DataFrame:
    mask = (paired["attenuation_strength_full"] >= high_attenuation_min) & (
        paired["pressure_Pa"] >= high_pressure_min_pa
    )
    high = paired.loc[mask].copy()
    rows = [
        {
            "observable": "Pa_eff_max",
            "rows": int(len(high)),
            "median_log10_shift": float(high["Pa_eff_max_log10_shift_no_shield_minus_full"].median()),
            "p90_log10_shift": float(high["Pa_eff_max_log10_shift_no_shield_minus_full"].quantile(0.9)),
            "positive_shift_fraction": float((high["Pa_eff_max_log10_shift_no_shield_minus_full"] > 0.0).mean()),
        }
    ]
    for obs in OBSERVABLES:
        column = f"{obs}_log10_shift_no_shield_minus_full"
        rows.append(
            {
                "observable": obs,
                "rows": int(len(high)),
                "median_log10_shift": float(high[column].median()),
                "p90_log10_shift": float(high[column].quantile(0.9)),
                "positive_shift_fraction": float((high[column] > 0.0).mean()),
            }
        )
    return pd.DataFrame(rows)


def pressure_response_metrics(
    paired: pd.DataFrame,
    high_attenuation_min: float,
    floors: dict[str, float],
) -> pd.DataFrame:
    high = paired[paired["attenuation_strength_full"] >= high_attenuation_min].copy()
    rows = []
    for model_suffix, label in [("full", "full_shielding"), ("no_shield", "no_shielding")]:
        for obs in OBSERVABLES:
            value_col = f"{obs}_{model_suffix}"
            high[f"log_{obs}_{model_suffix}"] = np.log10(
                np.maximum(high[value_col].to_numpy(dtype=float), floors[obs])
            )
            grouped = high.groupby(["reactor_type", "pressure_Pa"])[f"log_{obs}_{model_suffix}"].median()
            for reactor, reactor_series in grouped.groupby(level=0):
                values = reactor_series.droplevel(0)
                row = {
                    "model": label,
                    "reactor_type": reactor,
                    "observable": obs,
                    "log10_increment_120_to_800kPa": pressure_increment(values, 120_000.0, 800_000.0),
                    "log10_increment_350_to_800kPa": pressure_increment(values, 350_000.0, 800_000.0),
                    "log10_increment_650_to_800kPa": pressure_increment(values, 650_000.0, 800_000.0),
                    "high_pressure_plateau_like": pressure_increment(values, 650_000.0, 800_000.0) <= 0.1,
                }
                rows.append(row)
    return pd.DataFrame(rows)


def pressure_increment(values: pd.Series, start: float, end: float) -> float:
    if start not in values.index or end not in values.index:
        return np.nan
    return float(values.loc[end] - values.loc[start])


def summary_metrics(
    paired: pd.DataFrame,
    attenuation_bins: pd.DataFrame,
    high_subset: pd.DataFrame,
    pressure_response: pd.DataFrame,
    high_attenuation_min: float,
    high_pressure_min_pa: float,
) -> pd.DataFrame:
    rows = [
        metric("paired_rows", "all", "", len(paired)),
        metric(
            "high_subset_rows",
            f"attenuation>={high_attenuation_min:g},pressure>={high_pressure_min_pa:g}",
            "",
            int(
                (
                    (paired["attenuation_strength_full"] >= high_attenuation_min)
                    & (paired["pressure_Pa"] >= high_pressure_min_pa)
                ).sum()
            ),
        ),
        metric(
            "full_median_shield_factor_high_subset",
            "high_subset",
            "",
            paired.loc[
                (paired["attenuation_strength_full"] >= high_attenuation_min)
                & (paired["pressure_Pa"] >= high_pressure_min_pa),
                "shield_factor_full",
            ].median(),
        ),
        metric(
            "no_shield_median_shield_factor_high_subset",
            "high_subset",
            "",
            paired.loc[
                (paired["attenuation_strength_full"] >= high_attenuation_min)
                & (paired["pressure_Pa"] >= high_pressure_min_pa),
                "shield_factor_no_shield",
            ].median(),
        ),
    ]
    for _, row in high_subset.iterrows():
        rows.append(metric("median_no_shield_minus_full_log10_shift", "high_subset", row["observable"], row["median_log10_shift"]))
        rows.append(metric("p90_no_shield_minus_full_log10_shift", "high_subset", row["observable"], row["p90_log10_shift"]))
        rows.append(metric("positive_shift_fraction", "high_subset", row["observable"], row["positive_shift_fraction"]))
    for model, group in pressure_response.groupby("model"):
        rows.append(
            metric(
                "plateau_like_fraction_650_to_800kPa",
                model,
                "all_observables_reactors",
                group["high_pressure_plateau_like"].mean(),
            )
        )
    strongest_bin = attenuation_bins[attenuation_bins["attenuation_bin"].eq(">=1.25")]
    if not strongest_bin.empty:
        rows.append(
            metric(
                "strongest_bin_full_median_shield_factor",
                "attenuation_bin>=1.25",
                "all_reactors",
                strongest_bin["full_median_Pa_eff_max_over_Pa"].median(),
            )
        )
    return pd.DataFrame(rows)


def metric(metric_name: str, scope: str, observable: str, value: object) -> dict[str, object]:
    return {"metric": metric_name, "scope": scope, "observable": observable, "value": value}


def write_summary(
    path: Path,
    metrics: pd.DataFrame,
    attenuation_bins: pd.DataFrame,
    high_subset: pd.DataFrame,
    pressure_response: pd.DataFrame,
    high_attenuation_min: float,
    high_pressure_min_pa: float,
) -> None:
    lookup = metrics.set_index(["metric", "scope", "observable"])["value"]

    def val(metric_name: str, scope: str, observable: str = "") -> float:
        return float(lookup.loc[(metric_name, scope, observable)])

    high_scope = f"attenuation>={high_attenuation_min:g},pressure>={high_pressure_min_pa:g}"
    lines = [
        "# Shielding Sanity Check",
        "",
        "## Purpose",
        "",
        "This check isolates the idealized mean-field shielding module by comparing paired virtual worlds generated with the full path-integrated attenuation model and with shielding disabled. It is a sanity check for the reduced-order acoustic-field representation, not a calibrated attenuation model for a specific reactor.",
        "",
        "## Key Results",
        "",
        f"- Paired worlds: {int(val('paired_rows', 'all'))}.",
        f"- High attenuation/high pressure subset rows: {int(val('high_subset_rows', high_scope))}.",
        f"- Median `Pa_eff,max / Pa_nominal` in the high subset: {val('full_median_shield_factor_high_subset', 'high_subset'):.3f} with shielding vs {val('no_shield_median_shield_factor_high_subset', 'high_subset'):.3f} without shielding.",
        f"- High-subset median no-shielding log10 shifts: SL {val('median_no_shield_minus_full_log10_shift', 'high_subset', 'Y_SL'):.3f}, OH {val('median_no_shield_minus_full_log10_shift', 'high_subset', 'Y_OH'):.3f}, H2O2 {val('median_no_shield_minus_full_log10_shift', 'high_subset', 'Y_H2O2'):.3f}, KI {val('median_no_shield_minus_full_log10_shift', 'high_subset', 'Y_KI'):.3f}.",
        f"- Plateau-like high-pressure increment fraction from 650 to 800 kPa: full {val('plateau_like_fraction_650_to_800kPa', 'full_shielding', 'all_observables_reactors'):.3f}, no-shielding {val('plateau_like_fraction_650_to_800kPa', 'no_shielding', 'all_observables_reactors'):.3f}.",
        "",
        "## Attenuation Factor by Reactor and Attenuation Bin",
        "",
        attenuation_bins.to_markdown(index=False),
        "",
        "## High Attenuation / High Pressure Shifts",
        "",
        high_subset.to_markdown(index=False),
        "",
        "## Pressure Response Metrics",
        "",
        pressure_response.to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "The full mean-field shielding path lowers the effective peak pressure relative to the no-shielding ablation and produces systematic observable shifts in high attenuation/high pressure worlds. The pressure-response table is reported as a trend diagnostic; because the current prior worlds are not calibrated to a specific reactor and include changing bubble state composition, this check supports a shielding limiting effect rather than a quantitative claim of a measured high-power plateau.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def plot(
    paired: pd.DataFrame,
    attenuation_bins: pd.DataFrame,
    high_subset: pd.DataFrame,
    pressure_response: pd.DataFrame,
    path_png: Path,
    path_pdf: Path,
    high_attenuation_min: float,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2), constrained_layout=True)

    ax = axes[0, 0]
    for reactor, group in attenuation_bins.groupby("reactor_type"):
        ax.plot(
            group["attenuation_bin"],
            group["full_median_Pa_eff_max_over_Pa"],
            marker="o",
            linewidth=1.8,
            label=f"{reactor} full",
        )
    ax.axhline(1.0, color="0.3", linestyle="--", linewidth=1.0, label="no shielding limit")
    ax.set_ylim(0.0, 1.08)
    ax.set_ylabel("median Pa_eff,max / Pa")
    ax.set_xlabel("attenuation strength bin")
    ax.set_title("A  Effective-pressure shielding")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8)

    ax = axes[0, 1]
    obs_rows = high_subset[high_subset["observable"].isin(OBSERVABLES)].copy()
    x = np.arange(len(obs_rows))
    ax.bar(x, obs_rows["median_log10_shift"], color="#4C78A8", label="median")
    ax.scatter(x, obs_rows["p90_log10_shift"], color="#F58518", zorder=3, label="p90")
    ax.set_xticks(x, obs_rows["observable"].str.replace("Y_", "", regex=False))
    ax.set_ylabel("no-shielding - full log10 shift")
    ax.set_title("B  High attenuation / high pressure")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(frameon=False, fontsize=8)

    ax = axes[1, 0]
    high = paired[paired["attenuation_strength_full"] >= high_attenuation_min].copy()
    floors = {obs: max(float(high[f"{obs}_full"].replace(0, np.nan).min()) * 0.1, 1.0e-80) for obs in ["Y_OH", "Y_H2O2"]}
    colors = {"full": "#4C78A8", "no_shield": "#F58518"}
    for obs, linestyle in [("Y_OH", "-"), ("Y_H2O2", "--")]:
        for suffix, label in [("full", "full"), ("no_shield", "no shielding")]:
            column = f"{obs}_{suffix}"
            work = high.copy()
            work[f"log_{obs}_{suffix}"] = np.log10(np.maximum(work[column], floors[obs]))
            trend = work.groupby("pressure_Pa")[f"log_{obs}_{suffix}"].median().reset_index()
            ax.plot(
                trend["pressure_Pa"] / 1000.0,
                trend[f"log_{obs}_{suffix}"],
                color=colors[suffix],
                linestyle=linestyle,
                marker="o",
                linewidth=1.6,
                label=f"{obs.replace('Y_', '')} {label}",
            )
    ax.set_xlabel("nominal pressure (kPa)")
    ax.set_ylabel("median log10 observable")
    ax.set_title("C  High-attenuation pressure response")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8, ncol=2)

    ax = axes[1, 1]
    high_mask = (paired["attenuation_strength_full"] >= high_attenuation_min) & (paired["pressure_Pa"] >= 650_000.0)
    high = paired.loc[high_mask]
    data = [high[f"{obs}_log10_shift_no_shield_minus_full"].dropna().to_numpy(dtype=float) for obs in OBSERVABLES]
    ax.boxplot(data, tick_labels=[obs.replace("Y_", "") for obs in OBSERVABLES], showfliers=False)
    ax.axhline(0.0, color="0.3", linestyle="--", linewidth=1.0)
    ax.set_ylabel("paired log10 shift")
    ax.set_title("D  Paired high-drive shift distribution")
    ax.grid(True, axis="y", alpha=0.25)

    fig.savefig(path_png, dpi=220)
    fig.savefig(path_pdf)
    plt.close(fig)


if __name__ == "__main__":
    main()

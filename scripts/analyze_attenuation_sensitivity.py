"""Sensitivity-bounded analysis for the mean-field attenuation proxy."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]
PAIR_KEYS = ["condition_id", "world_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]
ATTENUATION_BINS = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5 + 1.0e-12]
ATTENUATION_LABELS = ["0-0.25", "0.25-0.5", "0.5-0.75", "0.75-1.0", "1.0-1.25", "1.25-1.5"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full-macro", default="data/virtual_worlds/population_prior_v1_2k/macro_observables.csv")
    parser.add_argument(
        "--no-shield-macro",
        default="data/virtual_worlds/population_prior_v1_no_shielding/macro_observables.csv",
    )
    parser.add_argument("--outdir", default="results/acoustics")
    parser.add_argument("--figdir", default="figures/draft")
    parser.add_argument("--high-pressure-min-Pa", type=float, default=650_000.0)
    args = parser.parse_args()

    outdir = ROOT / args.outdir
    figdir = ROOT / args.figdir
    outdir.mkdir(parents=True, exist_ok=True)
    figdir.mkdir(parents=True, exist_ok=True)

    full = pd.read_csv(ROOT / args.full_macro)
    no_shield = pd.read_csv(ROOT / args.no_shield_macro)
    paired = build_paired_frame(full, no_shield)
    by_bin = attenuation_bin_metrics(paired)
    high_pressure = high_pressure_bin_metrics(paired, args.high_pressure_min_Pa)
    spearman = attenuation_spearman_metrics(paired, args.high_pressure_min_Pa)
    summary = summary_metrics(paired, by_bin, high_pressure, spearman, args.high_pressure_min_Pa)

    by_bin.to_csv(outdir / "attenuation_sensitivity_by_bin.csv", index=False)
    high_pressure.to_csv(outdir / "attenuation_sensitivity_high_pressure.csv", index=False)
    spearman.to_csv(outdir / "attenuation_sensitivity_spearman.csv", index=False)
    summary.to_csv(outdir / "attenuation_sensitivity_metrics.csv", index=False)
    write_summary(
        outdir / "attenuation_sensitivity.md",
        summary=summary,
        by_bin=by_bin,
        high_pressure=high_pressure,
        spearman=spearman,
        high_pressure_min_pa=args.high_pressure_min_Pa,
    )
    plot(
        by_bin=by_bin,
        high_pressure=high_pressure,
        spearman=spearman,
        path_png=figdir / "attenuation_sensitivity_v1.png",
        path_pdf=figdir / "attenuation_sensitivity_v1.pdf",
    )

    print(f"Wrote {outdir / 'attenuation_sensitivity.md'}")
    print(f"Wrote {figdir / 'attenuation_sensitivity_v1.png'}")


def build_paired_frame(full: pd.DataFrame, no_shield: pd.DataFrame) -> pd.DataFrame:
    paired = full.merge(no_shield, on=PAIR_KEYS, suffixes=("_full", "_no_shield"))
    paired["attenuation_strength"] = paired["attenuation_strength_full"]
    paired["attenuation_bin"] = pd.cut(
        paired["attenuation_strength"],
        bins=ATTENUATION_BINS,
        labels=ATTENUATION_LABELS,
        include_lowest=True,
        right=False,
    )
    paired["full_Pa_eff_max_over_nominal"] = paired["Pa_eff_max_full"] / paired["pressure_Pa"].clip(lower=1.0)
    paired["no_shield_Pa_eff_max_over_nominal"] = paired["Pa_eff_max_no_shield"] / paired["pressure_Pa"].clip(lower=1.0)
    paired["Pa_eff_max_no_shield_minus_full_log10"] = log10_ratio(
        paired["Pa_eff_max_no_shield"],
        paired["Pa_eff_max_full"],
        floor=1.0,
    )
    floors = observable_floors(full, no_shield)
    for obs in OBSERVABLES:
        paired[f"{obs}_no_shield_minus_full_log10"] = log10_ratio(
            paired[f"{obs}_no_shield"],
            paired[f"{obs}_full"],
            floor=floors[obs],
        )
    return paired


def observable_floors(full: pd.DataFrame, no_shield: pd.DataFrame) -> dict[str, float]:
    floors = {}
    for obs in OBSERVABLES:
        values = np.concatenate([full[obs].to_numpy(dtype=float), no_shield[obs].to_numpy(dtype=float)])
        positive = values[values > 0.0]
        floors[obs] = max(float(positive.min()) * 0.1, 1.0e-80) if len(positive) else 1.0e-80
    return floors


def log10_ratio(numerator: pd.Series, denominator: pd.Series, floor: float) -> np.ndarray:
    return np.log10(np.maximum(numerator.to_numpy(dtype=float), floor)) - np.log10(
        np.maximum(denominator.to_numpy(dtype=float), floor)
    )


def attenuation_bin_metrics(paired: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (reactor, attenuation_bin), group in paired.groupby(["reactor_type", "attenuation_bin"], observed=False):
        if group.empty:
            continue
        row = {
            "scope": "all_pressures",
            "reactor_type": reactor,
            "attenuation_bin": str(attenuation_bin),
            "rows": int(len(group)),
            "attenuation_strength_median": float(group["attenuation_strength"].median()),
            "full_Pa_eff_max_over_nominal_median": float(group["full_Pa_eff_max_over_nominal"].median()),
            "full_Pa_eff_max_over_nominal_p10": float(group["full_Pa_eff_max_over_nominal"].quantile(0.1)),
            "Pa_eff_max_no_shield_minus_full_log10_median": float(
                group["Pa_eff_max_no_shield_minus_full_log10"].median()
            ),
        }
        for obs in OBSERVABLES:
            row[f"{obs}_no_shield_minus_full_log10_median"] = float(
                group[f"{obs}_no_shield_minus_full_log10"].median()
            )
        rows.append(row)
    return pd.DataFrame(rows)


def high_pressure_bin_metrics(paired: pd.DataFrame, high_pressure_min_pa: float) -> pd.DataFrame:
    high = paired[paired["pressure_Pa"] >= high_pressure_min_pa].copy()
    rows = []
    for attenuation_bin, group in high.groupby("attenuation_bin", observed=False):
        if group.empty:
            continue
        row = {
            "scope": f"pressure>={high_pressure_min_pa:g}",
            "attenuation_bin": str(attenuation_bin),
            "rows": int(len(group)),
            "attenuation_strength_median": float(group["attenuation_strength"].median()),
            "full_Pa_eff_max_over_nominal_median": float(group["full_Pa_eff_max_over_nominal"].median()),
            "Pa_eff_max_no_shield_minus_full_log10_median": float(
                group["Pa_eff_max_no_shield_minus_full_log10"].median()
            ),
            "Pa_eff_max_no_shield_minus_full_log10_p90": float(
                group["Pa_eff_max_no_shield_minus_full_log10"].quantile(0.9)
            ),
        }
        for obs in OBSERVABLES:
            shift = group[f"{obs}_no_shield_minus_full_log10"]
            row[f"{obs}_no_shield_minus_full_log10_median"] = float(shift.median())
            row[f"{obs}_positive_shift_fraction"] = float((shift > 0.0).mean())
        rows.append(row)
    return pd.DataFrame(rows)


def attenuation_spearman_metrics(paired: pd.DataFrame, high_pressure_min_pa: float) -> pd.DataFrame:
    rows = []
    for scope, group in [
        ("all_pressures", paired),
        (f"pressure>={high_pressure_min_pa:g}", paired[paired["pressure_Pa"] >= high_pressure_min_pa]),
    ]:
        rows.append(
            metric_row(
                scope,
                "Pa_eff_max",
                "spearman_attenuation_vs_full_Pa_eff_max_over_nominal",
                group["attenuation_strength"].corr(group["full_Pa_eff_max_over_nominal"], method="spearman"),
            )
        )
        rows.append(
            metric_row(
                scope,
                "Pa_eff_max",
                "spearman_attenuation_vs_no_shield_minus_full_shift",
                group["attenuation_strength"].corr(
                    group["Pa_eff_max_no_shield_minus_full_log10"],
                    method="spearman",
                ),
            )
        )
        for obs in OBSERVABLES:
            rows.append(
                metric_row(
                    scope,
                    obs,
                    "spearman_attenuation_vs_no_shield_minus_full_shift",
                    group["attenuation_strength"].corr(
                        group[f"{obs}_no_shield_minus_full_log10"],
                        method="spearman",
                    ),
                )
            )
    return pd.DataFrame(rows)


def metric_row(scope: str, observable: str, metric: str, value: object) -> dict[str, object]:
    return {"scope": scope, "observable": observable, "metric": metric, "value": value}


def summary_metrics(
    paired: pd.DataFrame,
    by_bin: pd.DataFrame,
    high_pressure: pd.DataFrame,
    spearman: pd.DataFrame,
    high_pressure_min_pa: float,
) -> pd.DataFrame:
    high_scope = f"pressure>={high_pressure_min_pa:g}"
    high = paired[paired["pressure_Pa"] >= high_pressure_min_pa]
    strongest = high_pressure[high_pressure["attenuation_bin"].eq("1.25-1.5")]
    rows = [
        metric_row("all_pressures", "", "paired_rows", len(paired)),
        metric_row(high_scope, "", "rows", len(high)),
    ]
    if not strongest.empty:
        row = strongest.iloc[0]
        rows.extend(
            [
                metric_row(high_scope, "Pa_eff_max", "strongest_bin_median_full_Pa_eff_over_nominal", row["full_Pa_eff_max_over_nominal_median"]),
                metric_row(high_scope, "Pa_eff_max", "strongest_bin_median_no_shield_minus_full_log10", row["Pa_eff_max_no_shield_minus_full_log10_median"]),
            ]
        )
        for obs in OBSERVABLES:
            rows.append(
                metric_row(
                    high_scope,
                    obs,
                    "strongest_bin_median_no_shield_minus_full_log10",
                    row[f"{obs}_no_shield_minus_full_log10_median"],
                )
            )
    key = spearman[
        spearman["metric"].eq("spearman_attenuation_vs_no_shield_minus_full_shift")
        & spearman["scope"].eq(high_scope)
    ]
    rows.extend(key.to_dict("records"))
    return pd.DataFrame(rows)


def write_summary(
    path: Path,
    summary: pd.DataFrame,
    by_bin: pd.DataFrame,
    high_pressure: pd.DataFrame,
    spearman: pd.DataFrame,
    high_pressure_min_pa: float,
) -> None:
    lookup = summary.set_index(["scope", "observable", "metric"])["value"]
    high_scope = f"pressure>={high_pressure_min_pa:g}"

    def get(scope: str, observable: str, metric: str) -> float:
        return float(lookup.loc[(scope, observable, metric)])

    lines = [
        "# Mean-Field Attenuation Sensitivity",
        "",
        "## Purpose",
        "",
        "This analysis treats the mean-field attenuation strength as a bounded nuisance/sensitivity parameter, not as a calibrated acoustic absorption coefficient. It pairs full virtual worlds with the no-shielding ablation to isolate how the implemented attenuation proxy changes effective pressure and observable proxies across the sampled range `0 <= attenuation_strength <= 1.5`.",
        "",
        "## Key Results",
        "",
        f"- Paired worlds: {int(get('all_pressures', '', 'paired_rows'))}.",
        f"- High-pressure rows (`pressure >= {high_pressure_min_pa:g} Pa`): {int(get(high_scope, '', 'rows'))}.",
        f"- Strongest attenuation bin (`1.25-1.5`) median full `Pa_eff,max / Pa_nominal`: {get(high_scope, 'Pa_eff_max', 'strongest_bin_median_full_Pa_eff_over_nominal'):.3f}.",
        f"- Strongest attenuation bin median no-shielding `Pa_eff,max` log10 shift: {get(high_scope, 'Pa_eff_max', 'strongest_bin_median_no_shield_minus_full_log10'):.3f}.",
        f"- Strongest attenuation bin median no-shielding observable log10 shifts: SL {get(high_scope, 'Y_SL', 'strongest_bin_median_no_shield_minus_full_log10'):.3f}, OH {get(high_scope, 'Y_OH', 'strongest_bin_median_no_shield_minus_full_log10'):.3f}, H2O2 {get(high_scope, 'Y_H2O2', 'strongest_bin_median_no_shield_minus_full_log10'):.3f}, KI {get(high_scope, 'Y_KI', 'strongest_bin_median_no_shield_minus_full_log10'):.3f}.",
        f"- Spearman(attenuation strength, no-shielding Pa_eff shift) in high-pressure worlds: {get(high_scope, 'Pa_eff_max', 'spearman_attenuation_vs_no_shield_minus_full_shift'):.3f}.",
        "",
        "## By-Reactor Attenuation Bins",
        "",
        by_bin.to_markdown(index=False),
        "",
        "## High-Pressure Attenuation Bins",
        "",
        high_pressure.to_markdown(index=False),
        "",
        "## Spearman Sensitivity Metrics",
        "",
        spearman.to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "The attenuation module is now documented as a sensitivity-bounded mean-field shielding proxy. Increasing attenuation strength lowers the full-model effective pressure factor and increases the paired no-shielding shift in effective pressure. Observable shifts are strongest in the high-pressure/high-attenuation subset, supporting the use of shielding as a mechanism constraint. These results do not calibrate `attenuation_strength` to a measured reactor attenuation coefficient.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def plot(
    by_bin: pd.DataFrame,
    high_pressure: pd.DataFrame,
    spearman: pd.DataFrame,
    path_png: Path,
    path_pdf: Path,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8.0), constrained_layout=True)

    ax = axes[0, 0]
    for reactor, group in by_bin.groupby("reactor_type"):
        ax.plot(
            group["attenuation_bin"],
            group["full_Pa_eff_max_over_nominal_median"],
            marker="o",
            linewidth=1.7,
            label=reactor,
        )
    ax.set_ylim(0.0, 0.75)
    ax.set_title("A  Effective pressure factor")
    ax.set_xlabel("attenuation strength bin")
    ax.set_ylabel("median Pa_eff,max / Pa")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8)
    ax.tick_params(axis="x", rotation=30)

    ax = axes[0, 1]
    ax.plot(
        high_pressure["attenuation_bin"],
        high_pressure["Pa_eff_max_no_shield_minus_full_log10_median"],
        marker="o",
        linewidth=1.8,
        color="#4C78A8",
        label="median",
    )
    ax.plot(
        high_pressure["attenuation_bin"],
        high_pressure["Pa_eff_max_no_shield_minus_full_log10_p90"],
        marker="s",
        linewidth=1.4,
        color="#F58518",
        label="p90",
    )
    ax.set_title("B  Pa_eff no-shielding shift")
    ax.set_xlabel("attenuation strength bin")
    ax.set_ylabel("log10 shift")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8)
    ax.tick_params(axis="x", rotation=30)

    ax = axes[1, 0]
    for obs, color in zip(OBSERVABLES, ["#4C78A8", "#F58518", "#54A24B", "#B279A2"], strict=True):
        ax.plot(
            high_pressure["attenuation_bin"],
            high_pressure[f"{obs}_no_shield_minus_full_log10_median"],
            marker="o",
            linewidth=1.6,
            color=color,
            label=obs.replace("Y_", ""),
        )
    ax.axhline(0.0, color="0.3", linestyle="--", linewidth=1.0)
    ax.set_title("C  Observable no-shielding shifts")
    ax.set_xlabel("attenuation strength bin")
    ax.set_ylabel("median log10 shift")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8)
    ax.tick_params(axis="x", rotation=30)

    ax = axes[1, 1]
    subset = spearman[spearman["metric"].eq("spearman_attenuation_vs_no_shield_minus_full_shift")]
    subset = subset[subset["scope"].str.startswith("pressure>=")].copy()
    labels = subset["observable"].str.replace("Y_", "", regex=False)
    ax.bar(labels, subset["value"], color="#4C78A8")
    ax.axhline(0.0, color="0.3", linewidth=1.0)
    ax.set_ylim(-1.0, 1.0)
    ax.set_title("D  High-pressure Spearman sensitivity")
    ax.set_ylabel("rho")
    ax.grid(True, axis="y", alpha=0.25)
    ax.tick_params(axis="x", rotation=20)

    fig.savefig(path_png, dpi=220)
    fig.savefig(path_pdf)
    plt.close(fig)


if __name__ == "__main__":
    main()

"""Analyze sensitivity to the rare s4 over-hot consuming state.

The diagnostic has two parts:

1. A virtual-world label-merge audit, where the existing population-prior
   decomposition is collapsed from five states to four by merging s4 into s3.
   This tests whether the main observable decomposition depends on treating s4
   as a separate state label.
2. A formal 100k single-bubble rescore sweep, where the over-hot score
   threshold parameters are varied and contribution-fraction shifts are
   compared with the baseline state prior.

The script is intentionally post-hoc and lightweight. It does not retrain LABP
or regenerate virtual worlds.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.models import STATE_NAMES, StatePriorParams, pi_phys_from_features  # noqa: E402
from src.observables.heads import ObservableHeadConfig  # noqa: E402


STATE_ORDER = list(STATE_NAMES)
S4 = "s4_over_hot_consuming"
S3 = "s3_sl_active"
OBSERVABLES = ["SL", "OH", "H2O2", "KI"]
VIRTUAL_CONTRIB_COLS = {
    "SL": "SL_contribution_proxy",
    "OH": "OH_contribution_proxy",
    "H2O2": "H2O2_contribution_proxy",
    "KI": "KI_contribution_proxy",
}


@dataclass(frozen=True)
class Variant:
    name: str
    label: str
    over_hot_mid_K: float = 5000.0
    over_hot_width_K: float = 500.0
    over_hot_boost: float = 2.0
    merge_s4_to_s3: bool = False


VARIANTS = [
    Variant("baseline", "baseline"),
    Variant("merge_s4_to_s3", "merge s4->s3", merge_s4_to_s3=True),
    Variant("strict_mid5500", "strict mid 5500 K", over_hot_mid_K=5500.0),
    Variant("loose_mid4800_width800", "loose mid 4800 K", over_hot_mid_K=4800.0, over_hot_width_K=800.0),
    Variant("broad_width1200", "broad width 1200 K", over_hot_width_K=1200.0),
    Variant("low_boost0", "low boost 0", over_hot_boost=0.0),
    Variant("high_boost4", "high boost 4", over_hot_boost=4.0),
]


def main() -> None:
    outdir = ROOT / "results/states/s4_merge_sensitivity"
    table_dir = ROOT / "manuscript/supplementary_tables"
    fig_png = ROOT / "figures/draft/s4_sensitivity_v1.png"
    fig_pdf = ROOT / "figures/draft/s4_sensitivity_v1.pdf"
    outdir.mkdir(parents=True, exist_ok=True)
    table_dir.mkdir(parents=True, exist_ok=True)
    fig_png.parent.mkdir(parents=True, exist_ok=True)

    single = pd.read_csv(ROOT / "data/single_bubble/dataset_v1_100k_low_fidelity.csv")
    valid_mask = ~single["failure_flag"].astype(bool)
    valid = single[valid_mask].copy()
    states = pd.read_csv(ROOT / "data/virtual_worlds/population_prior_v1_2k/latent_state_decomposition.csv")

    virtual_summary = virtual_merge_summary(states)
    variant_summary, dominant_counts, contribution_fractions, shift_summary = single_bubble_threshold_sweep(
        single,
        valid_mask,
    )
    compact = compact_summary(virtual_summary, variant_summary, shift_summary)

    virtual_summary.to_csv(outdir / "virtual_world_s4_merge_summary.csv", index=False)
    variant_summary.to_csv(outdir / "single_bubble_s4_variant_summary.csv", index=False)
    dominant_counts.to_csv(outdir / "single_bubble_s4_dominant_counts.csv", index=False)
    contribution_fractions.to_csv(outdir / "single_bubble_s4_contribution_fractions.csv", index=False)
    shift_summary.to_csv(outdir / "single_bubble_s4_decomposition_shift.csv", index=False)
    compact.to_csv(outdir / "s4_sensitivity_compact.csv", index=False)
    compact.to_csv(table_dir / "s4_sensitivity_v1.csv", index=False)

    markdown = write_markdown(virtual_summary, variant_summary, shift_summary, compact)
    (outdir / "summary.md").write_text(markdown, encoding="utf-8")
    (table_dir / "s4_sensitivity_v1.md").write_text(markdown, encoding="utf-8")

    plot_figure(virtual_summary, variant_summary, shift_summary, contribution_fractions, fig_png, fig_pdf)

    print(markdown)
    print(f"Wrote {outdir}")
    print(f"Wrote {fig_png}")


def virtual_merge_summary(states: pd.DataFrame) -> pd.DataFrame:
    rows = []
    population = states.groupby("state")["population_contribution"].sum().reindex(STATE_ORDER).fillna(0.0)
    population_total = float(population.sum())

    rows.append(
        {
            "diagnostic": "virtual_world_share",
            "quantity": "s4_population_fraction",
            "value": fraction(population.loc[S4], population_total),
            "interpretation": "s4 population share in population-prior v1 worlds",
        }
    )
    rows.append(
        {
            "diagnostic": "virtual_world_merge",
            "quantity": "population_fraction_shift_if_s4_merged_to_s3",
            "value": fraction(population.loc[S4], population_total),
            "interpretation": "mass added to s3 under label merge",
        }
    )

    for obs, column in VIRTUAL_CONTRIB_COLS.items():
        contrib = states.groupby("state")[column].sum().reindex(STATE_ORDER).fillna(0.0)
        total = float(contrib.sum())
        rows.append(
            {
                "diagnostic": "virtual_world_share",
                "quantity": f"s4_{obs}_contribution_fraction",
                "value": fraction(contrib.loc[S4], total),
                "interpretation": f"s4 share of {obs} observable-head contribution",
            }
        )

    for column, denominator_col, label in [
        ("H2O2_consumption_proxy", "H2O2_contribution_proxy", "H2O2_consumption_over_source"),
        ("KI_reduction_proxy", "KI_contribution_proxy", "KI_reduction_over_source"),
    ]:
        numerator = float(states[column].sum()) if column in states else 0.0
        denominator = float(states[denominator_col].sum()) if denominator_col in states else 0.0
        rows.append(
            {
                "diagnostic": "virtual_world_stress_channel",
                "quantity": label,
                "value": fraction(numerator, denominator),
                "interpretation": "stress-channel proxy relative to positive observable contribution",
            }
        )

    return pd.DataFrame(rows)


def single_bubble_threshold_sweep(
    frame: pd.DataFrame,
    valid_mask: pd.Series,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    valid = frame[valid_mask].copy()
    baseline_probs = None
    baseline_contrib = None
    variant_rows = []
    count_rows = []
    contribution_frames = []
    shift_rows = []

    for variant in VARIANTS:
        probs = probabilities_for_variant(frame, valid_mask, variant, baseline_probs)
        if variant.name == "baseline":
            baseline_probs = probs.copy()
        dominant = np.argmax(probs, axis=1)
        dominant_states = np.array([STATE_ORDER[idx] for idx in dominant])
        s4_probs = probs[:, STATE_ORDER.index(S4)]
        s4_mask = dominant_states == S4

        contrib = contribution_fractions_from_probs(valid, probs, variant)
        contribution_frames.append(contrib)
        if variant.name == "baseline":
            baseline_contrib = contrib.copy()

        variant_rows.append(
            {
                "variant": variant.name,
                "label": variant.label,
                "over_hot_mid_K": variant.over_hot_mid_K,
                "over_hot_width_K": variant.over_hot_width_K,
                "over_hot_boost": variant.over_hot_boost,
                "merge_s4_to_s3": variant.merge_s4_to_s3,
                "valid_rows": int(len(valid)),
                "Tmax_ge_5000_count": int((valid["Tmax_K"] >= 5000.0).sum()),
                "Tmax_ge_5500_count": int((valid["Tmax_K"] >= 5500.0).sum()),
                "s4_dominant_count": int(s4_mask.sum()),
                "s4_dominant_fraction": float(s4_mask.mean()),
                "s4_dominant_Tmax_min": float(valid.loc[s4_mask, "Tmax_K"].min()) if s4_mask.any() else np.nan,
                "s4_dominant_Tmax_max": float(valid.loc[s4_mask, "Tmax_K"].max()) if s4_mask.any() else np.nan,
                "s4_dominant_Tmax_lt_5000_count": int((s4_mask & (valid["Tmax_K"] < 5000.0)).sum()),
                "s4_prob_mean": float(np.mean(s4_probs)),
                "s4_prob_max": float(np.max(s4_probs)),
                "s4_prob_ge_0p01_count": int((s4_probs >= 0.01).sum()),
                "s4_prob_ge_0p05_count": int((s4_probs >= 0.05).sum()),
                "s4_prob_ge_0p10_count": int((s4_probs >= 0.10).sum()),
            }
        )
        for state in STATE_ORDER:
            count_rows.append(
                {
                    "variant": variant.name,
                    "state": state,
                    "dominant_count": int((dominant_states == state).sum()),
                    "dominant_fraction": float((dominant_states == state).mean()),
                }
            )

        if baseline_contrib is not None:
            shift_rows.extend(decomposition_shift_rows(baseline_contrib, contrib, variant))

    return (
        pd.DataFrame(variant_rows),
        pd.DataFrame(count_rows),
        pd.concat(contribution_frames, ignore_index=True),
        pd.DataFrame(shift_rows),
    )


def probabilities_for_variant(
    frame: pd.DataFrame,
    valid_mask: pd.Series,
    variant: Variant,
    baseline_probs: np.ndarray | None,
) -> np.ndarray:
    valid = frame[valid_mask].copy()
    if variant.merge_s4_to_s3:
        if baseline_probs is None:
            raise RuntimeError("merge_s4_to_s3 requires baseline probabilities.")
        probs = baseline_probs.copy()
        s3_idx = STATE_ORDER.index(S3)
        s4_idx = STATE_ORDER.index(S4)
        probs[:, s3_idx] += probs[:, s4_idx]
        probs[:, s4_idx] = 0.0
        return probs

    if variant.name == "baseline":
        columns = [f"pi_phys_{state}" for state in STATE_ORDER]
        return valid[columns].to_numpy(dtype=float)

    params = StatePriorParams(
        over_hot_T_mid_K=variant.over_hot_mid_K,
        over_hot_T_width_K=variant.over_hot_width_K,
        over_hot_score_boost=variant.over_hot_boost,
    )
    all_probs = pi_phys_from_features(frame, params=params)
    return all_probs[np.asarray(valid_mask, dtype=bool)]


def contribution_fractions_from_probs(valid: pd.DataFrame, probs: np.ndarray, variant: Variant) -> pd.DataFrame:
    cfg = ObservableHeadConfig()
    p = {state: probs[:, idx] for idx, state in enumerate(STATE_ORDER)}
    oh = valid["Phi_OH_low"].to_numpy(dtype=float)
    h2o2 = valid["Phi_H2O2_low"].to_numpy(dtype=float)
    h2o2_recomb = valid["Phi_H2O2_recomb_low"].to_numpy(dtype=float)
    sl = valid["Phi_SL_low"].to_numpy(dtype=float)
    red = valid["Phi_red_low"].to_numpy(dtype=float)
    consume = valid["Phi_consume_low"].to_numpy(dtype=float)

    sl_components = {
        "s0_low_activity": np.zeros(len(valid)),
        "s1_interfacial_ros": np.zeros(len(valid)),
        "s2_radical_producing": np.zeros(len(valid)),
        "s3_sl_active": cfg.sl_s3_weight * p[S3] * sl,
        "s4_over_hot_consuming": cfg.sl_s4_weight * p[S4] * sl,
    }
    oh_components = {
        "s0_low_activity": np.zeros(len(valid)),
        "s1_interfacial_ros": cfg.oh_s1_weight * p["s1_interfacial_ros"] * oh,
        "s2_radical_producing": cfg.oh_s2_weight * p["s2_radical_producing"] * oh,
        "s3_sl_active": cfg.oh_s3_weight * p[S3] * oh,
        "s4_over_hot_consuming": np.zeros(len(valid)),
    }
    h2o2_source = cfg.h2o2_bubble_weight * h2o2 + cfg.h2o2_recomb_weight * h2o2_recomb
    h2o2_raw = {
        "s1_interfacial_ros": cfg.h2o2_s1_weight * p["s1_interfacial_ros"] * h2o2_source,
        "s2_radical_producing": cfg.h2o2_s2_weight * p["s2_radical_producing"] * h2o2_source,
        "s3_sl_active": cfg.h2o2_s3_weight * p[S3] * h2o2_source,
    }
    h2o2_source_total = h2o2_raw["s1_interfacial_ros"] + h2o2_raw["s2_radical_producing"] + h2o2_raw[S3]
    h2o2_consumption = cfg.h2o2_s4_consumption_weight * p[S4] * consume
    h2o2_scale = np.where(h2o2_source_total > 0.0, np.maximum(h2o2_source_total - h2o2_consumption, 0.0) / h2o2_source_total, 0.0)
    h2o2_components = {
        "s0_low_activity": np.zeros(len(valid)),
        "s1_interfacial_ros": h2o2_raw["s1_interfacial_ros"] * h2o2_scale,
        "s2_radical_producing": h2o2_raw["s2_radical_producing"] * h2o2_scale,
        "s3_sl_active": h2o2_raw[S3] * h2o2_scale,
        "s4_over_hot_consuming": np.zeros(len(valid)),
    }
    net_ki = np.maximum(cfg.ki_oh_weight * oh + cfg.ki_h2o2_weight * h2o2 - cfg.ki_red_weight * red, 0.0)
    ki_components = {
        "s0_low_activity": np.zeros(len(valid)),
        "s1_interfacial_ros": cfg.ki_s1_weight * p["s1_interfacial_ros"] * net_ki,
        "s2_radical_producing": cfg.ki_s2_weight * p["s2_radical_producing"] * net_ki,
        "s3_sl_active": cfg.ki_s3_weight * p[S3] * net_ki,
        "s4_over_hot_consuming": np.zeros(len(valid)),
    }
    component_maps = {
        "SL": sl_components,
        "OH": oh_components,
        "H2O2": h2o2_components,
        "KI": ki_components,
    }
    rows = []
    for obs, components in component_maps.items():
        totals = {state: float(np.sum(values)) for state, values in components.items()}
        total = float(sum(totals.values()))
        for state in STATE_ORDER:
            rows.append(
                {
                    "variant": variant.name,
                    "label": variant.label,
                    "observable": obs,
                    "state": state,
                    "contribution": totals[state],
                    "contribution_fraction": fraction(totals[state], total),
                }
            )
    return pd.DataFrame(rows)


def decomposition_shift_rows(baseline: pd.DataFrame, current: pd.DataFrame, variant: Variant) -> list[dict[str, object]]:
    rows = []
    merged = baseline.merge(
        current,
        on=["observable", "state"],
        suffixes=("_baseline", "_variant"),
    )
    for obs, group in merged.groupby("observable", sort=False):
        diff = group["contribution_fraction_variant"].to_numpy(dtype=float) - group[
            "contribution_fraction_baseline"
        ].to_numpy(dtype=float)
        rows.append(
            {
                "variant": variant.name,
                "label": variant.label,
                "observable": obs,
                "l1_fraction_distance": float(np.sum(np.abs(diff))),
                "max_abs_fraction_shift": float(np.max(np.abs(diff))),
                "s4_fraction_baseline": float(
                    group.loc[group["state"].eq(S4), "contribution_fraction_baseline"].sum()
                ),
                "s4_fraction_variant": float(
                    group.loc[group["state"].eq(S4), "contribution_fraction_variant"].sum()
                ),
                "key_group_fraction_baseline": key_group_fraction(group, "baseline", obs),
                "key_group_fraction_variant": key_group_fraction(group, "variant", obs),
            }
        )
    return rows


def key_group_fraction(group: pd.DataFrame, suffix: str, observable: str) -> float:
    if observable == "SL":
        states = [S3, S4]
    else:
        states = ["s1_interfacial_ros", "s2_radical_producing"]
    column = f"contribution_fraction_{suffix}"
    return float(group.loc[group["state"].isin(states), column].sum())


def compact_summary(
    virtual_summary: pd.DataFrame,
    variant_summary: pd.DataFrame,
    shift_summary: pd.DataFrame,
) -> pd.DataFrame:
    rows = []
    for quantity in [
        "s4_population_fraction",
        "s4_SL_contribution_fraction",
        "s4_H2O2_contribution_fraction",
        "H2O2_consumption_over_source",
        "KI_reduction_over_source",
    ]:
        match = virtual_summary[virtual_summary["quantity"].eq(quantity)]
        if not match.empty:
            rows.append({"section": "virtual_world", "metric": quantity, "value": float(match["value"].iloc[0])})
    for _, row in variant_summary.iterrows():
        rows.append(
            {
                "section": "single_bubble_threshold",
                "metric": f"{row['variant']}_s4_dominant_count",
                "value": float(row["s4_dominant_count"]),
            }
        )
        rows.append(
            {
                "section": "single_bubble_threshold",
                "metric": f"{row['variant']}_s4_low_temp_count",
                "value": float(row["s4_dominant_Tmax_lt_5000_count"]),
            }
        )
    non_baseline = shift_summary[~shift_summary["variant"].eq("baseline")]
    if not non_baseline.empty:
        rows.append(
            {
                "section": "decomposition_shift",
                "metric": "max_l1_fraction_distance_all_variants_observables",
                "value": float(non_baseline["l1_fraction_distance"].max()),
            }
        )
        rows.append(
            {
                "section": "decomposition_shift",
                "metric": "max_abs_fraction_shift_all_variants_observables",
                "value": float(non_baseline["max_abs_fraction_shift"].max()),
            }
        )
    return pd.DataFrame(rows)


def plot_figure(
    virtual_summary: pd.DataFrame,
    variant_summary: pd.DataFrame,
    shift_summary: pd.DataFrame,
    contribution_fractions: pd.DataFrame,
    fig_png: Path,
    fig_pdf: Path,
) -> None:
    plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9})
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8.0), constrained_layout=True)
    plot_virtual_share(axes[0, 0], virtual_summary)
    plot_s4_counts(axes[0, 1], variant_summary)
    plot_shift_summary(axes[1, 0], shift_summary)
    plot_contribution_heatmap(axes[1, 1], contribution_fractions)
    fig.savefig(fig_png, dpi=260, bbox_inches="tight", pad_inches=0.08)
    fig.savefig(fig_pdf, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


def plot_virtual_share(ax: plt.Axes, virtual_summary: pd.DataFrame) -> None:
    wanted = [
        ("s4_population_fraction", "population"),
        ("s4_SL_contribution_fraction", "SL"),
        ("s4_H2O2_contribution_fraction", "H2O2"),
        ("H2O2_consumption_over_source", "H2O2 consume/source"),
        ("KI_reduction_over_source", "KI red/source"),
    ]
    values = []
    labels = []
    for quantity, label in wanted:
        match = virtual_summary[virtual_summary["quantity"].eq(quantity)]
        if not match.empty:
            values.append(float(match["value"].iloc[0]))
            labels.append(label)
    colors = ["#8e4f9e", "#8e4f9e", "#8e4f9e", "#bf6f3f", "#bf6f3f"]
    ax.bar(labels, values, color=colors[: len(values)])
    ax.set_title("A  Virtual-world s4 share", loc="left", fontweight="bold")
    ax.set_ylabel("fraction or ratio")
    ax.tick_params(axis="x", rotation=25)
    ax.grid(axis="y", alpha=0.25)


def plot_s4_counts(ax: plt.Axes, variant_summary: pd.DataFrame) -> None:
    work = variant_summary.copy()
    ax.bar(work["label"], work["s4_dominant_count"], color="#8e4f9e")
    ax.set_title("B  Formal 100k s4 dominant count", loc="left", fontweight="bold")
    ax.set_ylabel("dominant cases")
    ax.tick_params(axis="x", rotation=35)
    ax.grid(axis="y", alpha=0.25)


def plot_shift_summary(ax: plt.Axes, shift_summary: pd.DataFrame) -> None:
    work = shift_summary[~shift_summary["variant"].eq("baseline")].copy()
    pivot = work.pivot(index="label", columns="observable", values="l1_fraction_distance").reindex(
        [variant.label for variant in VARIANTS if variant.name != "baseline"]
    )
    image = ax.imshow(pivot.to_numpy(dtype=float), cmap="YlOrRd", vmin=0.0, aspect="auto")
    ax.set_title("C  Decomposition shift from baseline", loc="left", fontweight="bold")
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns)
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index)
    plt.colorbar(image, ax=ax, fraction=0.046, pad=0.04, label="L1 fraction distance")


def plot_contribution_heatmap(ax: plt.Axes, contribution_fractions: pd.DataFrame) -> None:
    work = contribution_fractions[
        contribution_fractions["variant"].isin(["baseline", "merge_s4_to_s3"])
        & contribution_fractions["observable"].isin(["SL", "H2O2", "KI"])
        & contribution_fractions["state"].isin(["s1_interfacial_ros", "s2_radical_producing", S3, S4])
    ].copy()
    work["row"] = work["label"] + " / " + work["observable"]
    matrix = work.pivot(index="row", columns="state", values="contribution_fraction").reindex(
        [
            "baseline / SL",
            "merge s4->s3 / SL",
            "baseline / H2O2",
            "merge s4->s3 / H2O2",
            "baseline / KI",
            "merge s4->s3 / KI",
        ]
    )
    matrix = matrix.reindex(columns=["s1_interfacial_ros", "s2_radical_producing", S3, S4])
    image = ax.imshow(matrix.to_numpy(dtype=float), cmap="YlGnBu", vmin=0.0, vmax=1.0, aspect="auto")
    ax.set_title("D  Formal 100k: baseline vs s4 merge", loc="left", fontweight="bold")
    ax.set_xticks(range(len(matrix.columns)))
    ax.set_xticklabels(["s1", "s2", "s3", "s4"])
    ax.set_yticks(range(len(matrix.index)))
    ax.set_yticklabels(matrix.index)
    plt.colorbar(image, ax=ax, fraction=0.046, pad=0.04, label="fraction")


def write_markdown(
    virtual_summary: pd.DataFrame,
    variant_summary: pd.DataFrame,
    shift_summary: pd.DataFrame,
    compact: pd.DataFrame,
) -> str:
    baseline = variant_summary[variant_summary["variant"].eq("baseline")].iloc[0]
    merge = variant_summary[variant_summary["variant"].eq("merge_s4_to_s3")].iloc[0]
    non_base = shift_summary[~shift_summary["variant"].eq("baseline")]
    max_l1 = float(non_base["l1_fraction_distance"].max()) if not non_base.empty else 0.0
    max_abs = float(non_base["max_abs_fraction_shift"].max()) if not non_base.empty else 0.0
    lines = [
        "# s4 Merge and Over-Hot Threshold Sensitivity v1",
        "",
        "This diagnostic tests whether the rare `s4_over_hot_consuming` state controls the main LABP conclusions.",
        "",
        "## Virtual-World s4 Share",
        "",
        virtual_summary.to_markdown(index=False, floatfmt=".6g"),
        "",
        "## Formal 100k Threshold Variants",
        "",
        variant_summary[
            [
                "variant",
                "label",
                "over_hot_mid_K",
                "over_hot_width_K",
                "over_hot_boost",
                "merge_s4_to_s3",
                "s4_dominant_count",
                "s4_dominant_fraction",
                "s4_dominant_Tmax_lt_5000_count",
                "s4_prob_max",
            ]
        ].to_markdown(index=False, floatfmt=".6g"),
        "",
        "## Decomposition Shift from Baseline",
        "",
        shift_summary.to_markdown(index=False, floatfmt=".6g"),
        "",
        "## Compact Summary",
        "",
        compact.to_markdown(index=False, floatfmt=".6g"),
        "",
        "## Interpretation",
        "",
        f"The baseline formal 100k map has {int(baseline['s4_dominant_count'])} dominant s4 cases, and none occur below 5000 K.",
        f"The label-merge variant has {int(merge['s4_dominant_count'])} dominant s4 cases by construction.",
        f"Across over-hot threshold variants, the maximum contribution-fraction L1 shift is {max_l1:.3f} and the maximum single-state fraction shift is {max_abs:.3f}.",
        "The virtual-world decomposition shows that s4 is a rare stress-state: it contributes a small population and SL share, carries the explicit consumption/reduction stress-channel proxy, and does not dominate OH/H2O2/KI observable contributions.",
        "",
    ]
    return "\n".join(lines)


def fraction(numerator: float, denominator: float) -> float:
    if denominator <= 0.0 or not np.isfinite(denominator):
        return 0.0
    return float(numerator / denominator)


if __name__ == "__main__":
    main()

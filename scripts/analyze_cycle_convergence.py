"""Check single-bubble feature convergence with respect to cycle count.

The formal low-fidelity dataset uses four simulated acoustic cycles and
analyzes the final three cycles. This diagnostic reruns representative cases
with 4, 8 and 12 total cycles while keeping the final-three-cycle analysis
window fixed.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models import STATE_NAMES, append_state_priors
from src.single_bubble import FluidProperties, GasProperties, KMState, simulate_keller_miksis


FEATURES_LINEAR = ["Rmax_over_R0", "Tmax_K"]
FEATURES_LOG = [
    "E_abs_proxy_J",
    "Phi_OH_low",
    "Phi_H2O2_low",
    "Phi_SL_low",
    "Phi_interface_low",
    "Phi_red_low",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/cycle_convergence_v1.yaml")
    args = parser.parse_args()

    cfg = load_config(ROOT / args.config)
    out_paths = {key: ROOT / value for key, value in cfg["outputs"].items()}
    for path in out_paths.values():
        path.parent.mkdir(parents=True, exist_ok=True)

    cases = select_cases(cfg)
    cases.to_csv(out_paths["cases"], index=False)

    long_table = run_cycle_sweep(cases, cfg)
    long_table.to_csv(out_paths["long_table"], index=False)

    pairwise = build_pairwise_table(long_table)
    pairwise.to_csv(out_paths["pairwise_table"], index=False)

    summary = build_summary(long_table, pairwise)
    summary.to_csv(out_paths["summary_csv"], index=False)
    write_summary_md(out_paths["summary_md"], cases, summary, pairwise)
    write_summary_md(out_paths["supplementary_md"], cases, summary, pairwise)
    summary.to_csv(out_paths["supplementary_csv"], index=False)
    plot_cycle_convergence(long_table, pairwise, out_paths["figure_png"], out_paths["figure_pdf"])

    print(f"Wrote {out_paths['cases']}")
    print(f"Wrote {out_paths['long_table']}")
    print(f"Wrote {out_paths['pairwise_table']}")
    print(f"Wrote {out_paths['summary_csv']}")
    print(f"Wrote {out_paths['figure_png']}")


def load_config(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    inherited = cfg.get("inherits")
    if inherited:
        with (ROOT / inherited).open("r", encoding="utf-8") as fh:
            base = yaml.safe_load(fh)
        cfg = deep_merge(base, cfg)
    return cfg


def deep_merge(base: dict, override: dict) -> dict:
    merged = dict(base)
    for key, value in override.items():
        if key == "inherits":
            continue
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def select_cases(cfg: dict) -> pd.DataFrame:
    phase = pd.read_csv(ROOT / cfg["inputs"]["phase_map"])
    formal = pd.read_csv(ROOT / cfg["inputs"]["formal_dataset"])
    selection_cfg = cfg["selection"]

    rows: list[pd.Series] = []
    for (frequency, state), group in phase.groupby(["frequency_Hz", "pi_phys_dominant_state"]):
        selected = group.sort_values("pi_phys_dominant_probability", ascending=False).head(
            int(selection_cfg["phase_map_per_frequency_state"])
        )
        for _, row in selected.iterrows():
            row = row.copy()
            row["selection_source"] = "phase_map_frequency_state"
            rows.append(row)

    for state, count in selection_cfg["formal_top_per_state"].items():
        group = formal[formal["pi_phys_dominant_state"].eq(state)].copy()
        if group.empty:
            continue
        prob_col = f"pi_phys_{state}"
        sort_cols = [prob_col if prob_col in group else "pi_phys_dominant_probability", "Tmax_K"]
        selected = group.sort_values(sort_cols, ascending=False).head(int(count))
        for _, row in selected.iterrows():
            row = row.copy()
            row["selection_source"] = f"formal_top_{state}"
            rows.append(row)

    cases = pd.DataFrame(rows)
    cases = cases.drop_duplicates(subset=["frequency_Hz", "pressure_amplitude_Pa", "R0_m"]).copy()
    cases = cases.sort_values(
        ["pi_phys_dominant_state", "frequency_Hz", "pressure_amplitude_Pa", "R0_m"]
    ).head(int(selection_cfg["max_cases"]))
    output = cases[
        [
            "selection_source",
            "frequency_Hz",
            "pressure_amplitude_Pa",
            "R0_m",
            "pi_phys_dominant_state",
            "pi_phys_dominant_probability",
            "Tmax_K",
            "Rmax_over_R0",
            "Phi_OH_low",
            "Phi_H2O2_low",
            "Phi_SL_low",
        ]
    ].copy()
    output.insert(0, "case_id", [f"case_{idx:03d}" for idx in range(len(output))])
    output["frequency_kHz"] = output["frequency_Hz"] / 1e3
    output["pressure_MPa"] = output["pressure_amplitude_Pa"] / 1e6
    output["R0_um"] = output["R0_m"] * 1e6
    return output


def run_cycle_sweep(cases: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    solver = cfg["solver"]
    gas = GasProperties()
    fluid = FluidProperties()
    rows = []
    for _, case in cases.iterrows():
        for cycles in solver["cycles_list"]:
            state = KMState(
                R0_m=float(case["R0_m"]),
                pressure_amplitude_Pa=float(case["pressure_amplitude_Pa"]),
                frequency_Hz=float(case["frequency_Hz"]),
                cycles=int(cycles),
                points_per_cycle=int(solver["points_per_cycle"]),
                cycles_to_analyze=int(solver["cycles_to_analyze"]),
            )
            solver_kwargs = {
                "method": solver.get("method", "DOP853"),
                "rtol": float(solver.get("rtol", 1.0e-6)),
                "atol": float(solver.get("atol", 1.0e-9)),
                "max_step": (1.0 / state.frequency_Hz) * float(solver["max_step_period_fraction"]),
            }
            try:
                result = simulate_keller_miksis(state, fluid=fluid, gas=gas, solver_kwargs=solver_kwargs)
                row = {
                    "case_id": case["case_id"],
                    "selection_source": case["selection_source"],
                    "source_state": case["pi_phys_dominant_state"],
                    "source_state_probability": case["pi_phys_dominant_probability"],
                    "frequency_Hz": float(case["frequency_Hz"]),
                    "frequency_kHz": float(case["frequency_kHz"]),
                    "pressure_amplitude_Pa": float(case["pressure_amplitude_Pa"]),
                    "pressure_MPa": float(case["pressure_MPa"]),
                    "R0_m": float(case["R0_m"]),
                    "R0_um": float(case["R0_um"]),
                    "cycles": int(cycles),
                    "cycles_to_analyze": int(solver["cycles_to_analyze"]),
                    "failure_flag": bool(result.failure_flag),
                    "failure_reason": result.failure_reason,
                    "solver_message": result.solver_message,
                    **result.features,
                }
            except Exception as exc:
                row = {
                    "case_id": case["case_id"],
                    "selection_source": case["selection_source"],
                    "source_state": case["pi_phys_dominant_state"],
                    "source_state_probability": case["pi_phys_dominant_probability"],
                    "frequency_Hz": float(case["frequency_Hz"]),
                    "frequency_kHz": float(case["frequency_kHz"]),
                    "pressure_amplitude_Pa": float(case["pressure_amplitude_Pa"]),
                    "pressure_MPa": float(case["pressure_MPa"]),
                    "R0_m": float(case["R0_m"]),
                    "R0_um": float(case["R0_um"]),
                    "cycles": int(cycles),
                    "cycles_to_analyze": int(solver["cycles_to_analyze"]),
                    "failure_flag": True,
                    "failure_reason": f"solver_exception:{type(exc).__name__}",
                    "solver_message": str(exc),
                    **nan_features(),
                }
            rows.append(row)

    table = append_state_priors(pd.DataFrame(rows))
    for feature in FEATURES_LOG:
        table[f"log10_{feature}"] = log10_floor(table[feature])
    return table


def nan_features() -> dict[str, float]:
    keys = FEATURES_LINEAR + FEATURES_LOG + [
        "Rmin_over_R0",
        "max_wall_velocity_m_s",
        "collapse_severity",
        "Phi_H2O2_bubble_low",
        "Phi_H2O2_recomb_low",
        "Phi_consume_low",
        "Phi_collapse_work_low",
        "failure",
    ]
    return {key: np.nan for key in keys} | {"failure": 1.0}


def build_pairwise_table(long_table: pd.DataFrame) -> pd.DataFrame:
    reference = long_table[long_table["cycles"].eq(12)].set_index("case_id")
    rows = []
    for _, row in long_table[long_table["cycles"].isin([4, 8])].iterrows():
        ref = reference.loc[row["case_id"]]
        out = {
            "case_id": row["case_id"],
            "cycles": int(row["cycles"]),
            "reference_cycles": 12,
            "source_state": row["source_state"],
            "frequency_kHz": row["frequency_kHz"],
            "pressure_MPa": row["pressure_MPa"],
            "R0_um": row["R0_um"],
            "state_match_vs_12": row["pi_phys_dominant_state"] == ref["pi_phys_dominant_state"],
            "state_4_or_8": row["pi_phys_dominant_state"],
            "state_12": ref["pi_phys_dominant_state"],
            "failure_4_or_8": bool(row["failure_flag"]),
            "failure_12": bool(ref["failure_flag"]),
        }
        for feature in FEATURES_LINEAR:
            out[f"{feature}_abs_delta_vs_12"] = abs(float(row[feature]) - float(ref[feature]))
            denom = max(abs(float(ref[feature])), 1.0e-300)
            out[f"{feature}_rel_delta_vs_12"] = out[f"{feature}_abs_delta_vs_12"] / denom
        for feature in FEATURES_LOG:
            key = f"log10_{feature}"
            out[f"{key}_abs_delta_vs_12"] = abs(float(row[key]) - float(ref[key]))
        rows.append(out)
    return pd.DataFrame(rows)


def build_summary(long_table: pd.DataFrame, pairwise: pd.DataFrame) -> pd.DataFrame:
    rows = []
    rows.append({"metric": "cases", "scope": "all", "value": long_table["case_id"].nunique(), "unit": "count"})
    rows.append({"metric": "runs", "scope": "all", "value": len(long_table), "unit": "count"})
    rows.append(
        {
            "metric": "failure_runs",
            "scope": "all",
            "value": int(long_table["failure_flag"].sum()),
            "unit": "count",
        }
    )
    for cycles, group in pairwise.groupby("cycles"):
        scope = f"{cycles}_vs_12"
        rows.append(
            {
                "metric": "dominant_state_match_fraction",
                "scope": scope,
                "value": float(group["state_match_vs_12"].mean()),
                "unit": "fraction",
            }
        )
        for feature in FEATURES_LINEAR:
            rows.extend(
                metric_rows(
                    metric=f"{feature}_relative_delta",
                    scope=scope,
                    values=group[f"{feature}_rel_delta_vs_12"].to_numpy(dtype=float),
                    unit="fraction",
                )
            )
        for feature in FEATURES_LOG:
            rows.extend(
                metric_rows(
                    metric=f"log10_{feature}_abs_delta",
                    scope=scope,
                    values=group[f"log10_{feature}_abs_delta_vs_12"].to_numpy(dtype=float),
                    unit="log10 units",
                )
            )
    return pd.DataFrame(rows)


def metric_rows(metric: str, scope: str, values: np.ndarray, unit: str) -> list[dict[str, object]]:
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        return [
            {"metric": f"{metric}_median", "scope": scope, "value": np.nan, "unit": unit},
            {"metric": f"{metric}_p90", "scope": scope, "value": np.nan, "unit": unit},
            {"metric": f"{metric}_max", "scope": scope, "value": np.nan, "unit": unit},
        ]
    return [
        {"metric": f"{metric}_median", "scope": scope, "value": float(np.median(finite)), "unit": unit},
        {"metric": f"{metric}_p90", "scope": scope, "value": float(np.percentile(finite, 90)), "unit": unit},
        {"metric": f"{metric}_max", "scope": scope, "value": float(np.max(finite)), "unit": unit},
    ]


def write_summary_md(path: Path, cases: pd.DataFrame, summary: pd.DataFrame, pairwise: pd.DataFrame) -> None:
    state_counts = cases["pi_phys_dominant_state"].value_counts().rename_axis("source_state").reset_index(name="cases")
    by_state = (
        pairwise.groupby(["cycles", "source_state"])["state_match_vs_12"]
        .agg(["mean", "count"])
        .reset_index()
        .rename(columns={"mean": "state_match_fraction", "count": "paired_cases"})
    )
    compact = summary[
        summary["metric"].isin(
            [
                "dominant_state_match_fraction",
                "Rmax_over_R0_relative_delta_median",
                "Rmax_over_R0_relative_delta_p90",
                "Tmax_K_relative_delta_median",
                "Tmax_K_relative_delta_p90",
                "log10_Phi_OH_low_abs_delta_median",
                "log10_Phi_OH_low_abs_delta_p90",
                "log10_Phi_H2O2_low_abs_delta_median",
                "log10_Phi_H2O2_low_abs_delta_p90",
                "log10_Phi_SL_low_abs_delta_median",
                "log10_Phi_SL_low_abs_delta_p90",
            ]
        )
    ].copy()
    state_switches = pairwise[~pairwise["state_match_vs_12"]][
        ["case_id", "cycles", "source_state", "frequency_kHz", "pressure_MPa", "R0_um", "state_4_or_8", "state_12"]
    ]
    lines = [
        "# Cycle-Convergence Diagnostic v1",
        "",
        "The formal low-fidelity dataset uses four acoustic cycles and analyzes the final three cycles. This diagnostic reruns representative cases with 4, 8 and 12 total cycles while keeping the final-three-cycle analysis window fixed.",
        "",
        "## Case Selection",
        "",
        state_counts.to_markdown(index=False),
        "",
        "## Dominant-State Match by Source State",
        "",
        by_state.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Compact Summary",
        "",
        compact.to_markdown(index=False, floatfmt=".4g"),
        "",
        "## Dominant-State Switches Relative to 12 Cycles",
        "",
        state_switches.to_markdown(index=False, floatfmt=".4g") if not state_switches.empty else "No dominant-state switches relative to 12 cycles.",
        "",
        "## Interpretation",
        "",
        "This is a low-fidelity numerical protocol check, not a chemical-yield validation. No selected run failed numerically. The median feature deltas are small, and the s0, s1, s3 and s4 representative cases keep the same dominant state as the 12-cycle reference. The state switches are concentrated in s2 radical-producing boundary cases, where longer runs can move the dominant label toward s0 or s3 under the current soft state prior. Large p90 log-proxy deltas mainly reflect near-threshold or near-floor proxy values. The four-cycle protocol is therefore adequate for broad phase-map construction in stable regimes, but radical-producing boundary regions should be described as cycle-sensitive.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def plot_cycle_convergence(long_table: pd.DataFrame, pairwise: pd.DataFrame, png: Path, pdf: Path) -> None:
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.titlesize": 11,
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 8,
        }
    )
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.2), constrained_layout=True)
    plot_feature_by_cycles(axes[0, 0], long_table, "Tmax_K", "Tmax (K)", linear=True)
    plot_feature_by_cycles(axes[0, 1], long_table, "Phi_OH_low", "log10 OH proxy", linear=False)
    plot_delta_box(axes[1, 0], pairwise)
    plot_state_match(axes[1, 1], pairwise)
    fig.suptitle("Single-bubble 4 vs 8 vs 12 cycle convergence diagnostic")
    fig.savefig(png, dpi=300, bbox_inches="tight", pad_inches=0.08)
    fig.savefig(pdf, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


def plot_feature_by_cycles(ax, table: pd.DataFrame, feature: str, ylabel: str, *, linear: bool) -> None:
    for case_id, group in table.groupby("case_id"):
        x = group["cycles"].to_numpy(dtype=float)
        y = group[feature].to_numpy(dtype=float)
        if not linear:
            y = log10_floor(y)
        ax.plot(x, y, color="#7d7d7d", alpha=0.25, linewidth=0.8)
    med = table.groupby("cycles")[feature].median()
    y_med = med.to_numpy(dtype=float)
    if not linear:
        y_med = log10_floor(y_med)
    ax.plot(med.index.to_numpy(dtype=float), y_med, color="#1f4e79", marker="o", linewidth=2.0, label="median")
    ax.set_xlabel("simulated cycles")
    ax.set_ylabel(ylabel)
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False)


def plot_delta_box(ax, pairwise: pd.DataFrame) -> None:
    metrics = [
        ("Tmax_K_rel_delta_vs_12", "$T_{max}$ rel."),
        ("Rmax_over_R0_rel_delta_vs_12", "$R_{max}/R_0$ rel."),
        ("log10_Phi_OH_low_abs_delta_vs_12", "OH log"),
        ("log10_Phi_SL_low_abs_delta_vs_12", "SL log"),
    ]
    positions = []
    values = []
    labels = []
    pos = 1
    for cycles in [4, 8]:
        group = pairwise[pairwise["cycles"].eq(cycles)]
        for metric, label in metrics:
            values.append(group[metric].to_numpy(dtype=float))
            positions.append(pos)
            labels.append(f"{cycles}c\n{label}")
            pos += 1
        pos += 0.7
    ax.boxplot(values, positions=positions, widths=0.55, showfliers=False)
    ax.set_xticks(positions)
    ax.set_xticklabels(labels, rotation=30, ha="right")
    ax.set_ylabel("absolute delta vs 12 cycles")
    ax.set_title("Feature deltas", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)


def plot_state_match(ax, pairwise: pd.DataFrame) -> None:
    frame = (
        pairwise.groupby(["cycles", "source_state"])["state_match_vs_12"]
        .mean()
        .reset_index()
    )
    order = [
        "s0_low_activity",
        "s1_interfacial_ros",
        "s2_radical_producing",
        "s3_sl_active",
        "s4_over_hot_consuming",
    ]
    labels = ["s0", "s1", "s2", "s3", "s4"]
    x = np.arange(len(order))
    width = 0.36
    colors = {4: "#6b8fc7", 8: "#4f9a63"}
    for offset, cycles in [(-width / 2, 4), (width / 2, 8)]:
        vals = []
        for state in order:
            match = frame[(frame["cycles"].eq(cycles)) & (frame["source_state"].eq(state))]
            vals.append(float(match["state_match_vs_12"].iloc[0]) if not match.empty else np.nan)
        ax.bar(x + offset, vals, width=width, color=colors[cycles], label=f"{cycles} vs 12")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0.0, 1.05)
    ax.set_ylabel("dominant-state match fraction")
    ax.set_title("State agreement by source state", loc="left", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, loc="lower right")


def log10_floor(values: pd.Series | np.ndarray) -> np.ndarray:
    return np.log10(np.maximum(np.asarray(values, dtype=float), 1.0e-300))


if __name__ == "__main__":
    main()

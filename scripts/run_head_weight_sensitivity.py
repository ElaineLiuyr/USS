"""Sensitivity analysis for observable-head weights."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


STATE_ORDER = [
    "s0_low_activity",
    "s1_interfacial_ros",
    "s2_radical_producing",
    "s3_sl_active",
    "s4_over_hot_consuming",
]
OBSERVABLES = ["SL", "OH", "H2O2", "KI"]
OBS_COLUMNS = {"SL": "Y_SL", "OH": "Y_OH", "H2O2": "Y_H2O2", "KI": "Y_KI"}
DEFAULT_WEIGHTS = {
    "SL": {"s3_sl_active": 1.0, "s4_over_hot_consuming": 0.65},
    "OH": {"s1_interfacial_ros": 0.65, "s2_radical_producing": 1.0, "s3_sl_active": 0.25},
    "H2O2": {"s1_interfacial_ros": 1.0, "s2_radical_producing": 1.0, "s3_sl_active": 0.25},
    "KI": {"s1_interfacial_ros": 1.0, "s2_radical_producing": 1.0, "s3_sl_active": 0.20},
}
DEFAULT_CONSUME_WEIGHT = 0.25


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-csv", default="data/virtual_worlds/population_prior_v1_2k/latent_state_decomposition.csv")
    parser.add_argument("--macro-csv", default="data/virtual_worlds/population_prior_v1_2k/macro_observables.csv")
    parser.add_argument("--outdir", default="results/observables/head_sensitivity")
    parser.add_argument("--figure", default="figures/draft/head_weight_sensitivity_v1.png")
    parser.add_argument("--scenarios", type=int, default=512)
    parser.add_argument("--seed", type=int, default=20260625)
    args = parser.parse_args()

    states = pd.read_csv(ROOT / args.state_csv)
    macro = pd.read_csv(ROOT / args.macro_csv)
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    figure_path = ROOT / args.figure
    figure_path.parent.mkdir(parents=True, exist_ok=True)

    components = build_component_tables(states)
    floors = observable_floors(macro)
    rng = np.random.default_rng(args.seed)
    scenarios = scenario_weights(args.scenarios, rng)

    default_macro, default_state = evaluate_scenario(components, scenarios[0])
    scenario_rows = []
    global_rows = []
    for scenario in scenarios:
        scenario_macro, scenario_state = evaluate_scenario(components, scenario)
        metrics = scenario_metrics(
            scenario=scenario,
            scenario_macro=scenario_macro,
            scenario_state=scenario_state,
            default_macro=default_macro,
            default_state=default_state,
            floors=floors,
        )
        scenario_rows.append(metrics)
        global_rows.extend(global_fraction_rows(scenario, scenario_state))

    scenario_frame = pd.DataFrame(scenario_rows)
    global_frame = pd.DataFrame(global_rows)
    stability = dominant_stability(scenario_frame)
    shift_summary = observable_shift_summary(scenario_frame)
    corr_summary = correlation_summary(scenario_frame)
    quantiles = global_fraction_quantiles(global_frame)

    scenario_frame.to_csv(outdir / "scenarios.csv", index=False)
    global_frame.to_csv(outdir / "global_state_fractions_by_scenario.csv", index=False)
    stability.to_csv(outdir / "dominant_state_stability.csv", index=False)
    shift_summary.to_csv(outdir / "observable_shift_summary.csv", index=False)
    corr_summary.to_csv(outdir / "correlation_distance_summary.csv", index=False)
    quantiles.to_csv(outdir / "global_state_fraction_quantiles.csv", index=False)
    plot_sensitivity(scenario_frame, stability, figure_path)
    (outdir / "head_sensitivity.md").write_text(
        sensitivity_markdown(stability, shift_summary, corr_summary, quantiles, figure_path),
        encoding="utf-8",
    )
    print((outdir / "head_sensitivity.md").read_text(encoding="utf-8"))
    print(f"Wrote {outdir}")


def build_component_tables(states: pd.DataFrame) -> dict[str, pd.DataFrame]:
    keys = ["world_id", "condition_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]
    components: dict[str, pd.DataFrame] = {}
    for obs in ["SL", "OH", "KI"]:
        col = f"{obs}_contribution_proxy"
        pivot = states.pivot_table(index=keys, columns="state", values=col, aggfunc="sum", fill_value=0.0)
        for state in STATE_ORDER:
            if state not in pivot.columns:
                pivot[state] = 0.0
        raw = pivot[STATE_ORDER].copy()
        for state in STATE_ORDER:
            weight = DEFAULT_WEIGHTS.get(obs, {}).get(state, 0.0)
            raw[state] = raw[state] / weight if weight > 0.0 else 0.0
        components[obs] = raw.reset_index()

    h2o2_pivot = states.pivot_table(index=keys, columns="state", values="H2O2_contribution_proxy", aggfunc="sum", fill_value=0.0)
    for state in STATE_ORDER:
        if state not in h2o2_pivot.columns:
            h2o2_pivot[state] = 0.0
    consume = states.groupby(keys)["H2O2_consumption_proxy"].sum()
    h2o2_raw = h2o2_pivot[STATE_ORDER].copy()
    for state in STATE_ORDER:
        weight = DEFAULT_WEIGHTS["H2O2"].get(state, 0.0)
        h2o2_raw[state] = h2o2_raw[state] / weight if weight > 0.0 else 0.0
    h2o2_raw["consume_raw"] = consume / DEFAULT_CONSUME_WEIGHT
    components["H2O2"] = h2o2_raw.reset_index()
    return components


def scenario_weights(count: int, rng: np.random.Generator) -> list[dict]:
    keys = []
    for obs, weights in DEFAULT_WEIGHTS.items():
        for state in weights:
            keys.append((obs, state))
    scenarios = [make_scenario("default", 0, {key: 1.0 for key in keys}, consume_factor=1.0)]
    for idx in range(1, count + 1):
        factors = {key: float(np.exp(rng.uniform(np.log(0.5), np.log(1.5)))) for key in keys}
        consume_factor = float(np.exp(rng.uniform(np.log(0.5), np.log(1.5))))
        scenarios.append(make_scenario("random_loguniform_0p5_1p5", idx, factors, consume_factor))
    return scenarios


def make_scenario(kind: str, scenario_id: int, factors: dict[tuple[str, str], float], consume_factor: float) -> dict:
    weights = {}
    for obs, defaults in DEFAULT_WEIGHTS.items():
        weights[obs] = {
            state: default * factors.get((obs, state), 1.0)
            for state, default in defaults.items()
        }
    return {
        "scenario_id": scenario_id,
        "scenario_kind": kind,
        "weights": weights,
        "h2o2_consume_weight": DEFAULT_CONSUME_WEIGHT * consume_factor,
        "consume_factor": consume_factor,
        **{f"{obs}_{state}_factor": factors.get((obs, state), 1.0) for obs, state in factors},
    }


def evaluate_scenario(components: dict[str, pd.DataFrame], scenario: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    macro = None
    state_rows = []
    for obs in OBSERVABLES:
        table = components[obs].copy()
        weighted = pd.DataFrame(index=table.index)
        if obs == "H2O2":
            source_total = np.zeros(len(table), dtype=float)
            for state in STATE_ORDER:
                value = table[state].to_numpy(dtype=float) * scenario["weights"][obs].get(state, 0.0)
                weighted[state] = value
                source_total += value
            consume = table["consume_raw"].to_numpy(dtype=float) * scenario["h2o2_consume_weight"]
            net_total = np.maximum(source_total - consume, 0.0)
            scale = np.divide(net_total, source_total, out=np.zeros_like(net_total), where=source_total > 0.0)
            for state in STATE_ORDER:
                weighted[state] = weighted[state].to_numpy(dtype=float) * scale
            total = net_total
        else:
            total = np.zeros(len(table), dtype=float)
            for state in STATE_ORDER:
                value = table[state].to_numpy(dtype=float) * scenario["weights"].get(obs, {}).get(state, 0.0)
                weighted[state] = value
                total += value
        obs_col = OBS_COLUMNS[obs]
        base_cols = ["world_id", "condition_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"]
        obs_macro = table[base_cols].copy()
        obs_macro[obs_col] = total
        if macro is None:
            macro = obs_macro
        else:
            macro = macro.merge(obs_macro[["world_id", obs_col]], on="world_id", how="inner")
        denom = max(float(total.sum()), 1.0e-300)
        for state in STATE_ORDER:
            state_rows.append(
                {
                    "scenario_id": scenario["scenario_id"],
                    "scenario_kind": scenario["scenario_kind"],
                    "observable": obs,
                    "state": state,
                    "global_contribution": float(weighted[state].sum()),
                    "global_fraction": float(weighted[state].sum() / denom),
                }
            )
    assert macro is not None
    return macro, pd.DataFrame(state_rows)


def scenario_metrics(
    scenario: dict,
    scenario_macro: pd.DataFrame,
    scenario_state: pd.DataFrame,
    default_macro: pd.DataFrame,
    default_state: pd.DataFrame,
    floors: dict[str, float],
) -> dict:
    merged = default_macro.merge(
        scenario_macro,
        on=["world_id", "condition_id", "reactor_type", "frequency_Hz", "pressure_Pa", "nuclei_mode"],
        suffixes=("_default", "_scenario"),
    )
    row = {
        "scenario_id": scenario["scenario_id"],
        "scenario_kind": scenario["scenario_kind"],
        "h2o2_consume_factor": scenario["consume_factor"],
    }
    for key, value in scenario.items():
        if key.endswith("_factor"):
            row[key] = value
    true_logs = []
    scenario_logs = []
    for obs in OBSERVABLES:
        col = OBS_COLUMNS[obs]
        default_log = np.log10(np.maximum(merged[f"{col}_default"].to_numpy(dtype=float), floors[col]))
        scenario_log = np.log10(np.maximum(merged[f"{col}_scenario"].to_numpy(dtype=float), floors[col]))
        shift = scenario_log - default_log
        row[f"{obs}_median_abs_log10_shift"] = float(np.median(np.abs(shift)))
        row[f"{obs}_p90_abs_log10_shift"] = float(np.quantile(np.abs(shift), 0.9))
        true_logs.append(default_log)
        scenario_logs.append(scenario_log)
        default_dom = dominant_state(default_state, obs)
        scenario_dom = dominant_state(scenario_state, obs)
        row[f"{obs}_dominant_state"] = scenario_dom
        row[f"{obs}_dominant_matches_default"] = bool(scenario_dom == default_dom)
    row.update(corr_distance(np.column_stack(true_logs), np.column_stack(scenario_logs)))
    return row


def dominant_state(state_frame: pd.DataFrame, obs: str) -> str:
    subset = state_frame[state_frame["observable"].eq(obs)]
    if subset.empty:
        return "none"
    return str(subset.sort_values("global_fraction", ascending=False).iloc[0]["state"])


def global_fraction_rows(scenario: dict, state_frame: pd.DataFrame) -> list[dict]:
    rows = []
    for _, row in state_frame.iterrows():
        rows.append(
            {
                "scenario_id": scenario["scenario_id"],
                "scenario_kind": scenario["scenario_kind"],
                "observable": row["observable"],
                "state": row["state"],
                "global_fraction": row["global_fraction"],
            }
        )
    return rows


def dominant_stability(scenarios: pd.DataFrame) -> pd.DataFrame:
    rows = []
    random = scenarios[scenarios["scenario_id"] > 0]
    for obs in OBSERVABLES:
        rows.append(
            {
                "observable": obs,
                "scenarios": int(len(random)),
                "dominant_match_fraction": float(random[f"{obs}_dominant_matches_default"].mean()),
                "dominant_states_seen": ";".join(sorted(random[f"{obs}_dominant_state"].astype(str).unique())),
            }
        )
    return pd.DataFrame(rows)


def observable_shift_summary(scenarios: pd.DataFrame) -> pd.DataFrame:
    rows = []
    random = scenarios[scenarios["scenario_id"] > 0]
    for obs in OBSERVABLES:
        rows.append(
            {
                "observable": obs,
                "median_of_median_abs_log10_shift": float(random[f"{obs}_median_abs_log10_shift"].median()),
                "p90_of_median_abs_log10_shift": float(random[f"{obs}_median_abs_log10_shift"].quantile(0.9)),
                "median_of_p90_abs_log10_shift": float(random[f"{obs}_p90_abs_log10_shift"].median()),
            }
        )
    return pd.DataFrame(rows)


def correlation_summary(scenarios: pd.DataFrame) -> pd.DataFrame:
    random = scenarios[scenarios["scenario_id"] > 0]
    return pd.DataFrame(
        [
            {
                "scenarios": int(len(random)),
                "median_corr_frobenius_distance": float(random["corr_frobenius_distance"].median()),
                "p90_corr_frobenius_distance": float(random["corr_frobenius_distance"].quantile(0.9)),
                "max_corr_frobenius_distance": float(random["corr_frobenius_distance"].max()),
                "median_corr_mean_abs_error": float(random["corr_mean_abs_error"].median()),
                "p90_corr_mean_abs_error": float(random["corr_mean_abs_error"].quantile(0.9)),
            }
        ]
    )


def global_fraction_quantiles(global_frame: pd.DataFrame) -> pd.DataFrame:
    random = global_frame[global_frame["scenario_id"] > 0]
    rows = []
    for (obs, state), group in random.groupby(["observable", "state"]):
        rows.append(
            {
                "observable": obs,
                "state": state,
                "q05": float(group["global_fraction"].quantile(0.05)),
                "q50": float(group["global_fraction"].quantile(0.50)),
                "q95": float(group["global_fraction"].quantile(0.95)),
            }
        )
    return pd.DataFrame(rows)


def observable_floors(macro: pd.DataFrame) -> dict[str, float]:
    floors = {}
    for col in OBS_COLUMNS.values():
        values = macro[col].to_numpy(dtype=float)
        positive = values[values > 0.0]
        floors[col] = max(float(positive.min()) * 0.1, 1.0e-80) if len(positive) else 1.0e-80
    return floors


def corr_distance(default_logs: np.ndarray, scenario_logs: np.ndarray) -> dict[str, float]:
    default_corr = safe_corrcoef(default_logs)
    scenario_corr = safe_corrcoef(scenario_logs)
    diff = scenario_corr - default_corr
    return {
        "corr_frobenius_distance": float(np.linalg.norm(diff)),
        "corr_mean_abs_error": float(np.mean(np.abs(diff))),
    }


def safe_corrcoef(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    corr = np.eye(values.shape[1], dtype=float)
    for i in range(values.shape[1]):
        for j in range(i + 1, values.shape[1]):
            xi = values[:, i]
            xj = values[:, j]
            if np.std(xi) <= 1.0e-12 or np.std(xj) <= 1.0e-12:
                c = 0.0
            else:
                c = float(np.corrcoef(xi, xj)[0, 1])
            corr[i, j] = corr[j, i] = c
    return corr


def plot_sensitivity(scenarios: pd.DataFrame, stability: pd.DataFrame, path: Path) -> None:
    random = scenarios[scenarios["scenario_id"] > 0]
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), constrained_layout=True)
    axes[0].bar(stability["observable"], stability["dominant_match_fraction"], color="#3b6da8")
    axes[0].set_ylim(0, 1.05)
    axes[0].set_ylabel("dominant-state match fraction")
    axes[0].set_title("A  Dominant-state stability", loc="left", fontweight="bold")
    axes[0].grid(True, axis="y", alpha=0.25)

    shift_data = [random[f"{obs}_median_abs_log10_shift"].to_numpy(dtype=float) for obs in OBSERVABLES]
    axes[1].boxplot(shift_data, tick_labels=OBSERVABLES, showfliers=False)
    axes[1].set_ylabel("median absolute log10 shift")
    axes[1].set_title("B  Observable shift", loc="left", fontweight="bold")
    axes[1].grid(True, axis="y", alpha=0.25)

    axes[2].hist(random["corr_frobenius_distance"], bins=24, color="#5b9279", alpha=0.9)
    axes[2].set_xlabel("correlation-matrix distance")
    axes[2].set_ylabel("scenarios")
    axes[2].set_title("C  Correlation stability", loc="left", fontweight="bold")
    axes[2].grid(True, axis="y", alpha=0.25)
    fig.savefig(path, dpi=220)
    plt.close(fig)


def sensitivity_markdown(
    stability: pd.DataFrame,
    shift: pd.DataFrame,
    corr: pd.DataFrame,
    quantiles: pd.DataFrame,
    figure_path: Path,
) -> str:
    return "\n".join(
        [
            "# Observable Head Weight Sensitivity",
            "",
            "Weights in the SL, OH, H2O2 and KI heads were perturbed independently by log-uniform factors in [0.5, 1.5].",
            "The analysis reuses the state-decomposition components from the population-prior worlds and checks whether the qualitative observable-state interpretation is stable.",
            "",
            f"- Figure: `{figure_path.relative_to(ROOT)}`",
            "",
            "## Dominant-State Stability",
            "",
            stability.to_markdown(index=False),
            "",
            "## Observable Shift Summary",
            "",
            shift.to_markdown(index=False),
            "",
            "## Correlation-Distance Summary",
            "",
            corr.to_markdown(index=False),
            "",
            "## Global Fraction Quantiles",
            "",
            quantiles.to_markdown(index=False),
            "",
            "## Interpretation",
            "",
            "- The sensitivity test is intended to check mechanism robustness, not to fit head weights.",
            "- Stable dominant states support the claim that observable decomposition is not an artifact of one exact weight set.",
            "- Large log-shifts indicate that absolute magnitudes remain head-weight dependent and should not be overclaimed.",
            "",
        ]
    )


if __name__ == "__main__":
    main()

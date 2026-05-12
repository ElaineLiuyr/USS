"""Diagnose whether freely learned latent states are identifiable.

This diagnostic intentionally does not reuse the physics-defined state labels
when fitting the free-state model. It asks a narrower question: if we factor
the four macroscopic observables into five unconstrained nonnegative components,
do those components consistently recover the physics-defined activity states?

The answer is used as an interpretability ablation. Good observable
reconstruction alone is not sufficient evidence that the free components have
mechanistic meaning.
"""

from __future__ import annotations

import argparse
from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.decomposition import NMF
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score
from sklearn.metrics.pairwise import cosine_similarity


ROOT = Path(__file__).resolve().parents[1]
OBS = ["SL", "OH", "H2O2", "KI"]
OBS_COLS = [f"Y_{obs}" for obs in OBS]
CONTRIB_COLS = {
    "SL": "SL_contribution_proxy",
    "OH": "OH_contribution_proxy",
    "H2O2": "H2O2_contribution_proxy",
    "KI": "KI_contribution_proxy",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--virtual-world-dir", default="data/virtual_worlds/population_prior_v1_2k")
    parser.add_argument("--outdir", default="results/ablations/free_states")
    parser.add_argument("--figdir", default="figures/draft")
    parser.add_argument("--components", type=int, default=5)
    parser.add_argument("--seeds", type=int, default=32)
    parser.add_argument("--base-seed", type=int, default=20260512)
    args = parser.parse_args()

    virtual_dir = ROOT / args.virtual_world_dir
    outdir = ROOT / args.outdir
    figdir = ROOT / args.figdir
    outdir.mkdir(parents=True, exist_ok=True)
    figdir.mkdir(parents=True, exist_ok=True)

    macro = pd.read_csv(virtual_dir / "macro_observables.csv")
    states = pd.read_csv(virtual_dir / "latent_state_decomposition.csv")

    y_scaled = prepare_observable_matrix(macro)
    physical = build_physical_state_targets(macro, states)

    seed_metrics, component_rows, labels_by_seed = run_free_nmf(
        y_scaled=y_scaled,
        physical_profiles=physical["profiles"],
        physical_state_weights=physical["state_weights"],
        physical_dominant_labels=physical["dominant_label_codes"],
        components=args.components,
        seeds=args.seeds,
        base_seed=args.base_seed,
    )
    stability = pairwise_stability(labels_by_seed)
    summary = summarize(seed_metrics, stability)

    seed_metrics.to_csv(outdir / "seed_metrics.csv", index=False)
    component_rows.to_csv(outdir / "component_state_alignment.csv", index=False)
    stability.to_csv(outdir / "stability_metrics.csv", index=False)
    pd.DataFrame([summary]).to_csv(outdir / "summary_metrics.csv", index=False)
    physical["profiles"].to_csv(outdir / "physics_state_observable_profiles.csv", index=False)
    physical["state_weights"].to_csv(outdir / "physics_state_activity_weights.csv", index=False)
    write_summary(outdir / "summary.md", summary, seed_metrics, stability)
    plot_diagnostic(seed_metrics, stability, component_rows, figdir / "free_states_ablation_v1.png", figdir / "free_states_ablation_v1.pdf")

    print(f"Wrote {outdir / 'summary.md'}")
    print(f"Wrote {figdir / 'free_states_ablation_v1.png'}")


def prepare_observable_matrix(macro: pd.DataFrame) -> np.ndarray:
    values = macro[OBS_COLS].to_numpy(dtype=float)
    floors = np.nanpercentile(values[values > 0.0], 1) if np.any(values > 0.0) else 1.0e-300
    log_values = np.log10(np.clip(values, floors * 0.1, None))
    col_min = np.nanmin(log_values, axis=0, keepdims=True)
    col_max = np.nanmax(log_values, axis=0, keepdims=True)
    return (log_values - col_min) / np.clip(col_max - col_min, 1.0e-12, None)


def build_physical_state_targets(macro: pd.DataFrame, states: pd.DataFrame) -> dict[str, object]:
    states = states.copy()
    state_order = sorted(states["state"].unique())

    profile_rows = []
    for state, group in states.groupby("state"):
        totals = np.array([group[CONTRIB_COLS[obs]].sum() for obs in OBS], dtype=float)
        profile = totals / np.clip(totals.sum(), 1.0e-300, None)
        profile_rows.append({"state": state, **{obs: float(value) for obs, value in zip(OBS, profile, strict=True)}})
    profiles = pd.DataFrame(profile_rows).set_index("state").reindex(state_order).reset_index()

    work = states[["world_id", "state", *CONTRIB_COLS.values()]].copy()
    work["total_observable_contribution"] = work[list(CONTRIB_COLS.values())].sum(axis=1)
    pivot = (
        work.pivot_table(index="world_id", columns="state", values="total_observable_contribution", aggfunc="sum", fill_value=0.0)
        .reindex(macro["world_id"])
        .reindex(columns=state_order, fill_value=0.0)
    )
    weights = pivot.div(np.clip(pivot.sum(axis=1), 1.0e-300, None), axis=0).fillna(0.0)
    weights.insert(0, "world_id", macro["world_id"].to_numpy())
    dominant_labels = weights[state_order].idxmax(axis=1)
    state_to_code = {state: code for code, state in enumerate(state_order)}
    dominant_label_codes = dominant_labels.map(state_to_code).to_numpy(dtype=int)
    return {
        "state_order": state_order,
        "profiles": profiles,
        "state_weights": weights,
        "dominant_label_codes": dominant_label_codes,
    }


def run_free_nmf(
    y_scaled: np.ndarray,
    physical_profiles: pd.DataFrame,
    physical_state_weights: pd.DataFrame,
    physical_dominant_labels: np.ndarray,
    components: int,
    seeds: int,
    base_seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[int, np.ndarray]]:
    physics_states = physical_profiles["state"].tolist()
    physics_h = physical_profiles[OBS].to_numpy(dtype=float)
    physics_weights = physical_state_weights[physics_states].to_numpy(dtype=float)

    metrics = []
    components_out = []
    labels_by_seed: dict[int, np.ndarray] = {}
    for idx in range(seeds):
        seed = base_seed + idx
        model = NMF(
            n_components=components,
            init="random",
            random_state=seed,
            max_iter=4000,
            solver="cd",
            beta_loss="frobenius",
        )
        w = model.fit_transform(y_scaled + 1.0e-9)
        h = model.components_
        recon = w @ h
        recon_rmse = float(np.sqrt(np.mean((recon - y_scaled) ** 2)))

        h_norm = normalize_rows(h)
        w_norm = normalize_rows(w)
        similarity = cosine_similarity(h_norm, physics_h)
        row_ind, col_ind = linear_sum_assignment(-similarity)
        matched_similarity = similarity[row_ind, col_ind]
        matched_weights = np.zeros_like(physics_weights)
        for component_idx, state_idx in zip(row_ind, col_ind, strict=True):
            matched_weights[:, state_idx] = w_norm[:, component_idx]
            components_out.append(
                {
                    "seed": seed,
                    "component": int(component_idx),
                    "matched_physics_state": physics_states[state_idx],
                    "cosine_to_matched_state": float(similarity[component_idx, state_idx]),
                    **{f"profile_{obs}": float(h_norm[component_idx, obs_idx]) for obs_idx, obs in enumerate(OBS)},
                }
            )

        free_labels = np.argmax(w_norm, axis=1)
        labels_by_seed[seed] = free_labels
        metrics.append(
            {
                "seed": seed,
                "reconstruction_rmse_scaled_log_observables": recon_rmse,
                "mean_component_to_physics_cosine": float(np.mean(matched_similarity)),
                "min_component_to_physics_cosine": float(np.min(matched_similarity)),
                "physics_state_coverage_cosine_ge_0p85": int(np.sum(np.max(similarity, axis=0) >= 0.85)),
                "state_weight_mae_after_matching": float(np.mean(np.abs(matched_weights - physics_weights))),
                "ari_vs_physics_dominant_state": float(adjusted_rand_score(physical_dominant_labels, free_labels)),
                "nmi_vs_physics_dominant_state": float(normalized_mutual_info_score(physical_dominant_labels, free_labels)),
                "nmf_iterations": int(model.n_iter_),
            }
        )
    return pd.DataFrame(metrics), pd.DataFrame(components_out), labels_by_seed


def normalize_rows(values: np.ndarray) -> np.ndarray:
    return values / np.clip(values.sum(axis=1, keepdims=True), 1.0e-300, None)


def pairwise_stability(labels_by_seed: dict[int, np.ndarray]) -> pd.DataFrame:
    rows = []
    for seed_a, seed_b in combinations(sorted(labels_by_seed), 2):
        labels_a = labels_by_seed[seed_a]
        labels_b = labels_by_seed[seed_b]
        rows.append(
            {
                "seed_a": seed_a,
                "seed_b": seed_b,
                "pairwise_free_label_ari": float(adjusted_rand_score(labels_a, labels_b)),
                "pairwise_free_label_nmi": float(normalized_mutual_info_score(labels_a, labels_b)),
            }
        )
    return pd.DataFrame(rows)


def summarize(seed_metrics: pd.DataFrame, stability: pd.DataFrame) -> dict[str, float]:
    return {
        "median_reconstruction_rmse_scaled_log_observables": float(seed_metrics["reconstruction_rmse_scaled_log_observables"].median()),
        "median_mean_component_to_physics_cosine": float(seed_metrics["mean_component_to_physics_cosine"].median()),
        "median_min_component_to_physics_cosine": float(seed_metrics["min_component_to_physics_cosine"].median()),
        "median_physics_state_coverage_cosine_ge_0p85": float(seed_metrics["physics_state_coverage_cosine_ge_0p85"].median()),
        "median_state_weight_mae_after_matching": float(seed_metrics["state_weight_mae_after_matching"].median()),
        "median_ari_vs_physics_dominant_state": float(seed_metrics["ari_vs_physics_dominant_state"].median()),
        "median_nmi_vs_physics_dominant_state": float(seed_metrics["nmi_vs_physics_dominant_state"].median()),
        "median_pairwise_free_label_ari": float(stability["pairwise_free_label_ari"].median()),
        "median_pairwise_free_label_nmi": float(stability["pairwise_free_label_nmi"].median()),
    }


def write_summary(path: Path, summary: dict[str, float], seed_metrics: pd.DataFrame, stability: pd.DataFrame) -> None:
    lines = [
        "# Freely Learned States Ablation",
        "",
        "This diagnostic fits a five-component unconstrained NMF factorization to the four macroscopic observable targets only. It is an identifiability check, not a replacement for the physics-defined state prior.",
        "",
        "## Summary Metrics",
        "",
        pd.DataFrame([summary]).to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "- Low reconstruction error means the free components can reproduce macroscopic observables.",
        "- Component-to-physics alignment and matched state-weight MAE test whether those components recover the physics-defined latent state decomposition.",
        "- Pairwise label ARI/NMI across random seeds tests whether free component labels are stable without a physics prior.",
        "- The manuscript should use this as an interpretability diagnostic: free latent components are not direct evidence of mechanistic bubble states unless they align with single-bubble physics.",
        "",
        "## Seed-Level Metrics",
        "",
        seed_metrics.to_markdown(index=False),
        "",
        "## Pairwise Free-Label Stability",
        "",
        stability.describe().to_markdown(),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def plot_diagnostic(
    seed_metrics: pd.DataFrame,
    stability: pd.DataFrame,
    component_rows: pd.DataFrame,
    path_png: Path,
    path_pdf: Path,
) -> None:
    path_png.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(12.8, 3.8), constrained_layout=True)

    bars = {
        "recon RMSE": seed_metrics["reconstruction_rmse_scaled_log_observables"].median(),
        "state MAE": seed_metrics["state_weight_mae_after_matching"].median(),
        "ARI vs phys": seed_metrics["ari_vs_physics_dominant_state"].median(),
        "seed ARI": stability["pairwise_free_label_ari"].median(),
    }
    axes[0].bar(range(len(bars)), list(bars.values()), color=["#4C78A8", "#F58518", "#54A24B", "#B279A2"])
    axes[0].set_xticks(range(len(bars)), list(bars.keys()), rotation=30, ha="right")
    axes[0].set_title("Free-state diagnostic")
    axes[0].grid(True, axis="y", alpha=0.25)

    axes[1].hist(seed_metrics["mean_component_to_physics_cosine"], bins=12, color="#4C78A8", alpha=0.85)
    axes[1].set_xlabel("mean component-physics cosine")
    axes[1].set_ylabel("seed count")
    axes[1].set_title("Physics-profile alignment")
    axes[1].grid(True, alpha=0.25)

    if component_rows.empty:
        axes[2].text(0.5, 0.5, "no components", ha="center", va="center")
        axes[2].set_axis_off()
    else:
        counts = component_rows["matched_physics_state"].value_counts().sort_index()
        axes[2].bar(counts.index, counts.values, color="#72B7B2")
        axes[2].set_title("Matched state frequency")
        axes[2].tick_params(axis="x", rotation=30)
        axes[2].grid(True, axis="y", alpha=0.25)

    fig.savefig(path_png, dpi=220)
    fig.savefig(path_pdf)
    plt.close(fig)


if __name__ == "__main__":
    main()

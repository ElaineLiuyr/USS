"""Run a minimal virtual population-prior world smoke test."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.acoustics.fields import apply_mean_field_attenuation, build_acoustic_points
from src.constraints.energy import apply_energy_budget
from src.constraints.threshold import CavitationThresholdParams, apply_cavitation_threshold
from src.constraints.threshold import cavitation_threshold_pressure, threshold_gate
from src.chemistry.dimensionless_proxies import (
    PROXY_NORMALIZATION_VERSION,
    DimensionlessProxyConfig,
    append_dimensionless_proxies,
    normalization_metadata,
)
from src.inference.surrogate_predict import (
    FailureRiskModel,
    ResidualCorrectedSingleBubbleSurrogate,
    SingleBubbleSurrogate,
)
from src.models.state_prior import append_state_priors
from src.models.mechanical_state_prior import (
    MECHANICAL_STATE_FEATURES,
    MECHANICAL_STATE_NAMES,
    MechanicalStatePriorParams,
    append_mechanical_state_priors,
)
from src.observables.heads import STATE_SUFFIXES, integrate_observable_heads
from src.observables.state_free_targets import (
    StateFreeTargetConfig,
    integrate_state_free_targets,
    state_free_radius_contributions,
    target_provenance,
)
from src.population.priors import (
    build_population_table,
    build_fixed_distribution_population_table,
    density_proxy_by_point,
    fixed_density_proxy_by_point,
    radius_grid,
    sample_prior_worlds,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/population_prior_smoke.yaml")
    args = parser.parse_args()

    cfg = _load_yaml(ROOT / args.config)
    rng = np.random.default_rng(int(cfg["run"]["seed"]))
    surrogate_cfg = cfg["surrogate"]
    surrogate_path = surrogate_cfg["balanced_checkpoint"]
    if surrogate_cfg.get("use_checkpoint") == "chemical":
        surrogate_path = surrogate_cfg["chemical_checkpoint"]
    if bool(surrogate_cfg.get("apply_residual_correction", False)):
        surrogate = ResidualCorrectedSingleBubbleSurrogate(
            ROOT / surrogate_path,
            ROOT / surrogate_cfg["residual_correction_model"],
            targets=tuple(surrogate_cfg.get("residual_targets", ())),
        )
    else:
        surrogate = SingleBubbleSurrogate(ROOT / surrogate_path)
    risk_model = FailureRiskModel(ROOT / surrogate_cfg["failure_risk_checkpoint"])

    outdir = ROOT / cfg["outputs"]["outdir"]
    results_dir = ROOT / cfg["outputs"]["results_dir"]
    figure_path = ROOT / cfg["outputs"]["figure"]
    outdir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)
    figure_path.parent.mkdir(parents=True, exist_ok=True)

    radii_m, dR_m = radius_grid(
        int(cfg["radius_grid"]["count"]),
        float(cfg["radius_grid"]["min_m"]),
        float(cfg["radius_grid"]["max_m"]),
    )

    macro_rows = []
    state_rows = []
    radius_state_rows = []
    radius_state_observable_rows = []
    condition_id = 0
    world_global_id = 0
    radius_state_edges = _radius_state_edges(cfg)
    state_prior_mode = str(cfg.get("state_prior", {}).get("mode", "legacy_chemistry_coupled"))
    observable_target_mode = str(cfg.get("observable_targets", {}).get("mode", "legacy_state_gated"))
    if (state_prior_mode, observable_target_mode) not in {
        ("legacy_chemistry_coupled", "legacy_state_gated"),
        ("mechanical_only", "state_free_dimensionless"),
    }:
        raise ValueError(
            "Supported state/target mode pairs are legacy_chemistry_coupled + "
            "legacy_state_gated or mechanical_only + state_free_dimensionless; "
            f"got {(state_prior_mode, observable_target_mode)!r}"
        )
    mechanical_params = MechanicalStatePriorParams(
        **dict(cfg.get("state_prior", {}).get("params", {}))
    )
    proxy_cfg = DimensionlessProxyConfig(
        **dict(cfg.get("observable_targets", {}).get("proxy_normalization", {}))
    )
    state_free_cfg = _state_free_target_config(cfg)
    ablation_cfg = cfg.get("ablation", {})
    disable_shielding = bool(ablation_cfg.get("disable_shielding", False))
    fixed_distribution = bool(ablation_cfg.get("fixed_distribution", False))
    disable_energy_budget = bool(ablation_cfg.get("disable_energy_budget", False))
    disable_threshold = bool(ablation_cfg.get("disable_threshold", False))
    fixed_median_m = float(ablation_cfg.get("fixed_radius_median_m", 2.5e-6))
    fixed_sigma = float(ablation_cfg.get("fixed_radius_sigma", 1.0))
    expected_worlds = (
        len(cfg["conditions"]["reactor_types"])
        * len(cfg["conditions"]["frequencies_Hz"])
        * len(cfg["conditions"]["pressures_Pa"])
        * int(cfg["worlds"]["count_per_condition"])
    )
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
                for world in worlds:
                    world_global_id += 1
                    pa_nominal = float(world.eta_ac) * float(pressure_Pa) * points["pressure_shape"].to_numpy(dtype=float)
                    if fixed_distribution:
                        density_proxy = fixed_density_proxy_by_point(points)
                    else:
                        density_proxy = density_proxy_by_point(points, radii_m, dR_m, float(frequency_Hz), pa_nominal, world)
                    if disable_shielding:
                        pa_eff = pa_nominal
                    else:
                        pa_eff = apply_mean_field_attenuation(
                            points,
                            float(world.eta_ac) * float(pressure_Pa),
                            world.attenuation_strength,
                            density_proxy,
                        )
                    if fixed_distribution:
                        population = build_fixed_distribution_population_table(
                            points,
                            radii_m,
                            dR_m,
                            pa_eff,
                            world,
                            median_m=fixed_median_m,
                            sigma=fixed_sigma,
                        )
                    else:
                        population = build_population_table(points, radii_m, dR_m, float(frequency_Hz), pa_eff, world)
                    query = _query_frame(population, frequency_Hz, cfg["conditions"])
                    q_pred = surrogate.predict(query)
                    risk = risk_model.predict_probability(query)
                    combined = pd.concat([population.reset_index(drop=True), query.reset_index(drop=True), q_pred], axis=1)
                    combined["failure_risk"] = risk
                    energy_cfg = cfg.get("energy_budget", {})
                    energy_metrics = apply_energy_budget(
                        combined,
                        enabled=bool(energy_cfg.get("enabled", False)),
                        drive_pressure_Pa=float(pressure_Pa),
                        eta_ac=float(world.eta_ac),
                        reactor_radius_m=float(cfg["space"].get("radius_m", 0.025)),
                        reactor_volume_m3=float(
                            np.pi
                            * float(cfg["space"].get("radius_m", 0.025)) ** 2
                            * float(cfg["space"].get("height_m", 0.08))
                        ),
                        available_fraction=float(energy_cfg.get("available_fraction", 0.02)),
                        duration_s=float(energy_cfg.get("duration_s", 1.0)),
                        rho_kg_m3=float(energy_cfg.get("rho_kg_m3", 997.0)),
                        sound_speed_m_s=float(energy_cfg.get("sound_speed_m_s", 1480.0)),
                        transducer_area_m2=(
                            float(energy_cfg["transducer_area_m2"])
                            if "transducer_area_m2" in energy_cfg
                            else None
                        ),
                        disable_energy_budget=disable_energy_budget,
                    )
                    threshold_cfg = cfg.get("cavitation_threshold", {})
                    threshold_params = CavitationThresholdParams(
                        base_pressure_Pa=float(threshold_cfg.get("base_pressure_Pa", 150_000.0)),
                        mismatch_weight=float(threshold_cfg.get("mismatch_weight", 0.35)),
                        gate_width_Pa=float(threshold_cfg.get("gate_width_Pa", 45_000.0)),
                        min_strong_gate=float(threshold_cfg.get("min_strong_gate", 0.02)),
                        gamma=float(threshold_cfg.get("gamma", 1.4)),
                        ambient_pressure_Pa=float(threshold_cfg.get("ambient_pressure_Pa", 101_325.0)),
                        rho_kg_m3=float(threshold_cfg.get("rho_kg_m3", 997.0)),
                    )
                    if observable_target_mode == "state_free_dimensionless":
                        # The runtime contract in integrate_state_free_targets
                        # rejects every pi_* column.  Targets are therefore
                        # frozen before the independent state annotation exists.
                        combined = append_dimensionless_proxies(
                            combined,
                            analyzed_cycles=float(
                                cfg.get("observable_targets", {}).get("analyzed_cycles", 3.0)
                            ),
                            config=proxy_cfg,
                        )
                        observables, component_table = integrate_state_free_targets(
                            combined,
                            config=state_free_cfg,
                        )
                        combined = append_mechanical_state_priors(
                            component_table,
                            params=mechanical_params,
                        )
                        threshold_metrics = _state_independent_threshold_diagnostics(
                            combined,
                            enabled=bool(threshold_cfg.get("enabled", False)),
                            disable_threshold=disable_threshold,
                            params=threshold_params,
                        )
                        state_decomp = _state_population_decomposition(
                            combined,
                            MECHANICAL_STATE_NAMES,
                            prefix="pi_mech",
                        )
                        radius_state_decomp = _radius_state_decomposition(
                            combined,
                            radius_state_edges,
                            state_names=MECHANICAL_STATE_NAMES,
                            state_prefix="pi_mech",
                        )
                        radius_state_observable_decomp = state_free_radius_contributions(
                            component_table,
                            radius_state_edges,
                        )
                    else:
                        combined = append_state_priors(combined)
                        threshold_metrics = apply_cavitation_threshold(
                            combined,
                            enabled=bool(threshold_cfg.get("enabled", False)),
                            disable_threshold=disable_threshold,
                            params=threshold_params,
                        )
                        observables, state_decomp, component_table = integrate_observable_heads(combined)
                        radius_state_decomp = _radius_state_decomposition(combined, radius_state_edges)
                        radius_state_observable_decomp = _radius_state_observable_decomposition(
                            component_table,
                            radius_state_edges,
                        )

                    macro_rows.append(
                        {
                            "condition_id": condition_id,
                            "world_id": world_global_id,
                            "reactor_type": reactor_type,
                            "frequency_Hz": float(frequency_Hz),
                            "pressure_Pa": float(pressure_Pa),
                            "nuclei_mode": world.nuclei_mode,
                            "number_density_m3": world.number_density_m3,
                            "eta_ac": world.eta_ac,
                            "attenuation_strength": world.attenuation_strength,
                            "spatial_focus": world.spatial_focus,
                            "fragmentation_strength": world.fragmentation_strength,
                            "Pa_eff_mean": float(np.average(pa_eff, weights=points["space_weight"])),
                            "Pa_eff_max": float(pa_eff.max()),
                            "disable_shielding": disable_shielding,
                            "fixed_distribution": fixed_distribution,
                            "disable_energy_budget": disable_energy_budget,
                            "disable_threshold": disable_threshold,
                            "residual_correction_applied": bool(surrogate_cfg.get("apply_residual_correction", False)),
                            "state_prior_mode": state_prior_mode,
                            "observable_target_path": observable_target_mode,
                            "observable_targets_use_state_probabilities": False
                            if observable_target_mode == "state_free_dimensionless"
                            else True,
                            "proxy_normalization_version": PROXY_NORMALIZATION_VERSION
                            if observable_target_mode == "state_free_dimensionless"
                            else "legacy_raw_phi",
                            "population_reference_m3": state_free_cfg.population_reference_m3
                            if observable_target_mode == "state_free_dimensionless"
                            else np.nan,
                            **_residual_correction_metrics(combined),
                            **energy_metrics,
                            **threshold_metrics,
                            **observables,
                        }
                    )
                    for _, row in state_decomp.iterrows():
                        state_rows.append(
                            {
                                "condition_id": condition_id,
                                "world_id": world_global_id,
                                "reactor_type": reactor_type,
                                "frequency_Hz": float(frequency_Hz),
                                "pressure_Pa": float(pressure_Pa),
                                "nuclei_mode": world.nuclei_mode,
                                "state_prior_mode": state_prior_mode,
                                **row.to_dict(),
                            }
                        )
                    for _, row in radius_state_decomp.iterrows():
                        radius_state_rows.append(
                            {
                                "condition_id": condition_id,
                                "world_id": world_global_id,
                                "reactor_type": reactor_type,
                                "frequency_Hz": float(frequency_Hz),
                                "pressure_Pa": float(pressure_Pa),
                                "nuclei_mode": world.nuclei_mode,
                                "state_prior_mode": state_prior_mode,
                                **row.to_dict(),
                            }
                        )
                    for _, row in radius_state_observable_decomp.iterrows():
                        radius_state_observable_rows.append(
                            {
                                "condition_id": condition_id,
                                "world_id": world_global_id,
                                "reactor_type": reactor_type,
                                "frequency_Hz": float(frequency_Hz),
                                "pressure_Pa": float(pressure_Pa),
                                "nuclei_mode": world.nuclei_mode,
                                "observable_target_path": observable_target_mode,
                                "observable_targets_use_state_probabilities": (
                                    observable_target_mode != "state_free_dimensionless"
                                ),
                                **row.to_dict(),
                            }
                        )
                    if world_global_id == 1 or world_global_id % 100 == 0 or world_global_id == expected_worlds:
                        print(f"completed {world_global_id}/{expected_worlds} virtual worlds")
                condition_id += 1

    macro = pd.DataFrame(macro_rows)
    states = pd.DataFrame(state_rows)
    radius_states = pd.DataFrame(radius_state_rows)
    radius_state_observables = pd.DataFrame(radius_state_observable_rows)
    macro.to_csv(outdir / "macro_observables.csv", index=False)
    states.to_csv(outdir / "latent_state_decomposition.csv", index=False)
    radius_states.to_csv(outdir / "radius_state_decomposition.csv", index=False)
    radius_observable_filename = (
        "radius_observable_decomposition.csv"
        if observable_target_mode == "state_free_dimensionless"
        else "radius_state_observable_decomposition.csv"
    )
    radius_state_observables.to_csv(outdir / radius_observable_filename, index=False)
    generation_metadata = {
        "state_prior_mode": state_prior_mode,
        "state_feature_columns": list(MECHANICAL_STATE_FEATURES)
        if state_prior_mode == "mechanical_only"
        else "legacy",
        **(
            dict(target_provenance(state_free_cfg))
            if observable_target_mode == "state_free_dimensionless"
            else {
                "target_path": "legacy_state_gated_raw_proxies",
                "uses_state_probabilities": True,
            }
        ),
        "proxy_normalization_version": PROXY_NORMALIZATION_VERSION
        if observable_target_mode == "state_free_dimensionless"
        else "legacy_raw_phi",
        "proxy_normalization": normalization_metadata(proxy_cfg)
        if observable_target_mode == "state_free_dimensionless"
        else None,
    }
    (outdir / "generation_metadata.yaml").write_text(
        yaml.safe_dump(generation_metadata, sort_keys=False),
        encoding="utf-8",
    )
    summary = _summary(macro)
    summary.to_csv(results_dir / "summary.csv", index=False)
    _plot_smoke(macro, figure_path)
    print(f"Wrote {outdir / 'macro_observables.csv'}")
    print(f"Wrote {outdir / 'latent_state_decomposition.csv'}")
    print(f"Wrote {outdir / 'radius_state_decomposition.csv'}")
    print(f"Wrote {outdir / radius_observable_filename}")
    print(f"Wrote {results_dir / 'summary.csv'}")
    print(f"Wrote {figure_path}")
    print(summary.to_string(index=False))


def _query_frame(population: pd.DataFrame, frequency_Hz: float, condition_cfg: dict) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "frequency_Hz": float(frequency_Hz),
            "pressure_amplitude_Pa": population["pressure_eff_Pa"].to_numpy(dtype=float),
            "R0_m": population["R0_m"].to_numpy(dtype=float),
            "temperature_K": float(condition_cfg["temperature_K"]),
            "viscosity_Pa_s": float(condition_cfg["viscosity_Pa_s"]),
            "surface_tension_N_m": float(condition_cfg["surface_tension_N_m"]),
            "gas_saturation": float(condition_cfg["gas_saturation"]),
        }
    )


def _state_free_target_config(cfg: dict) -> StateFreeTargetConfig:
    target_cfg = dict(cfg.get("observable_targets", {}))
    weights = dict(target_cfg.get("weights", {}))
    columns = dict(target_cfg.get("columns", {}))
    return StateFreeTargetConfig(
        sl_field=str(columns.get("sl", "Z_SL_low")),
        oh_field=str(columns.get("oh", "Z_OH_low")),
        h2o2_bubble_field=str(columns.get("h2o2_bubble", "Z_H2O2_bubble_low")),
        h2o2_recomb_field=str(columns.get("h2o2_recomb", "Z_H2O2_recomb_low")),
        hot_loss_field=str(columns.get("hot_loss", "Z_hot_loss_low")),
        sl_weight=float(weights.get("sl", 1.0)),
        oh_weight=float(weights.get("oh", 1.0)),
        h2o2_bubble_weight=float(weights.get("h2o2_bubble", 1.0)),
        h2o2_recomb_weight=float(weights.get("h2o2_recomb", 1.0)),
        h2o2_hot_loss_weight=float(weights.get("h2o2_hot_loss", 0.25)),
        ki_oh_weight=float(weights.get("ki_oh", 1.0)),
        ki_h2o2_weight=float(weights.get("ki_h2o2", 1.0)),
        ki_hot_loss_weight=float(weights.get("ki_hot_loss", 0.35)),
        failure_risk_damping_weight=float(weights.get("failure_risk_damping", 0.5)),
        population_reference_m3=float(target_cfg.get("population_reference_m3", 1.0e12)),
    )


def _state_population_decomposition(
    table: pd.DataFrame,
    state_names: tuple[str, ...] | list[str],
    *,
    prefix: str,
) -> pd.DataFrame:
    """Population-only state annotation, with no observable allocation."""

    weight = (
        _column_array(table, "n_density_m3_m")
        * _column_array(table, "dR_m")
        * _column_array(table, "space_weight")
    )
    risk = np.clip(_column_array(table, "failure_risk"), 0.0, 1.0)
    weight = weight * (1.0 - 0.5 * risk)
    total = float(weight.sum())
    rows = []
    for state_name in state_names:
        contribution = float(np.sum(weight * _column_array(table, f"{prefix}_{state_name}")))
        rows.append(
            {
                "state": state_name,
                "population_contribution": contribution,
                "population_fraction": contribution / total if total > 0.0 else 0.0,
                "observable_contributions_defined": False,
            }
        )
    return pd.DataFrame(rows)


def _state_independent_threshold_diagnostics(
    table: pd.DataFrame,
    *,
    enabled: bool,
    disable_threshold: bool,
    params: CavitationThresholdParams,
) -> dict[str, float | bool]:
    """Evaluate threshold coverage without modifying states or target fields."""

    pressure = _column_array(table, "pressure_eff_Pa")
    radius = _column_array(table, "R0_m")
    frequency = _column_array(table, "frequency_Hz")
    threshold = cavitation_threshold_pressure(radius, frequency, params)
    gate = threshold_gate(pressure, threshold, params)
    weight = (
        _column_array(table, "n_density_m3_m")
        * _column_array(table, "dR_m")
        * _column_array(table, "space_weight")
    )
    risk = np.clip(_column_array(table, "failure_risk"), 0.0, 1.0)
    weight = weight * (1.0 - 0.5 * risk)
    total = max(float(weight.sum()), 1.0e-300)
    ratio = pressure / np.maximum(threshold, 1.0e-300)
    table["cavitation_threshold_Pa"] = threshold
    table["cavitation_threshold_ratio"] = ratio
    table["cavitation_threshold_gate"] = gate
    table["cavitation_threshold_applied_gate"] = 1.0
    table["cavitation_threshold_active"] = pressure < threshold
    return {
        "cavitation_threshold_enabled": bool(enabled),
        "cavitation_threshold_applied": False,
        "cavitation_threshold_state_independent_diagnostic": True,
        "cavitation_threshold_disabled_by_ablation": bool(disable_threshold),
        "cavitation_threshold_below_fraction_weighted": float(
            np.sum(weight * (pressure < threshold)) / total
        ),
        "cavitation_threshold_gate_weighted_mean": float(np.sum(weight * gate) / total),
        "cavitation_threshold_applied_gate_weighted_mean": 1.0,
        "cavitation_threshold_pressure_weighted_mean_Pa": float(
            np.sum(weight * threshold) / total
        ),
        "cavitation_threshold_ratio_weighted_median": _weighted_median(ratio, weight),
    }


def _weighted_median(values: np.ndarray, weights: np.ndarray) -> float:
    valid = np.isfinite(values) & np.isfinite(weights) & (weights > 0.0)
    if not np.any(valid):
        return 0.0
    selected_values = np.asarray(values, dtype=float)[valid]
    selected_weights = np.asarray(weights, dtype=float)[valid]
    order = np.argsort(selected_values)
    selected_values = selected_values[order]
    cumulative = np.cumsum(selected_weights[order])
    return float(selected_values[np.searchsorted(cumulative, 0.5 * cumulative[-1], side="left")])


def _summary(macro: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for reactor_type, group in macro.groupby("reactor_type"):
        row = {"reactor_type": reactor_type, "worlds": int(len(group))}
        for col in [
            "Y_SL",
            "Y_OH",
            "Y_H2O2",
            "Y_KI",
            "failure_risk_weighted_mean",
            "Pa_eff_max",
            "energy_budget_ratio_uncapped",
            "energy_budget_scale",
            "cavitation_threshold_below_fraction_weighted",
            "cavitation_threshold_gate_weighted_mean",
            "cavitation_threshold_strong_suppressed_fraction",
            "Delta_log10_OH_residual_pred_mean",
            "Delta_log10_H2O2_residual_pred_mean",
        ]:
            if col not in group:
                continue
            row[f"{col}_min"] = float(group[col].min())
            row[f"{col}_median"] = float(group[col].median())
            row[f"{col}_max"] = float(group[col].max())
        rows.append(row)
    return pd.DataFrame(rows)


def _residual_correction_metrics(table: pd.DataFrame) -> dict[str, float]:
    rows: dict[str, float] = {}
    weight = (
        table["n_density_m3_m"].to_numpy(dtype=float)
        * table["dR_m"].to_numpy(dtype=float)
        * table["space_weight"].to_numpy(dtype=float)
    )
    total = float(np.sum(weight))
    if total <= 0.0:
        total = 1.0
    for column in ["Delta_log10_OH_residual_pred", "Delta_log10_H2O2_residual_pred"]:
        if column in table:
            values = table[column].to_numpy(dtype=float)
            rows[f"{column}_mean"] = float(np.sum(weight * values) / total)
            rows[f"{column}_median"] = float(np.median(values))
    return rows


def _radius_state_edges(cfg: dict) -> np.ndarray:
    bin_cfg = cfg.get("radius_state_bins", {})
    count = int(bin_cfg.get("count", 12))
    min_m = float(bin_cfg.get("min_m", cfg["radius_grid"]["min_m"]))
    max_m = float(bin_cfg.get("max_m", cfg["radius_grid"]["max_m"]))
    return np.geomspace(min_m, max_m, count + 1)


def _radius_state_decomposition(
    table: pd.DataFrame,
    edges_m: np.ndarray,
    *,
    state_names: tuple[str, ...] | list[str] | None = None,
    state_prefix: str = "pi_phys",
) -> pd.DataFrame:
    work = table.copy()
    weight = work["n_density_m3_m"] * work["dR_m"] * work["space_weight"]
    risk_damping = 1.0 - 0.5 * np.clip(work.get("failure_risk", 0.0), 0.0, 1.0)
    weight = weight * risk_damping
    total = float(weight.sum())
    state_names = list(state_names) if state_names is not None else [
        "s0_low_activity",
        "s1_interfacial_ros",
        "s2_radical_producing",
        "s3_sl_active",
        "s4_over_hot_consuming",
    ]
    state_cols = [f"{state_prefix}_{name}" for name in state_names]
    radii = _column_array(work, "R0_m")
    bin_ids = np.digitize(radii, edges_m, right=False) - 1
    bin_ids = np.clip(bin_ids, 0, len(edges_m) - 2)
    rows = []
    for bin_id in range(len(edges_m) - 1):
        mask = bin_ids == bin_id
        bin_weight = weight[mask]
        bin_total = float(bin_weight.sum())
        for state_name, state_col in zip(state_names, state_cols):
            contribution = float((bin_weight * work.loc[mask, state_col]).sum()) if mask.any() else 0.0
            rows.append(
                {
                    "radius_bin": int(bin_id),
                    "radius_min_m": float(edges_m[bin_id]),
                    "radius_max_m": float(edges_m[bin_id + 1]),
                    "radius_center_m": float(np.sqrt(edges_m[bin_id] * edges_m[bin_id + 1])),
                    "state": state_name,
                    "population_contribution": contribution,
                    "population_fraction": contribution / total if total > 0.0 else 0.0,
                    "within_bin_fraction": contribution / bin_total if bin_total > 0.0 else 0.0,
                    "bin_population_fraction": bin_total / total if total > 0.0 else 0.0,
                }
            )
    return pd.DataFrame(rows)


def _radius_state_observable_decomposition(table: pd.DataFrame, edges_m: np.ndarray) -> pd.DataFrame:
    work = table.copy()
    weight = work["n_density_m3_m"] * work["dR_m"] * work["space_weight"]
    risk_damping = 1.0 - 0.5 * np.clip(work.get("failure_risk", 0.0), 0.0, 1.0)
    weight = weight * risk_damping
    population_total = float(weight.sum())
    radii = _column_array(work, "R0_m")
    bin_ids = np.digitize(radii, edges_m, right=False) - 1
    bin_ids = np.clip(bin_ids, 0, len(edges_m) - 2)
    state_names = [
        "s0_low_activity",
        "s1_interfacial_ros",
        "s2_radical_producing",
        "s3_sl_active",
        "s4_over_hot_consuming",
    ]
    observable_prefixes = {
        "Y_SL": "local_SL",
        "Y_OH": "local_OH",
        "Y_H2O2": "local_H2O2",
        "Y_KI": "local_KI",
    }
    observable_totals = {
        observable: float(work[prefix].sum()) for observable, prefix in observable_prefixes.items()
    }
    rows = []
    for bin_id in range(len(edges_m) - 1):
        mask = bin_ids == bin_id
        bin_weight = weight[mask]
        for state_name, state_suffix in zip(state_names, STATE_SUFFIXES):
            state_col = f"pi_phys_{state_name}"
            population_contribution = float((bin_weight * work.loc[mask, state_col]).sum()) if mask.any() else 0.0
            row = {
                "radius_bin": int(bin_id),
                "radius_min_m": float(edges_m[bin_id]),
                "radius_max_m": float(edges_m[bin_id + 1]),
                "radius_center_m": float(np.sqrt(edges_m[bin_id] * edges_m[bin_id + 1])),
                "state": state_name,
                "population_contribution": population_contribution,
                "population_fraction": population_contribution / population_total if population_total > 0.0 else 0.0,
            }
            for observable, prefix in observable_prefixes.items():
                contribution_col = f"{prefix}_{state_suffix}"
                contribution = float(work.loc[mask, contribution_col].sum()) if mask.any() else 0.0
                row[f"{observable}_contribution_proxy"] = contribution
                total = observable_totals[observable]
                row[f"{observable}_fraction_proxy"] = contribution / total if total > 0.0 else 0.0
            rows.append(row)
    return pd.DataFrame(rows)


def _column_array(frame: pd.DataFrame, column: str) -> np.ndarray:
    values = frame[column]
    if isinstance(values, pd.DataFrame):
        values = values.iloc[:, 0]
    return values.to_numpy(dtype=float)


def _plot_smoke(macro: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), constrained_layout=True)
    observables = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]
    for ax, obs in zip(axes.flat, observables):
        for reactor_type, group in macro.groupby("reactor_type"):
            plot_group = group.groupby("frequency_Hz")[obs].median().reset_index()
            ax.plot(plot_group["frequency_Hz"] / 1000.0, np.log10(plot_group[obs] + 1.0e-300), marker="o", label=reactor_type)
        ax.set_xscale("log")
        ax.set_xlabel("frequency (kHz)")
        ax.set_ylabel(f"log10 {obs}")
        ax.grid(True, alpha=0.25)
    axes[0, 0].legend(fontsize=8)
    fig.suptitle("Population-prior smoke test: median virtual observables")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


if __name__ == "__main__":
    main()

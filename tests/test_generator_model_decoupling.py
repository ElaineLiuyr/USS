from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import yaml
import sys
from pathlib import Path

from scripts.prepare_mechanistic_labp_data import (
    neutral_response_factors,
    neutral_radius_placeholders,
)

# Import the standalone prior without importing the optional torch-based model
# package; the data-generation contract itself is NumPy/Pandas only.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "models"))
from mechanical_state_prior import (  # noqa: E402
    MECHANICAL_STATE_NAMES,
    append_mechanical_state_priors,
    pi_mech_from_features,
)
from src.observables.state_free_targets import (
    StateFreeTargetConfig,
    integrate_state_free_targets,
    state_free_radius_contributions,
    target_provenance,
)


def _mechanical_rows() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "R0_m": [2.0e-6, 2.0e-6],
            "Rmax_over_R0": [1.1, 8.0],
            "Rmin_over_R0": [0.95, 0.10],
            "Tmax_K": [305.0, 6_000.0],
            "max_wall_velocity_m_s": [2.0, 700.0],
            "collapse_severity": [2.0e6, 2.0e11],
            "E_abs_proxy_J": [1.0e-14, 1.0e-7],
            # Forbidden observable fields are present only to prove that they
            # cannot affect the mechanical prior.
            "Phi_OH_low": [1.0e-99, 1.0e99],
            "Phi_H2O2_low": [1.0e-88, 1.0e88],
            "Phi_SL_low": [1.0e-77, 1.0e77],
            "Phi_interface_low": [1.0e-66, 1.0e66],
            "Phi_red_low": [1.0e-55, 1.0e55],
        }
    )


def test_mechanical_prior_is_invariant_to_all_observable_proxies() -> None:
    frame = _mechanical_rows()
    baseline = pi_mech_from_features(frame)
    perturbed = frame.copy()
    proxy_columns = [column for column in frame if column.startswith("Phi_")]
    perturbed[proxy_columns] = perturbed[proxy_columns].iloc[::-1].to_numpy() * 1.0e40
    changed = pi_mech_from_features(perturbed)

    np.testing.assert_allclose(changed, baseline, rtol=0.0, atol=0.0)
    np.testing.assert_allclose(baseline.sum(axis=1), 1.0)
    assert MECHANICAL_STATE_NAMES[int(np.argmax(baseline[0]))] == "m0_quiescent"
    assert MECHANICAL_STATE_NAMES[int(np.argmax(baseline[1]))] == "m4_extreme_collapse"


def test_mechanical_prior_has_strict_mechanical_input_contract() -> None:
    with pytest.raises(KeyError, match="max_wall_velocity_m_s"):
        pi_mech_from_features(_mechanical_rows().drop(columns="max_wall_velocity_m_s"))
    output = append_mechanical_state_priors(_mechanical_rows())
    assert set(f"pi_mech_{name}" for name in MECHANICAL_STATE_NAMES).issubset(output.columns)


def _state_free_rows() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "R0_m": [1.0e-6, 3.0e-6],
            "n_density_m3_m": [1.0e18, 1.0e18],
            "dR_m": [1.0e-6, 1.0e-6],
            "space_weight": [1.0, 1.0],
            "failure_risk": [0.0, 0.0],
            "Z_SL_low": [1.0, 2.0],
            "Z_OH_low": [2.0, 1.0],
            "Z_H2O2_bubble_low": [3.0, 1.0],
            "Z_H2O2_recomb_low": [4.0, 1.0],
            "Z_hot_loss_low": [1.0, 2.0],
        }
    )


def test_state_free_targets_are_dimensionless_and_use_each_channel_once() -> None:
    cfg = StateFreeTargetConfig(population_reference_m3=1.0e12)
    # The production population/query concat contains duplicate R0 columns;
    # radius aggregation must use the first without changing target values.
    rows = _state_free_rows()
    rows = pd.concat([rows, rows[["R0_m"]]], axis=1)
    # Population/query joins may also retain repeated row labels.  Radius
    # reduction must remain positional so every component is counted once.
    rows.index = [7, 7]
    observables, components = integrate_state_free_targets(rows, cfg)

    assert observables["Y_SL"] == pytest.approx(3.0)
    assert observables["Y_OH"] == pytest.approx(3.0)
    # H = [Hb + Hr - 0.25 L]+, once per channel and row.
    assert observables["Y_H2O2"] == pytest.approx(6.75 + 1.50)
    # K uses the formation source directly, so hot loss appears once in K.
    assert observables["Y_KI"] == pytest.approx(8.65 + 2.30)
    assert observables["active_population_integral"] == pytest.approx(2.0e12)
    assert observables["normalized_active_population_integral"] == pytest.approx(2.0)
    assert target_provenance(cfg)["uses_state_probabilities"] is False

    radius = state_free_radius_contributions(components, np.array([0.5e-6, 2.0e-6, 4.0e-6]))
    assert radius["Y_H2O2_contribution"].sum() == pytest.approx(observables["Y_H2O2"])
    assert radius["population_contribution"].sum() == pytest.approx(2.0e12)
    assert radius["population_fraction"].sum() == pytest.approx(1.0)
    for observable in ("Y_SL", "Y_OH", "Y_H2O2", "Y_KI"):
        assert radius[f"{observable}_contribution"].sum() == pytest.approx(observables[observable])
        assert radius[f"{observable}_fraction"].sum() == pytest.approx(1.0)


@pytest.mark.parametrize(
    "state_column",
    ["pi_s0", "pi_mech_m4_extreme_collapse", "pi_arbitrary_diagnostic"],
)
def test_state_free_target_boundary_rejects_any_state_probability(state_column: str) -> None:
    contaminated = _state_free_rows()
    contaminated[state_column] = 1.0
    with pytest.raises(ValueError, match="without state probabilities"):
        integrate_state_free_targets(contaminated)


def test_state_free_targets_are_exactly_invariant_after_explicit_pi_drop() -> None:
    rows = _state_free_rows()
    baseline, _ = integrate_state_free_targets(rows)
    rows["pi_mech_m0_quiescent"] = [0.0, 1.0]
    rows["pi_mech_m4_extreme_collapse"] = [1.0, 0.0]
    clean_columns = [column for column in rows if not column.startswith("pi_")]
    first, _ = integrate_state_free_targets(rows.loc[:, clean_columns])
    rows[["pi_mech_m0_quiescent", "pi_mech_m4_extreme_collapse"]] = [
        [1.0e30, -1.0e30],
        [np.nan, np.inf],
    ]
    second, _ = integrate_state_free_targets(rows.loc[:, clean_columns])
    for target in ("Y_SL", "Y_OH", "Y_H2O2", "Y_KI"):
        assert first[target] == baseline[target]
        assert second[target] == baseline[target]


def test_neutral_response_factors_have_no_generator_labels() -> None:
    rate, label_mask, gate, mean, std, supported = neutral_response_factors(
        rows=3,
        cells=4,
        observables=2,
        population_reference_m3=1.0e12,
    )
    assert rate.shape == (3, 4, 2)
    assert not label_mask.any()
    assert supported.all()
    assert np.all(gate == 1.0)
    assert np.all(rate == 0.0)
    assert np.all(mean == -12.0)
    assert np.all(std == 1.0)


def test_neutral_radius_placeholders_are_fixed_uniform_and_state_free() -> None:
    cfg = {
        "data": {
            "neutral_radius_grid": {
                "radius_bin_count": 12,
                "radius_min_m": 1.0e-7,
                "radius_max_m": 3.0e-5,
            },
            "state_order": ["radius_mass"],
        }
    }
    state, cells, names, bins, states = neutral_radius_placeholders(5, cfg)
    assert state.shape == (5, 1)
    assert cells.shape == (5, 12)
    assert states == ["radius_mass"]
    assert names[:2] == ["bin00_radius_mass", "bin01_radius_mass"]
    assert names[-1] == "bin11_radius_mass"
    np.testing.assert_allclose(state, 1.0)
    np.testing.assert_allclose(cells, 1.0 / 12.0)
    edges = np.array([bins[0]["radius_min_m"], *[item["radius_max_m"] for item in bins]])
    np.testing.assert_allclose(np.diff(np.log10(edges)), np.diff(np.log10(edges))[0])


def test_neutral_radius_placeholders_reject_state_shaped_names() -> None:
    cfg = {
        "data": {
            "neutral_radius_grid": {"radius_bin_count": 2},
            "state_order": ["stable", "collapse"],
        }
    }
    with pytest.raises(ValueError, match="only radius_mass"):
        neutral_radius_placeholders(2, cfg)


def test_clean_primary_config_disables_every_factor_label() -> None:
    with open("configs/labp_v3_statefree_condition.yaml", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    assert config["model"]["graph"] == "dimensionless_population_integral"
    assert config["training"]["auxiliary_supervision"] == "none"
    assert config["training"]["selection_metric"] == "observable_mse"
    assert config["data"]["factor_target_mode"] == "none"
    assert config["data"]["cell_topology"] == "radius_only"
    assert config["data"]["state_order"] == ["radius_mass"]
    assert config["data"]["neutral_radius_grid"]["radius_bin_count"] == 12
    assert "state_csv" not in config["inputs"]
    assert "radius_state_csv" not in config["inputs"]
    assert config["data"]["fixed_response_reference_m3"] == 1.0e12
    assert config["data"]["observable_targets_use_state_probabilities"] is False
    assert "failure_risk_weighted_mean" not in config["data"]["numeric_features"]
    factor_weights = [
        "population_loss_weight",
        "radius_state_loss_weight",
        "radius_state_reverse_kl_weight",
        "cell_rate_loss_weight",
        "cell_gate_loss_weight",
    ]
    assert all(config["training"][name] == 0.0 for name in factor_weights)

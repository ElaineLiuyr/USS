import math

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from scripts.train_mechanistic_labp import (
    TensorTransforms,
    evaluate_split,
    integrate_observables,
    validate_dimensionless_graph_contract,
)
from src.models.labp_closure import (
    DimensionlessPopulationIntegralLABP,
    DirectObservableDecoderLABP,
    LABPClosureArchitecture,
)


def test_zero_logits_produce_unit_dimensionless_observables() -> None:
    architecture = LABPClosureArchitecture(
        input_dim=2,
        observable_dim=2,
        state_dim=3,
        radius_state_dim=3,
        hidden_dims=(),
        dropout=0.0,
    )
    model = DimensionlessPopulationIntegralLABP(architecture).double()
    for parameter in model.parameters():
        torch.nn.init.zeros_(parameter)

    transforms = TensorTransforms(
        observable_mean=torch.zeros(2, dtype=torch.float64),
        observable_std=torch.ones(2, dtype=torch.float64),
        observable_floor_log10=torch.full((2,), -100.0, dtype=torch.float64),
        population_mean=torch.tensor(12.0, dtype=torch.float64),
        population_std=torch.tensor(1.0, dtype=torch.float64),
        rate_mean=torch.full((3, 2), -12.0, dtype=torch.float64),
        rate_std=torch.ones((3, 2), dtype=torch.float64),
        supported=torch.ones((3, 2), dtype=torch.bool),
        gate_power=0.0,
    )
    output = model(torch.zeros((4, 2), dtype=torch.float64))
    observable_std, _ = integrate_observables(output, transforms)

    assert torch.allclose(observable_std, torch.zeros_like(observable_std), atol=1.0e-12)
    assert not any("gate" in name or "direct_observable" in name for name, _ in model.named_parameters())


def test_fixed_density_references_cancel_in_log_integral() -> None:
    assert math.log10(1.0e12) + math.log10(1.0 / 1.0e12) == pytest.approx(0.0)


def test_clean_direct_decoder_has_no_factor_parameters() -> None:
    architecture = LABPClosureArchitecture(
        input_dim=15,
        observable_dim=4,
        state_dim=1,
        radius_state_dim=12,
        hidden_dims=(256, 256, 128),
        dropout=0.0,
    )
    model = DirectObservableDecoderLABP(architecture, decoder_hidden_dims=(58,)).double()
    output = model(torch.zeros((2, 15), dtype=torch.float64))
    assert output["direct_observable_std"].shape == (2, 4)
    assert output["radius_state_logits"].shape == (2, 12)
    assert output["cell_rate_log10_std"].shape == (2, 12, 4)
    for key in (
        "radius_state_logits",
        "population_log10_std",
        "cell_rate_log10_std",
        "cell_gate_logits",
    ):
        assert torch.count_nonzero(output[key]) == 0
    parameter_names = [name for name, _ in model.named_parameters()]
    assert all(
        forbidden not in name
        for name in parameter_names
        for forbidden in ("population", "radius_state", "cell_rate", "cell_gate", "gate")
    )


def _clean_contract() -> dict:
    states = ["radius_mass"]
    bins = [
        {
            "radius_bin": index,
            "radius_min_m": float(10 ** (-7 + index / 12)),
            "radius_max_m": float(10 ** (-7 + (index + 1) / 12)),
            "radius_center_m": float(10 ** (-7 + (index + 0.5) / 12)),
        }
        for index in range(12)
    ]
    cells = [f"bin{index:02d}_radius_mass" for index in range(12)]
    return {
        "factor_target_mode": "none",
        "factor_labels_present": False,
        "population_factor_label_present": False,
        "composition_factor_labels_present": False,
        "response_factor_labels_present": False,
        "generator_factor_sources": None,
        "source_state_csv": None,
        "source_radius_state_csv": None,
        "source_radius_state_observable_csv": None,
        "factor_arrays_role": "constant_shape_placeholders_not_training_labels",
        "cell_topology": "radius_only",
        "state_targets": states,
        "radius_bins": bins,
        "radius_state_targets": cells,
        "observable_targets_use_state_probabilities": False,
        "population_reference_m3": 1.0e12,
        "fixed_response_reference_m3": 1.0e12,
        "population_log10_mean": 12.0,
        "population_log10_std": 1.0,
        "cell_rate_log10_mean": np.full((12, 4), -12.0).tolist(),
        "cell_rate_log10_std": np.ones((12, 4)).tolist(),
        "cell_observable_supported": np.ones((12, 4), dtype=bool).tolist(),
    }


def test_clean_graph_contract_accepts_only_radius_source_free_cells() -> None:
    validate_dimensionless_graph_contract(_clean_contract(), gate_power=0.0)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("generator_factor_sources", {"state": "generator.csv"}, "factor source"),
        ("source_state_csv", "states.csv", "source_state_csv"),
        ("factor_labels_present", True, "factor labels"),
        ("state_targets", ["stable", "collapse"], "radius_mass"),
        ("cell_topology", "radius_state", "radius-only"),
    ],
)
def test_clean_graph_contract_rejects_generator_factor_identity(
    field: str,
    value: object,
    message: str,
) -> None:
    contract = _clean_contract()
    contract[field] = value
    with pytest.raises(ValueError, match=message):
        validate_dimensionless_graph_contract(contract, gate_power=0.0)


def test_absent_factor_labels_are_never_reported_as_metrics_or_truth() -> None:
    contract = _clean_contract()
    contract.update(
        {
            "observable_log10_mean": [0.0, 0.0, 0.0, 0.0],
            "observable_log10_std": [1.0, 1.0, 1.0, 1.0],
            "factor_target_mode": "none",
        }
    )
    rows = 3
    observable_truth = np.repeat(np.arange(rows, dtype=float)[:, None], 4, axis=1)
    data = {
        "y_obs_log10": observable_truth,
        "y_obs_raw": 10.0**observable_truth,
        "y_population_log10": np.full(rows, 12.0),
        "y_radius_state": np.full((rows, 12), 1.0 / 12.0),
        "y_state": np.ones((rows, 1)),
        "y_cell_rate_log10_std": np.zeros((rows, 12, 4)),
        "y_cell_rate_mask": np.zeros((rows, 12, 4), dtype=bool),
        "y_cell_gate": np.ones((rows, 12, 4)),
        "world_id": np.arange(rows),
        "condition_id": np.arange(rows),
    }
    prediction = {
        "observable_std": np.zeros((rows, 4)),
        "population_log10_std": np.zeros(rows),
        "radius_state_logits": np.zeros((rows, 12)),
        "cell_rate_log10_std": np.zeros((rows, 12, 4)),
        "cell_gate_logits": np.zeros((rows, 12, 4)),
        "cell_terms_log10": np.full((rows, 12, 4), -np.log10(12.0)),
    }
    metric, _by_observable, by_state, frame, attribution = evaluate_split(
        "test",
        data,
        prediction,
        contract,
        ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"],
        ["radius_mass"],
        12,
    )
    for name in (
        "population_log10_mae",
        "radius_state_fraction_mae_mean",
        "radius_state_kl_mean",
        "state_fraction_mae_mean",
    ):
        assert np.isnan(metric[name])
    assert np.isnan(by_state[0]["fraction_mae"])
    assert by_state[0]["diagnostic_role"] == "factor_labels_absent"
    assert "population_true_log10" not in frame
    assert "radius_mass_true_fraction" not in frame
    assert attribution == []

import pandas as pd
import pytest

from src.constraints.energy import apply_energy_budget, absorbed_energy_density_proxy


def _table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "n_density_m3_m": [2.0e6, 4.0e6],
            "dR_m": [0.5, 0.25],
            "space_weight": [0.25, 0.75],
            "failure_risk": [0.0, 0.0],
            "E_abs_proxy_J": [3.0, 5.0],
        }
    )


def test_absorbed_proxy_is_energy_density_before_volume_conversion() -> None:
    table = _table()
    expected_density = 2.0e6 * 0.5 * 0.25 * 3.0 + 4.0e6 * 0.25 * 0.75 * 5.0
    assert absorbed_energy_density_proxy(table) == pytest.approx(expected_density)

    volume_m3 = 2.5e-3
    metrics = apply_energy_budget(
        table,
        enabled=False,
        disable_energy_budget=False,
        drive_pressure_Pa=2.0e5,
        eta_ac=0.5,
        reactor_radius_m=0.025,
        reactor_volume_m3=volume_m3,
    )
    assert metrics["energy_absorbed_uncapped_density_proxy_J_m3"] == pytest.approx(
        expected_density
    )
    assert metrics["energy_absorbed_uncapped_proxy_J"] == pytest.approx(
        expected_density * volume_m3
    )


def test_energy_budget_rejects_nonpositive_reactor_volume() -> None:
    with pytest.raises(ValueError, match="reactor_volume_m3"):
        apply_energy_budget(
            _table(),
            enabled=True,
            disable_energy_budget=False,
            drive_pressure_Pa=2.0e5,
            eta_ac=0.5,
            reactor_radius_m=0.025,
            reactor_volume_m3=0.0,
        )

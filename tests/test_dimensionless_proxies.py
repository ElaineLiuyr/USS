from __future__ import annotations

import unittest

import numpy as np
import pandas as pd

from src.chemistry.dimensionless_proxies import (
    DIMENSIONLESS_PROXY_COLUMNS,
    PSI_COLUMNS,
    Z_COLUMNS,
    DimensionlessProxyConfig,
    append_dimensionless_proxies,
    compute_dimensionless_proxies,
    normalization_metadata,
)
from src.chemistry.low_fidelity import compute_low_fidelity_proxies
from src.observables.state_free_targets import StateFreeTargetConfig, integrate_state_free_targets
from src.single_bubble.thermo import FluidProperties, GasProperties


def raw_proxy_row() -> dict[str, float]:
    return {
        "Phi_OH_low": 2.0,
        "Phi_H2O2_low": 9.9e99,  # Deliberately ignored by the new path.
        "Phi_H2O2_bubble_low": 3.0,
        "Phi_H2O2_recomb_low": 5.0,
        "Phi_SL_low": 7.0,
        "Phi_interface_low": 11.0,
        "Phi_red_low": 13.0,
        "Phi_consume_low": 9.9e88,  # Never added to the canonical red/stress term.
        "Phi_collapse_work_low": 17.0,
    }


class DimensionlessProxyTests(unittest.TestCase):
    def test_dimensional_unit_rescaling_leaves_psi_and_z_invariant(self) -> None:
        base_cfg = DimensionlessProxyConfig(reference_radius_m=0.5, reference_speed_m_s=3.0)
        base = compute_dimensionless_proxies(raw_proxy_row(), analyzed_window_s=4.0, config=base_cfg)

        # Change numerical representation from one length/time unit system to
        # another.  Native integrals transform according to their dimensions.
        length_scale = 100.0
        time_scale = 1000.0
        scaled_raw = raw_proxy_row()
        for column in ("Phi_OH_low", "Phi_H2O2_bubble_low", "Phi_interface_low"):
            scaled_raw[column] *= length_scale**2 * time_scale
        scaled_raw["Phi_H2O2_recomb_low"] *= length_scale**4 * time_scale
        for column in ("Phi_SL_low", "Phi_red_low"):
            scaled_raw[column] *= length_scale**3 * time_scale
        scaled_raw["Phi_collapse_work_low"] *= length_scale
        # Deliberately unrelated legacy aliases remain irrelevant.
        scaled_raw["Phi_H2O2_low"] = -1.0
        scaled_raw["Phi_consume_low"] = np.inf

        scaled_cfg = DimensionlessProxyConfig(
            reference_radius_m=base_cfg.reference_radius_m * length_scale,
            reference_speed_m_s=base_cfg.reference_speed_m_s * length_scale / time_scale,
        )
        scaled = compute_dimensionless_proxies(
            scaled_raw,
            analyzed_window_s=4.0 * time_scale,
            config=scaled_cfg,
        )
        for column in DIMENSIONLESS_PROXY_COLUMNS:
            self.assertAlmostEqual(base[column], scaled[column], places=12, msg=column)

    def test_window_average_is_invariant_to_repeating_the_same_cycles(self) -> None:
        raw = raw_proxy_row()
        once = compute_dimensionless_proxies(raw, analyzed_window_s=2.0)
        doubled_raw = {
            key: (2.0 * value if key.startswith("Phi_") and np.isfinite(value) else value)
            for key, value in raw.items()
        }
        twice = compute_dimensionless_proxies(doubled_raw, analyzed_window_s=4.0)
        for column in DIMENSIONLESS_PROXY_COLUMNS:
            self.assertAlmostEqual(once[column], twice[column], places=12, msg=column)

    def test_frozen_reference_maps_to_natural_log_two(self) -> None:
        cfg = DimensionlessProxyConfig()
        area = cfg.reference_area_m2
        volume = cfg.reference_volume_m3
        window = 2.5
        reference = cfg.z_references()
        raw = {
            "Phi_OH_low": reference["OH"] * area * window,
            "Phi_H2O2_bubble_low": reference["H2O2_bubble"] * area * window,
            "Phi_H2O2_recomb_low": reference["H2O2_recomb"] * area**2 * window,
            "Phi_SL_low": reference["SL"] * volume * window,
            "Phi_interface_low": reference["interface"] * area * window,
            "Phi_red_low": reference["hot_loss"] * volume * window,
            "Phi_collapse_work_low": (
                reference["collapse_work"] * cfg.reference_speed_m_s * window
            ),
        }
        normalized = compute_dimensionless_proxies(raw, window, cfg)
        for column in Z_COLUMNS:
            self.assertAlmostEqual(normalized[column], np.log(2.0), places=12, msg=column)
        self.assertEqual(
            normalization_metadata(cfg)["z_transform"],
            "natural_log1p(Psi / frozen_positive_q95_reference)",
        )

    def test_invalid_raw_values_return_finite_nonnegative_scores(self) -> None:
        raw = raw_proxy_row()
        corrupt = [np.nan, np.inf, -1.0, -np.inf, np.nan, -4.0, np.inf]
        raw_columns = [
            "Phi_OH_low",
            "Phi_H2O2_bubble_low",
            "Phi_H2O2_recomb_low",
            "Phi_SL_low",
            "Phi_interface_low",
            "Phi_red_low",
            "Phi_collapse_work_low",
        ]
        for column, value in zip(raw_columns, corrupt):
            raw[column] = value
        normalized = compute_dimensionless_proxies(raw, analyzed_window_s=1.0)
        values = np.asarray([normalized[column] for column in DIMENSIONLESS_PROXY_COLUMNS])
        self.assertTrue(np.all(np.isfinite(values)))
        self.assertTrue(np.all(values >= 0.0))

    def test_append_requires_explicit_window_and_ignores_legacy_totals(self) -> None:
        frame = pd.DataFrame([raw_proxy_row() | {"frequency_Hz": 20_000.0}])
        with self.assertRaises(ValueError):
            append_dimensionless_proxies(frame)
        first = append_dimensionless_proxies(frame, analyzed_cycles=3.0)
        altered = frame.copy()
        altered["Phi_H2O2_low"] = -123.0
        altered["Phi_consume_low"] = 1.0e250
        second = append_dimensionless_proxies(altered, analyzed_cycles=3.0)
        np.testing.assert_allclose(first.loc[:, DIMENSIONLESS_PROXY_COLUMNS], second.loc[:, DIMENSIONLESS_PROXY_COLUMNS])
        self.assertNotIn("Z_H2O2_low", first)
        self.assertNotIn("Z_red_low", first)
        self.assertNotIn("Z_consume_low", first)

    def test_low_fidelity_total_alias_does_not_add_recombination(self) -> None:
        t = np.linspace(0.0, 2.0e-5, 101)
        radius = 2.0e-6 * (1.0 + 0.25 * np.sin(2.0 * np.pi * t / t[-1]))
        velocity = np.gradient(radius, t)
        proxies = compute_low_fidelity_proxies(
            t_s=t,
            R_m=radius,
            Rdot_m_s=velocity,
            R0_m=2.0e-6,
            fluid=FluidProperties(),
            gas=GasProperties(),
        )
        self.assertEqual(proxies["Phi_H2O2_low"], proxies["Phi_H2O2_bubble_low"])
        self.assertTrue(np.isfinite(list(proxies[column] for column in DIMENSIONLESS_PROXY_COLUMNS)).all())

    def test_state_free_h2o2_uses_each_component_once_and_one_hot_loss(self) -> None:
        table = pd.DataFrame(
            {
                "n_density_m3_m": [1.0],
                "dR_m": [1.0],
                "space_weight": [1.0],
                "failure_risk": [0.0],
                "Z_SL_low": [0.5],
                "Z_OH_low": [1.0],
                "Z_H2O2_bubble_low": [2.0],
                "Z_H2O2_recomb_low": [3.0],
                "Z_hot_loss_low": [2.0],
                # These legacy values must be completely invisible to the head.
                "Phi_H2O2_low": [1.0e200],
                "Phi_consume_low": [1.0e200],
                "Phi_red_low": [1.0e200],
            }
        )
        cfg = StateFreeTargetConfig(population_reference_m3=1.0)
        observables, _ = integrate_state_free_targets(table, cfg)
        h2o2_source = 2.0 + 3.0
        expected_h2o2 = h2o2_source - 0.25 * 2.0
        # KI has its own single hot-loss subtraction and uses the source pool,
        # rather than inheriting the H2O2 loss and subtracting loss a second time.
        expected_ki = 1.0 + h2o2_source - 0.35 * 2.0
        self.assertAlmostEqual(observables["Y_H2O2"], expected_h2o2)
        self.assertAlmostEqual(observables["Y_KI"], expected_ki)
        for value in observables.values():
            self.assertTrue(np.isfinite(value))
            self.assertGreaterEqual(value, 0.0)


if __name__ == "__main__":
    unittest.main()

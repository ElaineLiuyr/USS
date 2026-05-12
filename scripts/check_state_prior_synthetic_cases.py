"""Check state-prior behavior on synthetic representative feature rows."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models import append_state_priors


CASES = [
    {
        "case": "stable_low_activity",
        "Rmax_over_R0": 1.15,
        "Tmax_K": 320.0,
        "E_abs_proxy_J": 1.0e-13,
        "Phi_OH_low": 1.0e-45,
        "Phi_H2O2_low": 1.0e-42,
        "Phi_SL_low": 1.0e-80,
        "Phi_interface_low": 1.0e-30,
        "Phi_red_low": 1.0e-35,
        "Phi_consume_low": 1.0e-35,
        "Phi_collapse_work_low": 1.0e-8,
        "failure": 0.0,
    },
    {
        "case": "interfacial_ros",
        "Rmax_over_R0": 8.0,
        "Tmax_K": 900.0,
        "E_abs_proxy_J": 1.0e-9,
        "Phi_OH_low": 1.0e-25,
        "Phi_H2O2_low": 1.0e-24,
        "Phi_SL_low": 1.0e-55,
        "Phi_interface_low": 1.0e-15,
        "Phi_red_low": 1.0e-28,
        "Phi_consume_low": 1.0e-28,
        "Phi_collapse_work_low": 4.0e-6,
        "failure": 0.0,
    },
    {
        "case": "radical_producing",
        "Rmax_over_R0": 3.0,
        "Tmax_K": 2800.0,
        "E_abs_proxy_J": 7.0e-9,
        "Phi_OH_low": 1.0e-18,
        "Phi_H2O2_low": 8.0e-18,
        "Phi_SL_low": 1.0e-40,
        "Phi_interface_low": 1.0e-19,
        "Phi_red_low": 1.0e-26,
        "Phi_consume_low": 1.0e-26,
        "Phi_collapse_work_low": 1.0e-5,
        "failure": 0.0,
    },
    {
        "case": "sl_active",
        "Rmax_over_R0": 4.5,
        "Tmax_K": 4500.0,
        "E_abs_proxy_J": 2.0e-8,
        "Phi_OH_low": 1.0e-20,
        "Phi_H2O2_low": 1.0e-20,
        "Phi_SL_low": 1.0e-24,
        "Phi_interface_low": 1.0e-20,
        "Phi_red_low": 1.0e-24,
        "Phi_consume_low": 1.0e-24,
        "Phi_collapse_work_low": 3.0e-5,
        "failure": 0.0,
    },
    {
        "case": "over_hot_consuming",
        "Rmax_over_R0": 5.0,
        "Tmax_K": 8500.0,
        "E_abs_proxy_J": 5.0e-8,
        "Phi_OH_low": 1.0e-20,
        "Phi_H2O2_low": 1.0e-21,
        "Phi_SL_low": 1.0e-24,
        "Phi_interface_low": 1.0e-21,
        "Phi_red_low": 1.0e-15,
        "Phi_consume_low": 1.0e-15,
        "Phi_collapse_work_low": 5.0e-5,
        "failure": 0.0,
    },
]


def main() -> None:
    output_path = ROOT / "results" / "states" / "state_prior_synthetic_cases.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = append_state_priors(pd.DataFrame(CASES))
    df.to_csv(output_path, index=False)
    cols = ["case", "pi_phys_dominant_state", "pi_phys_dominant_probability"]
    print(f"Wrote {output_path}")
    print(df[cols].to_string(index=False))


if __name__ == "__main__":
    main()

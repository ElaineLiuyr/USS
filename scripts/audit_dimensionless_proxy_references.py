"""Recompute and audit the frozen dimensionless-proxy reference scales."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.chemistry.dimensionless_proxies import (  # noqa: E402
    DimensionlessProxyConfig,
    append_dimensionless_proxies,
    normalization_metadata,
)


PSI_BY_CHANNEL = {
    "OH": "Psi_OH_low",
    "H2O2_bubble": "Psi_H2O2_bubble_low",
    "H2O2_recomb": "Psi_H2O2_recomb_low",
    "SL": "Psi_SL_low",
    "interface": "Psi_interface_low",
    "hot_loss": "Psi_hot_loss_low",
    "collapse_work": "Psi_collapse_work_low",
}
Z_BY_CHANNEL = {channel: column.replace("Psi_", "Z_") for channel, column in PSI_BY_CHANNEL.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        default="data/single_bubble/dataset_v1_100k_low_fidelity.csv",
    )
    parser.add_argument("--analyzed-cycles", type=float, default=3.0)
    parser.add_argument(
        "--output",
        default="results/proxy_normalization/dimensionless_proxy_reference_audit.json",
    )
    parser.add_argument("--rtol", type=float, default=1.0e-12)
    parser.add_argument(
        "--z-atol",
        type=float,
        default=2.0e-8,
        help=(
            "Tolerance around ln(2); numpy's linearly interpolated finite-sample "
            "quantile does not commute exactly with the nonlinear log1p transform."
        ),
    )
    args = parser.parse_args()

    input_path = ROOT / args.input
    usecols = [
        "frequency_Hz",
        "failure_flag",
        "Phi_OH_low",
        "Phi_H2O2_bubble_low",
        "Phi_H2O2_recomb_low",
        "Phi_SL_low",
        "Phi_interface_low",
        "Phi_red_low",
        "Phi_consume_low",
        "Phi_collapse_work_low",
    ]
    source = pd.read_csv(input_path, usecols=usecols)
    valid = source.loc[~source["failure_flag"].astype(bool)].copy()
    normalized = append_dimensionless_proxies(valid, analyzed_cycles=args.analyzed_cycles)

    config = DimensionlessProxyConfig()
    expected = config.z_references()
    rows: dict[str, dict[str, float | int | bool]] = {}
    all_pass = len(valid) == int(normalization_metadata(config)["valid_rows"])
    for channel, psi_column in PSI_BY_CHANNEL.items():
        psi = normalized[psi_column].to_numpy(dtype=float)
        positive = psi[np.isfinite(psi) & (psi > 0.0)]
        observed = float(np.quantile(positive, 0.95))
        reference = float(expected[channel])
        reference_pass = bool(np.isclose(observed, reference, rtol=args.rtol, atol=0.0))

        z = normalized[Z_BY_CHANNEL[channel]].to_numpy(dtype=float)
        positive_z = z[np.isfinite(z) & (z > 0.0)]
        z_q95 = float(np.quantile(positive_z, 0.95))
        z_q95_pass = bool(np.isclose(z_q95, np.log(2.0), rtol=0.0, atol=args.z_atol))
        rows[channel] = {
            "positive_count": int(len(positive)),
            "observed_positive_q95_psi": observed,
            "frozen_reference": reference,
            "relative_difference": float(abs(observed - reference) / reference),
            "reference_pass": reference_pass,
            "observed_positive_q95_z": z_q95,
            "expected_positive_q95_z": float(np.log(2.0)),
            "z_q95_pass": z_q95_pass,
            "max_z": float(np.max(z)),
        }
        all_pass = all_pass and reference_pass and z_q95_pass

    payload = normalization_metadata(config) | {
        "input": str(input_path.relative_to(ROOT)),
        "input_sha256": _sha256(input_path),
        "observed_valid_rows": int(len(valid)),
        "analyzed_cycles": float(args.analyzed_cycles),
        "z_q95_absolute_tolerance": float(args.z_atol),
        "channels": rows,
        "audit_pass": bool(all_pass),
    }
    output_path = ROOT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))
    if not all_pass:
        raise SystemExit("Dimensionless proxy reference audit failed")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


if __name__ == "__main__":
    main()

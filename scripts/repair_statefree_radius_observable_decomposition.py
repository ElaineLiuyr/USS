"""Repair radius-only state-free decompositions made with duplicate-index counting.

The affected artifact has correct within-radius proportions, but every radius
contribution was counted twice because an earlier implementation reduced a
duplicate-index component table through label-based selection.  This script
renormalizes each world's population and observable contributions to the
already frozen state-free macro totals, then recomputes all fractions.  New
generation uses positional NumPy reductions and does not require this repair.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OBSERVABLES = ("Y_SL", "Y_OH", "Y_H2O2", "Y_KI")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--macro",
        default="data/virtual_worlds/population_prior_v3_statefree/macro_observables.csv",
    )
    parser.add_argument(
        "--input",
        default=(
            "data/virtual_worlds/population_prior_v3_statefree/"
            "radius_observable_decomposition.csv"
        ),
    )
    parser.add_argument("--output", default=None)
    parser.add_argument(
        "--report",
        default=(
            "results/proxy_normalization/"
            "statefree_radius_observable_decomposition_repair.json"
        ),
    )
    parser.add_argument("--rtol", type=float, default=5.0e-12)
    args = parser.parse_args()

    macro_path = ROOT / args.macro
    input_path = ROOT / args.input
    output_path = ROOT / (args.output or args.input)
    report_path = ROOT / args.report
    original_sha256 = _sha256(input_path)

    macro = pd.read_csv(
        macro_path,
        usecols=["world_id", "active_population_integral", *OBSERVABLES],
    )
    radius = pd.read_csv(input_path)
    before = _consistency(radius, macro, rtol=args.rtol)

    target_by_world = macro.set_index("world_id")
    repaired = radius.copy()
    _rescale_contribution(
        repaired,
        target_by_world["active_population_integral"],
        contribution="population_contribution",
        fraction="population_fraction",
    )
    for observable in OBSERVABLES:
        _rescale_contribution(
            repaired,
            target_by_world[observable],
            contribution=f"{observable}_contribution",
            fraction=f"{observable}_fraction",
        )

    after = _consistency(repaired, macro, rtol=args.rtol)
    if not bool(after["consistent_with_macro"]):
        raise SystemExit(f"Repaired decomposition remains inconsistent: {after}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    repaired.to_csv(output_path, index=False)
    payload = {
        "method": "per_world_rescaling_to_frozen_state_free_macro_totals",
        "reason": "legacy_duplicate_index_label_reduction",
        "macro": _relative(macro_path),
        "input": _relative(input_path),
        "output": _relative(output_path),
        "macro_sha256": _sha256(macro_path),
        "input_sha256_before_repair": original_sha256,
        "output_sha256": _sha256(output_path),
        "worlds": int(macro["world_id"].nunique()),
        "rows": int(len(repaired)),
        "relative_tolerance": float(args.rtol),
        "before": before,
        "after": after,
        "repair_pass": bool(
            after["max_relative_error"] <= args.rtol
            and after["max_fraction_sum_error"] <= args.rtol
        ),
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))
    if not payload["repair_pass"]:
        raise SystemExit("Radius-observable decomposition repair failed tolerance checks")


def _rescale_contribution(
    frame: pd.DataFrame,
    target_by_world: pd.Series,
    *,
    contribution: str,
    fraction: str,
) -> None:
    current_total = frame.groupby("world_id", sort=False)[contribution].transform("sum")
    target = frame["world_id"].map(target_by_world).to_numpy(dtype=float)
    current = current_total.to_numpy(dtype=float)
    invalid = (current <= 0.0) & (target > 0.0)
    if np.any(invalid):
        worlds = frame.loc[invalid, "world_id"].drop_duplicates().head(10).tolist()
        raise ValueError(f"Cannot reconstruct positive {contribution} for worlds {worlds}")
    scale = np.divide(target, current, out=np.zeros_like(target), where=current > 0.0)
    values = frame[contribution].to_numpy(dtype=float) * scale
    frame[contribution] = values
    frame[fraction] = np.divide(
        values,
        target,
        out=np.zeros_like(values),
        where=target > 0.0,
    )


def _consistency(
    radius: pd.DataFrame,
    macro: pd.DataFrame,
    *,
    rtol: float,
) -> dict[str, float | bool]:
    totals = radius.groupby("world_id", sort=True).agg(
        population_contribution=("population_contribution", "sum"),
        **{
            f"{observable}_contribution": (f"{observable}_contribution", "sum")
            for observable in OBSERVABLES
        },
    )
    target = macro.set_index("world_id").sort_index()
    pairs = [("population_contribution", "active_population_integral")]
    pairs.extend((f"{observable}_contribution", observable) for observable in OBSERVABLES)
    relative_errors: list[float] = []
    absolute_errors: list[float] = []
    for observed_column, target_column in pairs:
        observed = totals[observed_column].to_numpy(dtype=float)
        expected = target[target_column].to_numpy(dtype=float)
        difference = np.abs(observed - expected)
        relative = np.divide(
            difference,
            np.abs(expected),
            out=np.zeros_like(difference),
            where=np.abs(expected) > 0.0,
        )
        relative[np.abs(expected) == 0.0] = difference[np.abs(expected) == 0.0]
        relative_errors.append(float(np.max(relative)))
        absolute_errors.append(float(np.max(difference)))

    fraction_errors: list[float] = []
    fraction_pairs = [("population_fraction", "active_population_integral")]
    fraction_pairs.extend((f"{observable}_fraction", observable) for observable in OBSERVABLES)
    for fraction_column, target_column in fraction_pairs:
        sums = radius.groupby("world_id", sort=True)[fraction_column].sum().to_numpy(dtype=float)
        expected_total = target[target_column].to_numpy(dtype=float)
        expected_sum = (expected_total > 0.0).astype(float)
        fraction_errors.append(float(np.max(np.abs(sums - expected_sum))))
    return {
        "max_absolute_error": max(absolute_errors),
        "max_relative_error": max(relative_errors),
        "max_fraction_sum_error": max(fraction_errors),
        "consistent_with_macro": bool(
            max(relative_errors) <= rtol and max(fraction_errors) <= rtol
        ),
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        return str(path.resolve())


if __name__ == "__main__":
    main()

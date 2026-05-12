"""Run a nuisance-marginalization smoke test on virtual prior worlds."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.inference import (  # noqa: E402
    MarginalizationConfig,
    band_width_summary,
    marginalize_over_nuisance,
    merge_state_fractions,
)
from src.models import STATE_NAMES  # noqa: E402


OBSERVABLES = ["Y_SL", "Y_OH", "Y_H2O2", "Y_KI"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--virtual-world-dir", default="data/virtual_worlds/population_prior_v1_2k")
    parser.add_argument("--outdir", default="results/inference/nuisance_marginalization_smoke")
    args = parser.parse_args()

    virtual_dir = ROOT / args.virtual_world_dir
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)

    macro = pd.read_csv(virtual_dir / "macro_observables.csv")
    states = pd.read_csv(virtual_dir / "latent_state_decomposition.csv")
    merged = merge_state_fractions(macro, states, STATE_NAMES)
    value_columns = OBSERVABLES + [f"state_fraction_{state}" for state in STATE_NAMES]

    # Marginalize in log-space for observables because their magnitudes span
    # many orders. State fractions remain linear.
    work = merged.copy()
    for obs in OBSERVABLES:
        positive = work.loc[work[obs] > 0, obs]
        floor = max(float(positive.min()) * 0.1, 1.0e-300) if len(positive) else 1.0e-300
        work[f"log10_{obs}"] = np.log10(np.clip(work[obs].to_numpy(dtype=float), floor, None))
    marginal_values = [f"log10_{obs}" for obs in OBSERVABLES] + [f"state_fraction_{state}" for state in STATE_NAMES]
    marginalized = marginalize_over_nuisance(
        work,
        value_columns=marginal_values,
        config=MarginalizationConfig(),
    )
    band_summary = band_width_summary(marginalized, marginal_values)

    merged.to_csv(outdir / "worlds_with_state_fractions.csv", index=False)
    marginalized.to_csv(outdir / "marginalized_conditions.csv", index=False)
    band_summary.to_csv(outdir / "band_width_summary.csv", index=False)
    write_summary(outdir / "summary.md", merged, marginalized, band_summary)

    print(f"Wrote {outdir / 'summary.md'}")
    print(f"conditions={len(marginalized)} worlds={len(merged)}")


def write_summary(
    path: Path,
    merged: pd.DataFrame,
    marginalized: pd.DataFrame,
    band_summary: pd.DataFrame,
) -> None:
    rows_per_condition = merged.groupby(["condition_id"]).size()
    lines = [
        "# Nuisance Marginalization Smoke Test",
        "",
        "This smoke test marginalizes virtual prior-world outputs over nuisance variables `u` for each operating condition. It uses log-space observables and linear latent state fractions.",
        "",
        f"- Worlds: {len(merged)}.",
        f"- Conditions: {len(marginalized)}.",
        f"- Nuisance samples per condition: median {rows_per_condition.median():.0f}, min {rows_per_condition.min()}, max {rows_per_condition.max()}.",
        "",
        "## Band-Width Summary",
        "",
        band_summary.to_markdown(index=False),
        "",
        "## First Conditions",
        "",
        marginalized.head(12).to_markdown(index=False),
        "",
        "Interpretation: these bands are virtual-world/nuisance-prior spread, not calibrated experimental uncertainty coverage.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

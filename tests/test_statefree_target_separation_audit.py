from __future__ import annotations

from pathlib import Path

import pytest

from scripts.audit_statefree_target_separation import (
    audit_generated_artifacts,
    audit_runtime_boundary,
)


def test_runtime_separation_audit_rejects_and_then_neutralizes_pi_columns() -> None:
    result = audit_runtime_boundary()
    assert result["all_pi_columns_rejected"] is True
    assert result["explicit_drop_then_mutate_max_absolute_target_difference"] == 0.0
    assert result["pass"] is True


def test_generated_radius_decomposition_matches_state_free_macro() -> None:
    generation_dir = Path("data/virtual_worlds/population_prior_v3_statefree")
    required = [
        generation_dir / "generation_metadata.yaml",
        generation_dir / "macro_observables.csv",
        generation_dir / "radius_observable_decomposition.csv",
        generation_dir / "radius_state_decomposition.csv",
    ]
    if not all(path.exists() for path in required):
        pytest.skip("Full state-free generated artifacts are not present")
    generation, decomposition = audit_generated_artifacts(generation_dir, rtol=5.0e-12)
    assert generation["pass"] is True
    assert decomposition["max_relative_macro_reconstruction_error"] <= 5.0e-12
    assert decomposition["pi_mutation_max_absolute_target_difference"] == 0.0
    assert decomposition["pass"] is True

"""Audit whether a no-reduced-chemistry-correction ablation can be run in v1."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--outdir", default="results/ablations/no_hf_correction")
    args = parser.parse_args()

    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)

    artifacts = find_hf_artifacts()
    has_hf_correction = bool(artifacts)
    status = "ready_for_paired_ablation" if has_hf_correction else "not_applicable_in_v1"
    conclusion = (
        "Residual-correction artifacts were found; a paired low-vs-corrected optimum-shift ablation should be run."
        if has_hf_correction
        else "No trained reduced-chemistry residual-correction model exists in v1. Reduced-chemistry target data may exist, but a no-HF correction ablation requires a paired corrected surrogate/phase map."
    )
    rows = [
        {
            "status": status,
            "high_fidelity_artifact_count": len(artifacts),
            "can_measure_oh_h2o2_optimum_shift": bool(has_hf_correction),
            "conclusion": conclusion,
        }
    ]
    status_df = pd.DataFrame(rows)
    status_df.to_csv(outdir / "status.csv", index=False)
    pd.DataFrame({"artifact_path": artifacts}).to_csv(outdir / "artifact_scan.csv", index=False)
    write_summary(outdir / "summary.md", status_df.iloc[0], artifacts)
    print(f"Wrote {outdir / 'summary.md'}")


def find_hf_artifacts() -> list[str]:
    patterns = [
        "data/**/*hf*correction*",
        "data/**/*residual*correction*",
        "results/**/*hf*correction*",
        "results/**/*residual*correction*",
        "models/**/*hf*correction*",
        "models/**/*residual*correction*",
        "configs/**/*hf*correction*",
        "configs/**/*residual*correction*",
        "src/models/*residual_correction*",
    ]
    artifacts: set[str] = set()
    for pattern in patterns:
        for path in ROOT.glob(pattern):
            if path.is_file():
                artifacts.add(str(path.relative_to(ROOT)))
    return sorted(artifacts)


def write_summary(path: Path, row: pd.Series, artifacts: list[str]) -> None:
    artifact_text = "\n".join(f"- `{artifact}`" for artifact in artifacts) if artifacts else "No paired reduced-chemistry correction artifacts found."
    lines = [
        "# No Reduced-Chemistry Correction Ablation Audit",
        "",
        "This audit checks whether the planned no-HF-correction ablation can be run with the current v1 artifacts.",
        "",
        "## Status",
        "",
        pd.DataFrame([row.to_dict()]).to_markdown(index=False),
        "",
        "## Artifact Scan",
        "",
        artifact_text,
        "",
        "## Interpretation",
        "",
        "- The current v1 internal validation chain is based on the low-fidelity Keller-Miksis/thermal-proxy dataset and the trained surrogate.",
        "- Because no trained reduced-chemistry residual correction has been implemented yet, OH/H2O2 optimum shift from removing that correction cannot be measured as a paired ablation.",
        "- This item should be reported as a v1 limitation or moved to the reduced-chemistry sensitivity work package before manuscript claims are made about residual-correction effects.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

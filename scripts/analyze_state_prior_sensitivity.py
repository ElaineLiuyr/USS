"""Run sensitivity checks for physics-defined state prior parameters."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.models import STATE_NAMES, StatePriorParams, pi_phys_from_features


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        default="data/single_bubble/dataset_v1_overhot_focused_low_fidelity_preview_5k.csv",
    )
    parser.add_argument(
        "--outdir",
        default="results/states/state_sensitivity_overhot_focused",
    )
    parser.add_argument("--centers", nargs="*", type=float, default=[4800.0, 5000.0, 5200.0, 5500.0])
    parser.add_argument("--widths", nargs="*", type=float, default=[500.0, 800.0, 1200.0])
    parser.add_argument("--s4-boosts", nargs="*", type=float, default=[0.0])
    parser.add_argument("--s3-penalties", nargs="*", type=float, default=[0.0])
    parser.add_argument("--s2-penalties", nargs="*", type=float, default=[0.0])
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    frame = pd.read_csv(args.input)
    valid = frame[~frame["failure_flag"].astype(bool)].copy()

    summary_rows: list[dict] = []
    count_rows: list[dict] = []
    for center in args.centers:
        for width in args.widths:
            for s4_boost in args.s4_boosts:
                for s3_penalty in args.s3_penalties:
                    for s2_penalty in args.s2_penalties:
                        _append_case_summary(
                            valid=valid,
                            center=center,
                            width=width,
                            s4_boost=s4_boost,
                            s3_penalty=s3_penalty,
                            s2_penalty=s2_penalty,
                            summary_rows=summary_rows,
                            count_rows=count_rows,
                        )

    summary = pd.DataFrame(summary_rows)
    counts = pd.DataFrame(count_rows)
    summary.to_csv(outdir / "state_sensitivity_summary.csv", index=False)
    counts.to_csv(outdir / "state_sensitivity_dominant_counts.csv", index=False)

    best = summary.sort_values(
        ["s4_dominant_count", "s4_dominant_Tmax_lt_5000_count", "s4_prob_max"],
        ascending=[False, True, False],
    ).head(20)
    best.to_csv(outdir / "state_sensitivity_top_s4_cases.csv", index=False)

    plausible = summary[
        (summary["s4_dominant_count"] > 0)
        & (summary["s4_dominant_Tmax_lt_5000_count"] == 0)
    ].sort_values(["s4_dominant_count", "s4_prob_max"], ascending=[True, True])
    plausible.head(50).to_csv(
        outdir / "state_sensitivity_no_low_temp_s4_candidates.csv",
        index=False,
    )

    print(f"Wrote {outdir / 'state_sensitivity_summary.csv'}")
    print(f"Wrote {outdir / 'state_sensitivity_dominant_counts.csv'}")
    print(best.to_string(index=False))


def _append_case_summary(
    valid: pd.DataFrame,
    center: float,
    width: float,
    s4_boost: float,
    s3_penalty: float,
    s2_penalty: float,
    summary_rows: list[dict],
    count_rows: list[dict],
) -> None:
    params = StatePriorParams(
        over_hot_T_mid_K=center,
        over_hot_T_width_K=width,
        over_hot_score_boost=s4_boost,
        sl_over_hot_penalty_weight=s3_penalty,
        radical_over_hot_penalty_weight=s2_penalty,
    )
    probabilities = pi_phys_from_features(valid, params=params)
    dominant_idx = np.argmax(probabilities, axis=1)
    dominant = np.array([STATE_NAMES[idx] for idx in dominant_idx], dtype=object)
    s4_prob = probabilities[:, STATE_NAMES.index("s4_over_hot_consuming")]
    s4_mask = dominant == "s4_over_hot_consuming"

    label = (
        f"mid_{int(center)}_width_{int(width)}"
        f"_boost_{_label_float(s4_boost)}"
        f"_s3pen_{_label_float(s3_penalty)}"
        f"_s2pen_{_label_float(s2_penalty)}"
    )
    summary_rows.append(
        {
            "case": label,
            "over_hot_T_mid_K": center,
            "over_hot_T_width_K": width,
            "over_hot_score_boost": s4_boost,
            "sl_over_hot_penalty_weight": s3_penalty,
            "radical_over_hot_penalty_weight": s2_penalty,
            "valid_rows": len(valid),
            "Tmax_ge_5000_count": int((valid["Tmax_K"] >= 5000.0).sum()),
            "Tmax_ge_5500_count": int((valid["Tmax_K"] >= 5500.0).sum()),
            "s4_dominant_count": int(s4_mask.sum()),
            "s4_dominant_fraction": float(s4_mask.mean()),
            "s4_dominant_Tmax_min": float(valid.loc[s4_mask, "Tmax_K"].min()) if s4_mask.any() else np.nan,
            "s4_dominant_Tmax_max": float(valid.loc[s4_mask, "Tmax_K"].max()) if s4_mask.any() else np.nan,
            "s4_dominant_Tmax_lt_5000_count": int((s4_mask & (valid["Tmax_K"] < 5000.0)).sum()),
            "s4_dominant_Tmax_lt_4500_count": int((s4_mask & (valid["Tmax_K"] < 4500.0)).sum()),
            "s4_prob_max": float(np.max(s4_prob)),
            "s4_prob_mean": float(np.mean(s4_prob)),
            "s4_prob_ge_0p01_count": int((s4_prob >= 0.01).sum()),
            "s4_prob_ge_0p05_count": int((s4_prob >= 0.05).sum()),
            "s4_prob_ge_0p10_count": int((s4_prob >= 0.10).sum()),
            "s4_prob_ge_0p20_count": int((s4_prob >= 0.20).sum()),
        }
    )

    for state in STATE_NAMES:
        count = int((dominant == state).sum())
        count_rows.append(
            {
                "case": label,
                "over_hot_T_mid_K": center,
                "over_hot_T_width_K": width,
                "over_hot_score_boost": s4_boost,
                "sl_over_hot_penalty_weight": s3_penalty,
                "radical_over_hot_penalty_weight": s2_penalty,
                "state": state,
                "count": count,
                "fraction": count / len(valid),
            }
        )


def _label_float(value: float) -> str:
    return f"{value:g}".replace("-", "m").replace(".", "p")


if __name__ == "__main__":
    main()

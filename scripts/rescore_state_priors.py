"""Recompute physics-defined state priors for an existing feature table."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.models import StatePriorParams, append_state_priors


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--summary", required=True)
    parser.add_argument("--over-hot-mid", type=float, default=5000.0)
    parser.add_argument("--over-hot-width", type=float, default=500.0)
    parser.add_argument("--s4-boost", type=float, default=2.0)
    parser.add_argument("--s3-penalty", type=float, default=0.0)
    parser.add_argument("--s2-penalty", type=float, default=0.0)
    args = parser.parse_args()

    params = StatePriorParams(
        over_hot_T_mid_K=args.over_hot_mid,
        over_hot_T_width_K=args.over_hot_width,
        over_hot_score_boost=args.s4_boost,
        sl_over_hot_penalty_weight=args.s3_penalty,
        radical_over_hot_penalty_weight=args.s2_penalty,
    )
    frame = pd.read_csv(ROOT / args.input)
    rescored = append_state_priors(frame, params=params)
    summary = _summarize(rescored, args)

    output_path = ROOT / args.output
    summary_path = ROOT / args.summary
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    rescored.to_csv(output_path, index=False)
    summary.to_csv(summary_path, index=False)

    print(f"Wrote {output_path}")
    print(f"Wrote {summary_path}")
    print(summary.to_string(index=False))


def _summarize(frame: pd.DataFrame, args: argparse.Namespace) -> pd.DataFrame:
    valid = frame[~frame["failure_flag"].astype(bool)].copy()
    state_col = "pi_phys_dominant_state"
    rows = [
        {
            "summary_type": "overall",
            "state": "all",
            "count": int(len(frame)),
            "valid_count": int(len(valid)),
            "failure_count": int(frame["failure_flag"].astype(bool).sum()),
            "over_hot_T_mid_K": args.over_hot_mid,
            "over_hot_T_width_K": args.over_hot_width,
            "over_hot_score_boost": args.s4_boost,
            "sl_over_hot_penalty_weight": args.s3_penalty,
            "radical_over_hot_penalty_weight": args.s2_penalty,
            "Tmax_K_max": float(valid["Tmax_K"].max()),
            "Tmax_ge_5000_count": int((valid["Tmax_K"] >= 5000.0).sum()),
            "Tmax_ge_5500_count": int((valid["Tmax_K"] >= 5500.0).sum()),
            "s4_dominant_count": int((valid[state_col] == "s4_over_hot_consuming").sum()),
            "s4_dominant_Tmax_lt_5000_count": int(
                ((valid[state_col] == "s4_over_hot_consuming") & (valid["Tmax_K"] < 5000.0)).sum()
            ),
            "s4_prob_max": float(valid["pi_phys_s4_over_hot_consuming"].max()),
        }
    ]
    for state, group in valid.groupby(state_col):
        rows.append(
            {
                "summary_type": "state",
                "state": state,
                "count": int(len(group)),
                "valid_count": int(len(valid)),
                "failure_count": int(frame["failure_flag"].astype(bool).sum()),
                "over_hot_T_mid_K": args.over_hot_mid,
                "over_hot_T_width_K": args.over_hot_width,
                "over_hot_score_boost": args.s4_boost,
                "sl_over_hot_penalty_weight": args.s3_penalty,
                "radical_over_hot_penalty_weight": args.s2_penalty,
                "Tmax_K_max": float(group["Tmax_K"].max()),
                "Tmax_ge_5000_count": int((group["Tmax_K"] >= 5000.0).sum()),
                "Tmax_ge_5500_count": int((group["Tmax_K"] >= 5500.0).sum()),
                "s4_dominant_count": int((group[state_col] == "s4_over_hot_consuming").sum()),
                "s4_dominant_Tmax_lt_5000_count": int(
                    ((group[state_col] == "s4_over_hot_consuming") & (group["Tmax_K"] < 5000.0)).sum()
                ),
                "s4_prob_max": float(group["pi_phys_s4_over_hot_consuming"].max()),
            }
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()

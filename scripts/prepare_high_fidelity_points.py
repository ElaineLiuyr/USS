"""Select representative single-bubble points for reduced-chemistry sensitivity."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/high_fidelity_points.yaml")
    parser.add_argument("--output", default=None)
    parser.add_argument("--summary", default=None)
    args = parser.parse_args()

    cfg = load_yaml(ROOT / args.config)
    rng = np.random.default_rng(int(cfg["run"]["seed"]))
    input_path = ROOT / cfg["inputs"]["low_fidelity_dataset"]
    output_path = ROOT / (args.output or cfg["outputs"]["representative_points"])
    summary_path = ROOT / (args.summary or cfg["outputs"]["representative_summary"])

    data = pd.read_csv(input_path)
    if cfg["sampling"].get("exclude_low_fidelity_failures", True):
        data = data[~data["failure_flag"].astype(bool)].copy()

    selected_frames = []
    used_sample_ids: set[int] = set()
    for stratum_name, stratum_cfg in cfg["sampling"]["strata"].items():
        candidates = select_candidates(data, stratum_cfg)
        if cfg["sampling"].get("unique_sample_ids", True):
            candidates = candidates[~candidates["sample_id"].isin(used_sample_ids)].copy()
        count = int(stratum_cfg["count"])
        sampled = sample_candidates(candidates, count, rng, stratum_cfg)
        sampled = sampled.copy()
        sampled.insert(0, "hf_stratum", stratum_name)
        selected_frames.append(sampled)
        used_sample_ids.update(int(value) for value in sampled["sample_id"].tolist())

    points = pd.concat(selected_frames, ignore_index=True, sort=False)
    points = assign_hf_splits(points, rng)
    summary = summarize(points, cfg)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    points.to_csv(output_path, index=False)
    summary.to_csv(summary_path, index=False)

    print(f"Wrote {output_path}")
    print(f"Wrote {summary_path}")
    print(points["hf_stratum"].value_counts().to_string())
    print(points["hf_split"].value_counts().to_string())


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def select_candidates(data: pd.DataFrame, stratum_cfg: dict) -> pd.DataFrame:
    selector = stratum_cfg["selector"]
    if selector == "dominant_state":
        return data[data["pi_phys_dominant_state"].eq(stratum_cfg["state"])].copy()
    if selector == "top_probability_state":
        column = stratum_cfg["state_probability_column"]
        return data.sort_values(column, ascending=False).copy()
    if selector == "strong_state_probability_band":
        strong = (
            data["pi_phys_s2_radical_producing"]
            + data["pi_phys_s3_sl_active"]
            + data["pi_phys_s4_over_hot_consuming"]
        )
        mask = strong.between(float(stratum_cfg["min_probability"]), float(stratum_cfg["max_probability"]), inclusive="both")
        out = data[mask].copy()
        out["_strong_state_probability"] = strong[mask]
        return out.sample(frac=1.0, random_state=17)
    if selector == "top_numeric":
        return data.sort_values(stratum_cfg["column"], ascending=False).copy()
    raise ValueError(f"Unknown selector: {selector}")


def sample_candidates(
    candidates: pd.DataFrame,
    count: int,
    rng: np.random.Generator,
    stratum_cfg: dict,
) -> pd.DataFrame:
    if candidates.empty:
        return candidates.copy()
    if len(candidates) <= count:
        return candidates.copy()
    if stratum_cfg["selector"] in {"top_numeric", "top_probability_state"}:
        return candidates.head(count).copy()
    indices = rng.choice(candidates.index.to_numpy(), size=count, replace=False)
    return candidates.loc[indices].copy()


def assign_hf_splits(points: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    points = points.copy()
    split_values = []
    for _, group in points.groupby("hf_stratum", sort=False):
        n = len(group)
        labels = np.array(["train"] * n, dtype=object)
        n_val = max(1, int(round(0.15 * n))) if n >= 8 else 0
        n_test = max(1, int(round(0.15 * n))) if n >= 8 else 0
        perm = rng.permutation(n)
        labels[perm[:n_val]] = "val"
        labels[perm[n_val : n_val + n_test]] = "test"
        split_values.extend(labels.tolist())
    points["hf_split"] = split_values
    return points


def summarize(points: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    rows = [
        {
            "summary_type": "overall",
            "hf_stratum": "all",
            "hf_split": "all",
            "count": int(len(points)),
            "unique_sample_ids": int(points["sample_id"].nunique()),
            "target_count": int(cfg["sampling"]["total_target_count"]),
            "min_Tmax_K": float(points["Tmax_K"].min()),
            "median_Tmax_K": float(points["Tmax_K"].median()),
            "max_Tmax_K": float(points["Tmax_K"].max()),
        }
    ]
    for stratum, group in points.groupby("hf_stratum"):
        rows.append(
            {
                "summary_type": "stratum",
                "hf_stratum": stratum,
                "hf_split": "all",
                "count": int(len(group)),
                "unique_sample_ids": int(group["sample_id"].nunique()),
                "target_count": int(cfg["sampling"]["strata"][stratum]["count"]),
                "min_Tmax_K": float(group["Tmax_K"].min()),
                "median_Tmax_K": float(group["Tmax_K"].median()),
                "max_Tmax_K": float(group["Tmax_K"].max()),
            }
        )
    for (stratum, split), group in points.groupby(["hf_stratum", "hf_split"]):
        rows.append(
            {
                "summary_type": "stratum_split",
                "hf_stratum": stratum,
                "hf_split": split,
                "count": int(len(group)),
                "unique_sample_ids": int(group["sample_id"].nunique()),
                "target_count": np.nan,
                "min_Tmax_K": float(group["Tmax_K"].min()),
                "median_Tmax_K": float(group["Tmax_K"].median()),
                "max_Tmax_K": float(group["Tmax_K"].max()),
            }
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()

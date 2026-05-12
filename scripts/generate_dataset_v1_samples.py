"""Generate the stratified sample table for single-bubble dataset v1."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.single_bubble import build_dataset_v1_samples, summarize_samples


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _deep_merge(base: dict, override: dict) -> dict:
    merged = dict(base)
    for key, value in override.items():
        if key == "inherits":
            continue
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _load_config(path: Path) -> dict:
    cfg = _load_yaml(path)
    inherited = cfg.get("inherits")
    if inherited:
        base = _load_yaml(ROOT / inherited)
        cfg = _deep_merge(base, cfg)
    return cfg


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/single_bubble_dataset_v1.yaml")
    parser.add_argument("--output", default=None)
    parser.add_argument("--summary", default=None)
    args = parser.parse_args()

    cfg = _load_config(ROOT / args.config)
    output_path = ROOT / (args.output or cfg["dataset"]["output_sampling_preview"])
    summary_path = ROOT / (
        args.summary
        or cfg["dataset"]["output_sampling_preview"].replace(".csv", "_sampling_summary.csv")
    )

    samples = build_dataset_v1_samples(cfg)
    summary = summarize_samples(samples)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    samples.to_csv(output_path, index=False)
    summary.to_csv(summary_path, index=False)

    print(f"Wrote {output_path}")
    print(f"Wrote {summary_path}")
    print(samples["stratum"].value_counts().to_string())
    print(samples["split"].value_counts().to_string())


if __name__ == "__main__":
    main()

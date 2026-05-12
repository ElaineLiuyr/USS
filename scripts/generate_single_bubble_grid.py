"""Generate a single-bubble parameter grid from YAML configuration."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.single_bubble.sampling import SingleBubbleSamplingRanges, latin_hypercube_single_bubble


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _load_inherited_config(path: Path) -> dict:
    cfg = _load_yaml(path)
    inherited = cfg.get("inherits")
    if inherited:
        base = _load_yaml(ROOT / inherited)
        return _deep_merge(base, cfg)
    return cfg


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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/single_bubble_low_fidelity.yaml")
    parser.add_argument("--samples", type=int, default=None)
    parser.add_argument("--output", default="data/single_bubble/sampling_preview.csv")
    args = parser.parse_args()

    cfg = _load_inherited_config(ROOT / args.config)
    n_samples = args.samples or int(cfg["run"]["target_sample_count"])
    seed = int(cfg["run"]["seed"])

    temp_range = tuple(float(x) for x in cfg["fluid"]["temperature_K_range"])
    viscosity_nominal = float(cfg["fluid"]["viscosity_Pa_s_nominal"])
    surface_tension_nominal = float(cfg["fluid"]["surface_tension_N_m_nominal"])

    ranges = SingleBubbleSamplingRanges(
        frequency_Hz=tuple(float(x) for x in cfg["ultrasound"]["frequency_Hz_range"]),
        pressure_Pa=tuple(float(x) for x in cfg["ultrasound"]["pressure_Pa_range"]),
        R0_m=tuple(float(x) for x in cfg["bubble"]["R0_m_range"]),
        temperature_K=temp_range,
        viscosity_Pa_s=(0.8 * viscosity_nominal, 1.2 * viscosity_nominal),
        surface_tension_N_m=(0.95 * surface_tension_nominal, 1.05 * surface_tension_nominal),
        gas_saturation=(0.2, 1.0),
    )

    df = latin_hypercube_single_bubble(n_samples=n_samples, ranges=ranges, seed=seed)
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output, index=False)

    print(f"Wrote {output}")
    print(df.describe(include='all').to_string())


if __name__ == "__main__":
    main()

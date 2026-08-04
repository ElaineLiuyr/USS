"""Generate dataset v1 low-fidelity features using CPU SciPy parallel workers."""

from __future__ import annotations

import argparse
import concurrent.futures
import multiprocessing as mp
import sys
import time
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.chemistry.dimensionless_proxies import (  # noqa: E402
    DIMENSIONLESS_PROXY_COLUMNS,
    DimensionlessProxyConfig,
)
from src.models import append_state_priors
from src.single_bubble import FluidProperties, GasProperties, KMState, simulate_keller_miksis


def run_chunk(payload: tuple[list[dict], dict]) -> list[dict]:
    rows, solver_cfg = payload
    output = []
    gas = GasProperties()
    for row in rows:
        state = KMState(
            R0_m=float(row["R0_m"]),
            pressure_amplitude_Pa=float(row["pressure_amplitude_Pa"]),
            frequency_Hz=float(row["frequency_Hz"]),
            cycles=int(solver_cfg["cycles"]),
            points_per_cycle=int(solver_cfg["points_per_cycle"]),
            cycles_to_analyze=int(solver_cfg["cycles_to_analyze"]),
        )
        fluid = FluidProperties(
            viscosity_Pa_s=float(row.get("viscosity_Pa_s", 1.0e-3)),
            surface_tension_N_m=float(row.get("surface_tension_N_m", 0.072)),
            temperature_K=float(row.get("temperature_K", 293.15)),
        )
        solver_kwargs = _solver_kwargs(solver_cfg, state.frequency_Hz)
        try:
            result = simulate_keller_miksis(
                state=state,
                fluid=fluid,
                gas=gas,
                solver_kwargs=solver_kwargs,
            )
            output.append(
                {
                    **row,
                    "failure_flag": result.failure_flag,
                    "failure_reason": result.failure_reason,
                    "solver_message": result.solver_message,
                    "solver_backend": solver_cfg.get("solver_backend_label", "scipy_cpu"),
                    **result.features,
                }
            )
        except Exception as exc:
            output.append(
                {
                    **row,
                    "failure_flag": True,
                    "failure_reason": f"solver_exception:{type(exc).__name__}",
                    "solver_message": str(exc),
                    "solver_backend": solver_cfg.get("solver_backend_label", "scipy_cpu"),
                    **_exception_features(),
                }
            )
    return output


def _exception_features() -> dict[str, float]:
    keys = [
        "Rmax_over_R0",
        "Rmin_over_R0",
        "Tmax_K",
        "max_wall_velocity_m_s",
        "collapse_severity",
        "E_abs_proxy_J",
        "Phi_OH_low",
        "Phi_H2O2_low",
        "Phi_H2O2_bubble_low",
        "Phi_H2O2_recomb_low",
        "Phi_SL_low",
        "Phi_interface_low",
        "Phi_red_low",
        "Phi_consume_low",
        "Phi_collapse_work_low",
    ]
    reference = DimensionlessProxyConfig()
    return (
        {key: float("nan") for key in keys}
        | {key: float("nan") for key in DIMENSIONLESS_PROXY_COLUMNS}
        | {
            "proxy_analyzed_window_s": float("nan"),
            "proxy_reference_radius_m": reference.reference_radius_m,
            "proxy_reference_speed_m_s": reference.reference_speed_m_s,
            "failure": 1.0,
        }
    )


def _solver_kwargs(solver_cfg: dict, frequency_Hz: float) -> dict:
    kwargs = {
        "method": solver_cfg.get("method", "DOP853"),
        "rtol": float(solver_cfg.get("rtol", 1.0e-8)),
        "atol": float(solver_cfg.get("atol", 1.0e-11)),
    }
    if "max_step_period_fraction" in solver_cfg:
        kwargs["max_step"] = (1.0 / frequency_Hz) * float(solver_cfg["max_step_period_fraction"])
    return kwargs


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
        cfg = _deep_merge(_load_yaml(ROOT / inherited), cfg)
    return cfg


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/single_bubble_dataset_v1.yaml")
    parser.add_argument("--input", default=None)
    parser.add_argument("--output", default=None)
    parser.add_argument("--summary", default=None)
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument("--chunk-size", type=int, default=None)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    cfg = _load_config(ROOT / args.config)
    solver_cfg = dict(cfg["solver"])
    solver_cfg["solver_backend_label"] = cfg["outputs"].get("solver_backend_label", "scipy_cpu")

    input_path = ROOT / (args.input or cfg["dataset"]["output_sampling_preview"])
    output_path = ROOT / (args.output or cfg["dataset"]["output_low_fidelity_preview"])
    summary_path = ROOT / (args.summary or cfg["dataset"]["output_summary_preview"])
    workers = int(args.workers or solver_cfg["workers"])
    chunk_size = int(args.chunk_size or solver_cfg["chunk_size"])

    samples = pd.read_csv(input_path)
    if args.limit is not None:
        samples = samples.head(args.limit).copy()

    records = samples.to_dict(orient="records")
    chunks = [records[start : start + chunk_size] for start in range(0, len(records), chunk_size)]
    mp_method = solver_cfg.get("mp_start_method", "fork")
    ctx = mp.get_context(mp_method)

    start_time = time.perf_counter()
    completed_rows = 0
    output_rows: list[dict] = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as executor:
        futures = [executor.submit(run_chunk, (chunk, solver_cfg)) for chunk in chunks]
        for future in concurrent.futures.as_completed(futures):
            chunk_rows = future.result()
            output_rows.extend(chunk_rows)
            completed_rows += len(chunk_rows)
            elapsed = time.perf_counter() - start_time
            rows_per_s = completed_rows / elapsed if elapsed > 0 else 0.0
            print(f"completed {completed_rows}/{len(records)} rows ({rows_per_s:.2f} rows/s)")

    output = pd.DataFrame(output_rows).sort_values("sample_id").reset_index(drop=True)
    if cfg["outputs"].get("append_state_priors", True):
        output = append_state_priors(output)

    elapsed_total = time.perf_counter() - start_time
    summary = summarize_output(output, elapsed_total, workers, chunk_size)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False)
    summary.to_csv(summary_path, index=False)

    print(f"Wrote {output_path}")
    print(f"Wrote {summary_path}")
    print(f"rows={len(output)} failures={int(output['failure_flag'].sum())} elapsed_s={elapsed_total:.3f}")
    print(output["stratum"].value_counts().to_string())
    print(output["pi_phys_dominant_state"].value_counts().to_string())


def summarize_output(
    output: pd.DataFrame,
    elapsed_s: float,
    workers: int,
    chunk_size: int,
) -> pd.DataFrame:
    rows = [
        {
            "summary_type": "overall",
            "stratum": "all",
            "split": "all",
            "state": "all",
            "count": int(len(output)),
            "failures": int(output["failure_flag"].sum()),
            "failure_fraction": float(output["failure_flag"].mean()),
            "elapsed_s": elapsed_s,
            "rows_per_s": len(output) / elapsed_s if elapsed_s > 0 else 0.0,
            "workers": workers,
            "chunk_size": chunk_size,
        }
    ]
    for (stratum, split), group in output.groupby(["stratum", "split"], dropna=False):
        rows.append(
            {
                "summary_type": "stratum_split",
                "stratum": stratum,
                "split": split,
                "state": "all",
                "count": int(len(group)),
                "failures": int(group["failure_flag"].sum()),
                "failure_fraction": float(group["failure_flag"].mean()),
                "elapsed_s": elapsed_s,
                "rows_per_s": len(output) / elapsed_s if elapsed_s > 0 else 0.0,
                "workers": workers,
                "chunk_size": chunk_size,
            }
        )
    if "pi_phys_dominant_state" in output:
        for (stratum, state), group in output.groupby(["stratum", "pi_phys_dominant_state"], dropna=False):
            rows.append(
                {
                    "summary_type": "stratum_state",
                    "stratum": stratum,
                    "split": "all",
                    "state": state,
                    "count": int(len(group)),
                    "failures": int(group["failure_flag"].sum()),
                    "failure_fraction": float(group["failure_flag"].mean()),
                    "elapsed_s": elapsed_s,
                    "rows_per_s": len(output) / elapsed_s if elapsed_s > 0 else 0.0,
                    "workers": workers,
                    "chunk_size": chunk_size,
                }
            )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()

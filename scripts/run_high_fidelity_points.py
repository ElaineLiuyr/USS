"""Run reduced air-chemistry sensitivity on representative single-bubble points."""

from __future__ import annotations

import argparse
import concurrent.futures
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.chemistry.high_fidelity import HighFidelityChemistryParams, compute_high_fidelity_air_chemistry
from src.single_bubble import FluidProperties, GasProperties, KMState, simulate_keller_miksis


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/high_fidelity_points.yaml")
    parser.add_argument("--input", default=None)
    parser.add_argument("--output", default=None)
    parser.add_argument("--failures", default=None)
    parser.add_argument("--summary", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()

    cfg = load_yaml(ROOT / args.config)
    input_path = ROOT / (args.input or cfg["outputs"]["representative_points"])
    output_path = ROOT / (args.output or cfg["outputs"]["high_fidelity_smoke"])
    failures_path = ROOT / (args.failures or cfg["outputs"]["high_fidelity_failures"])
    summary_path = ROOT / (args.summary or cfg["outputs"]["high_fidelity_summary"])
    workers = int(args.workers or cfg["solver"]["workers"])

    points = pd.read_csv(input_path)
    if args.limit is not None:
        points = points.head(args.limit).copy()

    records = points.to_dict(orient="records")
    chunk_size = int(cfg["solver"].get("chunk_size", 4))
    chunks = [records[start : start + chunk_size] for start in range(0, len(records), chunk_size)]

    start = time.perf_counter()
    ctx = mp.get_context(cfg["solver"].get("mp_start_method", "fork"))
    rows: list[dict] = []
    completed = 0
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as executor:
        futures = [executor.submit(run_chunk, chunk, cfg["solver"], cfg["chemistry"]) for chunk in chunks]
        for future in concurrent.futures.as_completed(futures):
            chunk_rows = future.result()
            rows.extend(chunk_rows)
            completed += len(chunk_rows)
            elapsed = time.perf_counter() - start
            print(f"completed {completed}/{len(records)} rows ({completed / elapsed:.2f} rows/s)")

    output = pd.DataFrame(rows).sort_values("sample_id").reset_index(drop=True)
    elapsed_total = time.perf_counter() - start
    summary = summarize(output, elapsed_total, workers, chunk_size)
    failures = output[output["hf_failure_flag"].astype(bool)].copy()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    failures_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False)
    failures.to_csv(failures_path, index=False)
    summary.to_csv(summary_path, index=False)

    print(f"Wrote {output_path}")
    print(f"Wrote {failures_path}")
    print(f"Wrote {summary_path}")
    print(f"rows={len(output)} hf_failures={len(failures)} elapsed_s={elapsed_total:.3f}")


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def run_chunk(rows: list[dict], solver_cfg: dict, chemistry_cfg: dict) -> list[dict]:
    return [run_one(row, solver_cfg, chemistry_cfg) for row in rows]


def run_one(row: dict, solver_cfg: dict, chemistry_cfg: dict) -> dict:
    gas = GasProperties(name=str(row.get("gas", "air")))
    fluid = FluidProperties(
        viscosity_Pa_s=float(row.get("viscosity_Pa_s", 1.0e-3)),
        surface_tension_N_m=float(row.get("surface_tension_N_m", 0.072)),
        temperature_K=float(row.get("temperature_K", 293.15)),
    )
    state = KMState(
        R0_m=float(row["R0_m"]),
        pressure_amplitude_Pa=float(row["pressure_amplitude_Pa"]),
        frequency_Hz=float(row["frequency_Hz"]),
        cycles=int(solver_cfg["cycles"]),
        points_per_cycle=int(solver_cfg["points_per_cycle"]),
        cycles_to_analyze=int(solver_cfg["cycles_to_analyze"]),
    )
    solver_kwargs = {
        "method": solver_cfg.get("method", "DOP853"),
        "rtol": float(solver_cfg.get("rtol", 1.0e-7)),
        "atol": float(solver_cfg.get("atol", 1.0e-10)),
        "max_step": (1.0 / state.frequency_Hz) * float(solver_cfg.get("max_step_period_fraction", 0.02)),
    }
    try:
        km = simulate_keller_miksis(state=state, fluid=fluid, gas=gas, solver_kwargs=solver_kwargs)
        if km.failure_flag:
            hf = chemistry_failure_from_km(km.failure_reason, km.solver_message)
        else:
            params = HighFidelityChemistryParams(
                active_temperature_K=float(chemistry_cfg.get("active_temperature_K", 900.0)),
                max_active_points=int(chemistry_cfg.get("max_active_points", 900)),
                rtol=float(chemistry_cfg.get("rtol", 1.0e-6)),
                atol=float(chemistry_cfg.get("atol", 1.0e-12)),
                max_step_fraction=float(chemistry_cfg.get("max_step_fraction", 0.02)),
            )
            hf = compute_high_fidelity_air_chemistry(
                t_s=km.t_s,
                R_m=km.R_m,
                Rdot_m_s=km.Rdot_m_s,
                R0_m=state.R0_m,
                fluid=fluid,
                gas=gas,
                params=params,
            )
        out = {
            **row,
            "hf_km_failure_flag": km.failure_flag,
            "hf_km_failure_reason": km.failure_reason,
            "hf_km_solver_message": km.solver_message,
            **{f"hf_km_{key}": value for key, value in km.features.items()},
            **hf,
        }
    except Exception as exc:
        out = {**row, **chemistry_failure_from_km(f"runner_exception:{type(exc).__name__}", str(exc))}
    return add_residuals(out)


def chemistry_failure_from_km(reason: str, message: str) -> dict[str, object]:
    return {
        "hf_failure_flag": True,
        "hf_failure_reason": f"km_{reason}",
        "hf_solver_message": message,
        "hf_n_steps": 0,
        "hf_active_window_s": np.nan,
        "hf_Tmax_window_K": np.nan,
        "hf_pmax_window_Pa": np.nan,
        "Phi_OH_high": np.nan,
        "Phi_H2O2_high": np.nan,
        "Phi_O_high": np.nan,
        "Phi_HO2_high": np.nan,
        "Phi_NOx_high": np.nan,
        "Phi_red_high": np.nan,
        "Phi_consume_high": np.nan,
    }


def add_residuals(row: dict) -> dict:
    eps = 1.0e-300
    for low_name, high_name, residual_name in [
        ("Phi_OH_low", "Phi_OH_high", "Delta_log10_OH_high_minus_low"),
        ("Phi_H2O2_low", "Phi_H2O2_high", "Delta_log10_H2O2_high_minus_low"),
        ("Phi_red_low", "Phi_red_high", "Delta_log10_red_high_minus_low"),
        ("Phi_consume_low", "Phi_consume_high", "Delta_log10_consume_high_minus_low"),
    ]:
        low = float(row.get(low_name, np.nan))
        high = float(row.get(high_name, np.nan))
        if np.isfinite(low) and np.isfinite(high):
            row[residual_name] = float(np.log10(max(high, eps)) - np.log10(max(low, eps)))
        else:
            row[residual_name] = np.nan
    return row


def summarize(output: pd.DataFrame, elapsed_s: float, workers: int, chunk_size: int) -> pd.DataFrame:
    rows = [
        {
            "summary_type": "overall",
            "hf_stratum": "all",
            "count": int(len(output)),
            "hf_failures": int(output["hf_failure_flag"].sum()),
            "hf_failure_fraction": float(output["hf_failure_flag"].mean()),
            "inactive_fraction": float(output["hf_failure_reason"].eq("inactive_temperature_window").mean()),
            "elapsed_s": elapsed_s,
            "rows_per_s": len(output) / elapsed_s if elapsed_s > 0 else np.nan,
            "workers": workers,
            "chunk_size": chunk_size,
            "median_delta_log10_OH": float(output["Delta_log10_OH_high_minus_low"].median(skipna=True)),
            "median_delta_log10_H2O2": float(output["Delta_log10_H2O2_high_minus_low"].median(skipna=True)),
        }
    ]
    for stratum, group in output.groupby("hf_stratum", dropna=False):
        rows.append(
            {
                "summary_type": "stratum",
                "hf_stratum": stratum,
                "count": int(len(group)),
                "hf_failures": int(group["hf_failure_flag"].sum()),
                "hf_failure_fraction": float(group["hf_failure_flag"].mean()),
                "inactive_fraction": float(group["hf_failure_reason"].eq("inactive_temperature_window").mean()),
                "elapsed_s": np.nan,
                "rows_per_s": np.nan,
                "workers": workers,
                "chunk_size": chunk_size,
                "median_delta_log10_OH": float(group["Delta_log10_OH_high_minus_low"].median(skipna=True)),
                "median_delta_log10_H2O2": float(group["Delta_log10_H2O2_high_minus_low"].median(skipna=True)),
            }
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()

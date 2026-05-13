"""Analyze low-vs-residual-corrected phase-map peak shifts."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
OBS = {
    "OH": ("Phi_OH_low", "Phi_OH_corrected"),
    "H2O2": ("Phi_H2O2_low", "Phi_H2O2_corrected"),
}
EPS = 1.0e-300


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/residual_correction_v0.yaml")
    parser.add_argument("--outdir", default="results/ablations/no_hf_correction")
    args = parser.parse_args()

    cfg = load_yaml(ROOT / args.config)
    phase = pd.read_csv(ROOT / cfg["outputs"]["corrected_phase_maps"])
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)

    peaks = peak_shift_table(phase)
    summary = summarize(peaks)
    peaks.to_csv(outdir / "phase_map_peak_shift.csv", index=False)
    summary.to_csv(outdir / "phase_map_peak_shift_summary.csv", index=False)
    write_summary(outdir / "phase_map_peak_shift.md", peaks, summary)
    print(f"Wrote {outdir / 'phase_map_peak_shift.md'}")


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def peak_shift_table(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    groups = [("global", "all", frame)]
    groups.extend((("frequency", f"{frequency:g}", group) for frequency, group in frame.groupby("frequency_Hz")))
    for group_type, label, group in groups:
        for obs, (low_col, corrected_col) in OBS.items():
            low_peak = peak_row(group, low_col)
            corrected_peak = peak_row(group, corrected_col)
            rows.append(
                {
                    "group_type": group_type,
                    "label": label,
                    "observable": obs,
                    "low_peak_frequency_Hz": low_peak["frequency_Hz"],
                    "low_peak_R0_um": low_peak["R0_m"] * 1.0e6,
                    "low_peak_pressure_MPa": low_peak["pressure_amplitude_Pa"] / 1.0e6,
                    "low_peak_log10_value": low_peak[f"log10_{low_col}"],
                    "corrected_peak_frequency_Hz": corrected_peak["frequency_Hz"],
                    "corrected_peak_R0_um": corrected_peak["R0_m"] * 1.0e6,
                    "corrected_peak_pressure_MPa": corrected_peak["pressure_amplitude_Pa"] / 1.0e6,
                    "corrected_peak_log10_value": corrected_peak[f"log10_{corrected_col}"],
                    "peak_R0_ratio_corrected_over_low": corrected_peak["R0_m"] / low_peak["R0_m"],
                    "peak_pressure_shift_MPa": corrected_peak["pressure_amplitude_Pa"] / 1.0e6 - low_peak["pressure_amplitude_Pa"] / 1.0e6,
                    "peak_frequency_shift_Hz": corrected_peak["frequency_Hz"] - low_peak["frequency_Hz"],
                    "same_peak_location": bool(
                        np.isclose(corrected_peak["R0_m"], low_peak["R0_m"])
                        and np.isclose(corrected_peak["pressure_amplitude_Pa"], low_peak["pressure_amplitude_Pa"])
                        and np.isclose(corrected_peak["frequency_Hz"], low_peak["frequency_Hz"])
                    ),
                }
            )
    return pd.DataFrame(rows)


def peak_row(group: pd.DataFrame, column: str) -> pd.Series:
    work = group.copy()
    log_col = f"log10_{column}"
    work[log_col] = np.log10(np.clip(pd.to_numeric(work[column], errors="coerce"), EPS, None))
    return work.loc[work[log_col].idxmax()]


def summarize(peaks: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for obs, group in peaks.groupby("observable"):
        freq_rows = group[group["group_type"].eq("frequency")]
        rows.append(
            {
                "observable": obs,
                "frequency_groups": int(len(freq_rows)),
                "changed_peak_location_fraction": float((~freq_rows["same_peak_location"]).mean()),
                "median_peak_R0_ratio_corrected_over_low": float(freq_rows["peak_R0_ratio_corrected_over_low"].median()),
                "median_abs_peak_pressure_shift_MPa": float(freq_rows["peak_pressure_shift_MPa"].abs().median()),
                "global_same_peak_location": bool(group[group["group_type"].eq("global")]["same_peak_location"].iloc[0]),
            }
        )
    return pd.DataFrame(rows)


def write_summary(path: Path, peaks: pd.DataFrame, summary: pd.DataFrame) -> None:
    lines = [
        "# No-HF Correction Phase-Map Peak Shift",
        "",
        "This paired diagnostic compares low-fidelity phase-map peaks against residual-corrected phase-map peaks. It is the current no-HF correction ablation at the single-bubble phase-map level.",
        "",
        "## Summary",
        "",
        summary.to_markdown(index=False),
        "",
        "## Peak Table",
        "",
        peaks.to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "- A changed peak location indicates that reduced-chemistry residual correction can alter the predicted optimum region.",
        "- This diagnostic is still based on reduced air-chemistry v0 targets and should be reported as mechanism sensitivity rather than calibrated optimum prediction.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

"""Build the RSC 2025 literature data package from article/ESI artifacts."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

FREQUENCIES_KHZ = [22, 44, 98, 128, 200, 400, 500, 760, 1000, 2000]
VOLUMES_ML = [200, 300, 400]
POWERS_W = [10, 20, 30, 40]
DOI = "10.1039/D5MR00006H"
SOURCE_ID = "zhu_2025_rsc_correlation"
ARTICLE_URL = "https://pubs.rsc.org/en/content/articlehtml/2025/mr/d5mr00006h"
ESI_URL = "https://www.rsc.org/suppdata/d5/mr/d5mr00006h/d5mr00006h1.pdf"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--esi-text",
        default="docs/references/text/2025_Zhu_RSC_Mechanochem_ESI_d5mr00006h1.txt",
    )
    parser.add_argument("--output", default="data/literature/rsc_2025.csv")
    parser.add_argument("--summary", default="data/literature/extracted/rsc_2025_data_closure_summary.csv")
    parser.add_argument("--doc", default="docs/literature_rsc_2025_data_closure.md")
    args = parser.parse_args()

    text_path = ROOT / args.esi_text
    if not text_path.exists():
        raise FileNotFoundError(f"Missing ESI text file: {text_path}")
    text = text_path.read_text(encoding="utf-8")

    tables = {
        "SL_ASA": parse_table(text, "Table S3", "Table S4"),
        "SL_Peff_pct": parse_table(text, "Table S4", "Table S5"),
        "SCL_ASA": parse_table(text, "Table S5", "Table S6"),
        "SCL_Peff_pct": parse_table(text, "Table S6", None),
    }
    frame = build_wide_frame(tables)
    summary = build_summary(frame)

    output_path = ROOT / args.output
    summary_path = ROOT / args.summary
    doc_path = ROOT / args.doc
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output_path, index=False)
    summary.to_csv(summary_path, index=False)
    write_doc(doc_path, output_path, summary_path, summary)

    print(f"Wrote {output_path}")
    print(f"Wrote {summary_path}")
    print(f"Wrote {doc_path}")
    print(summary.to_string(index=False))


def parse_table(text: str, start_marker: str, end_marker: str | None) -> pd.DataFrame:
    start = text.index(start_marker)
    end = text.index(end_marker, start) if end_marker else len(text)
    section = text[start:end]
    data_lines = [line for line in section.splitlines() if re.match(r"\s*(10|20|30|40)\s+W\s+", line)]
    if len(data_lines) != len(VOLUMES_ML) * len(POWERS_W):
        raise ValueError(f"{start_marker}: expected 12 data lines, found {len(data_lines)}")

    rows = []
    for idx, line in enumerate(data_lines):
        volume_mL = VOLUMES_ML[idx // len(POWERS_W)]
        power_match = re.match(r"\s*(?P<power>10|20|30|40)\s+W\s+(?P<rest>.*)$", line)
        if not power_match:
            raise ValueError(f"Could not parse power line: {line}")
        power_W = int(power_match.group("power"))
        pairs = parse_value_pairs(power_match.group("rest"))
        if len(pairs) != len(FREQUENCIES_KHZ):
            raise ValueError(
                f"{start_marker}: expected {len(FREQUENCIES_KHZ)} values for {volume_mL} ml {power_W} W, "
                f"found {len(pairs)}: {line}"
            )
        for frequency_kHz, (mean, sd) in zip(FREQUENCIES_KHZ, pairs):
            rows.append(
                {
                    "volume_mL": volume_mL,
                    "power_W": power_W,
                    "frequency_kHz": frequency_kHz,
                    "mean": mean,
                    "sd": sd,
                }
            )
    return pd.DataFrame(rows)


def parse_value_pairs(text: str) -> list[tuple[float, float]]:
    cleaned = text.replace("−", "-")
    cleaned = cleaned.replace(" ±", "±").replace("± ", "±")
    pairs = []
    for mean_text, sd_text in re.findall(r"(\d+(?:\.\d*)?|\.\d+)\s*±\s*(\d+(?:\.\d*)?|\.\d+)", cleaned):
        sd = parse_float(sd_text)
        if sd_text == "0606":
            sd = 0.06
        pairs.append((parse_float(mean_text), sd))
    return pairs


def parse_float(value: str) -> float:
    if value.startswith("."):
        value = f"0{value}"
    return float(value)


def build_wide_frame(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    base = None
    keys = ["volume_mL", "power_W", "frequency_kHz"]
    for name, table in tables.items():
        renamed = table.rename(columns={"mean": f"{name}_mean", "sd": f"{name}_sd"})
        base = renamed if base is None else base.merge(renamed, on=keys, how="outer")
    if base is None:
        raise ValueError("No tables parsed")

    frame = base.sort_values(["volume_mL", "power_W", "frequency_kHz"]).reset_index(drop=True)
    frame.insert(0, "source_id", SOURCE_ID)
    frame.insert(1, "doi", DOI)
    frame.insert(
        2,
        "setting_id",
        [
            f"rsc2025_{int(row.volume_mL)}mL_{int(row.power_W)}W_{int(row.frequency_kHz)}kHz"
            for row in frame.itertuples(index=False)
        ],
    )
    frame["frequency_Hz"] = frame["frequency_kHz"] * 1000.0
    frame["power_density_W_L"] = frame["power_W"] / (frame["volume_mL"] / 1000.0)
    frame["SL_raw"] = frame["SL_ASA_mean"]
    frame["SCL_raw"] = frame["SCL_ASA_mean"]
    frame["KI_I3_raw"] = pd.NA
    frame["ROS_raw"] = pd.NA
    frame["H2O2_raw"] = pd.NA
    frame["source_figure"] = "ESI Tables S3-S6; article Fig. 15 correlations for KI/H2O2/ROS"
    frame["source_page_image"] = (
        "docs/references/pdfs/2025_Zhu_RSC_Mechanochem_ESI_d5mr00006h1.pdf; "
        "docs/references/figures/rsc_2025/page-14.png"
    )
    frame["extraction_method"] = "ESI table text extraction via pdftotext; reported correlation matrix transcribed separately"
    frame["extraction_status"] = "SL_SCL_setting_level_complete; KI_H2O2_ROS_raw_not_public_in_ESI"
    frame["notes"] = (
        "SL/SCL values are exact ESI table means/sd for ASA and Peff. "
        "KI/I3, H2O2, and total ROS are used through reported Fig.15 correlations, not as setting-level raw values."
    )
    columns = [
        "source_id",
        "doi",
        "setting_id",
        "frequency_Hz",
        "frequency_kHz",
        "power_W",
        "volume_mL",
        "power_density_W_L",
        "SL_raw",
        "SCL_raw",
        "KI_I3_raw",
        "ROS_raw",
        "H2O2_raw",
        "SL_ASA_mean",
        "SL_ASA_sd",
        "SL_Peff_pct_mean",
        "SL_Peff_pct_sd",
        "SCL_ASA_mean",
        "SCL_ASA_sd",
        "SCL_Peff_pct_mean",
        "SCL_Peff_pct_sd",
        "source_figure",
        "source_page_image",
        "extraction_method",
        "extraction_status",
        "notes",
    ]
    return frame[columns]


def build_summary(frame: pd.DataFrame) -> pd.DataFrame:
    rows = [
        {"metric": "setting_rows", "value": len(frame), "notes": "3 volumes x 4 powers x 10 frequencies from ESI SL/SCL tables."},
        {"metric": "sl_scl_complete_rows", "value": int(frame[["SL_raw", "SCL_raw"]].notna().all(axis=1).sum()), "notes": "Rows with setting-level SL and SCL ASA values."},
        {"metric": "dosimetry_setting_level_rows", "value": 0, "notes": "KI/H2O2/ROS raw setting-level data are not published in ESI; Fig.12 is graphical only."},
        {"metric": "reported_correlation_rows", "value": 20, "notes": "Pearson and Spearman values transcribed in data/literature/extracted/rsc_2025_reported_correlations.csv."},
        {"metric": "middle_frequency_peak_support", "value": int((frame["frequency_kHz"].between(200, 760)).sum()), "notes": "Rows in RSC middle-frequency band 200-760 kHz."},
    ]
    for observable in ["SL_raw", "SCL_raw", "SL_Peff_pct_mean", "SCL_Peff_pct_mean"]:
        rows.append(
            {
                "metric": f"{observable}_max",
                "value": float(frame[observable].max()),
                "notes": f"Maximum {observable} in extracted ESI setting-level table.",
            }
        )
    return pd.DataFrame(rows)


def write_doc(path: Path, output_path: Path, summary_path: Path, summary: pd.DataFrame) -> None:
    lines = [
        "# RSC 2025 Data Closure",
        "",
        "## What Was Closed",
        "",
        "- Downloaded the official RSC ESI PDF for DOI `10.1039/D5MR00006H`.",
        "- Extracted ESI Tables S3-S6 into a setting-level SL/SCL table.",
        "- Kept KI/I3-, H2O2, and total ROS at the reported-correlation level because the ESI does not publish setting-level raw dosimetry values.",
        "",
        "## Outputs",
        "",
        f"- Setting-level SL/SCL table: `{output_path.relative_to(ROOT)}`.",
        f"- Closure summary: `{summary_path.relative_to(ROOT)}`.",
        "- Reported multi-observable correlation table: `data/literature/extracted/rsc_2025_reported_correlations.csv`.",
        "",
        "## Source Scope",
        "",
        f"- Article: {ARTICLE_URL}",
        f"- ESI: {ESI_URL}",
        "",
        "## Summary",
        "",
        summary.to_markdown(index=False),
        "",
        "## Use In This Project",
        "",
        "Use `data/literature/rsc_2025.csv` for setting-level SL/SCL trend context only. Use `data/literature/extracted/rsc_2025_reported_correlations.csv` for the multi-observable RSC model-checking in Figure 7. Do not claim that full setting-level KI/H2O2/ROS raw data have been extracted.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())

"""Crop literature figures used for manual digitization.

The coordinates are intentionally stored here as a small, auditable extraction
prep step. The output crops are working assets for data extraction, not final
derived data.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from PIL import Image


@dataclass(frozen=True)
class CropSpec:
    target_id: str
    source_id: str
    figure: str
    source_image: Path
    crop_box: tuple[int, int, int, int] | None
    output_image: Path
    notes: str


CROPS: tuple[CropSpec, ...] = (
    CropSpec(
        "kanthale_2008_fig1_sl",
        "kanthale_2008_frequency_power",
        "Fig. 1",
        Path("docs/references/figures/kanthale_2008/online/gr1.jpg"),
        None,
        Path("data/literature/digitization_crops/kanthale_2008_fig1_sl.jpg"),
        "Online ScienceDirect figure image; local PDF page extraction is incomplete.",
    ),
    CropSpec(
        "kanthale_2008_fig2_h2o2",
        "kanthale_2008_frequency_power",
        "Fig. 2",
        Path("docs/references/figures/kanthale_2008/online/gr2.jpg"),
        None,
        Path("data/literature/digitization_crops/kanthale_2008_fig2_h2o2.jpg"),
        "Online ScienceDirect figure image; local PDF page extraction is incomplete.",
    ),
    CropSpec(
        "rsc_2025_fig8_sl",
        "zhu_2025_rsc_correlation",
        "Fig. 8",
        Path("docs/references/figures/rsc_2025/page-09.png"),
        (120, 180, 1530, 1680),
        Path("data/literature/digitization_crops/rsc_2025_fig8_sl.png"),
        "Bubble plot for SL intensity across frequency, power, and volume.",
    ),
    CropSpec(
        "rsc_2025_fig9_scl",
        "zhu_2025_rsc_correlation",
        "Fig. 9",
        Path("docs/references/figures/rsc_2025/page-10.png"),
        (120, 160, 1530, 1680),
        Path("data/literature/digitization_crops/rsc_2025_fig9_scl.png"),
        "Bubble plot for SCL intensity across frequency, power, and volume.",
    ),
    CropSpec(
        "rsc_2025_fig13_h2o2_fraction",
        "zhu_2025_rsc_correlation",
        "Fig. 13",
        Path("docs/references/figures/rsc_2025/page-13.png"),
        (80, 130, 1550, 1050),
        Path("data/literature/digitization_crops/rsc_2025_fig13_h2o2_fraction.png"),
        "H2O2 proportion of total ROS yield across frequency and volume.",
    ),
    CropSpec(
        "rsc_2025_fig14_ros_height",
        "zhu_2025_rsc_correlation",
        "Fig. 14",
        Path("docs/references/figures/rsc_2025/page-13.png"),
        (90, 1080, 830, 1640),
        Path("data/literature/digitization_crops/rsc_2025_fig14_ros_height.png"),
        "Total ROS yield vs liquid height at same power density.",
    ),
    CropSpec(
        "rsc_2025_fig15_corr",
        "zhu_2025_rsc_correlation",
        "Fig. 15",
        Path("docs/references/figures/rsc_2025/page-14.png"),
        (280, 170, 1330, 980),
        Path("data/literature/digitization_crops/rsc_2025_fig15_corr.png"),
        "Correlation matrix; values are also manually transcribed to CSV.",
    ),
    CropSpec(
        "juretic_2015_fig4_small_batch",
        "juretic_2015_batch_flow",
        "Fig. 4",
        Path("docs/references/figures/juretic_2015/page-2.png"),
        (900, 1520, 1510, 2140),
        Path("data/literature/digitization_crops/juretic_2015_fig4_small_batch.png"),
        "Small batch 2-HTA concentration vs amplitude and sonication time.",
    ),
    CropSpec(
        "juretic_2015_fig5_large_batch",
        "juretic_2015_batch_flow",
        "Fig. 5",
        Path("docs/references/figures/juretic_2015/page-3.png"),
        (80, 120, 760, 720),
        Path("data/literature/digitization_crops/juretic_2015_fig5_large_batch.png"),
        "Large batch 2-HTA concentration vs amplitude and sonication time.",
    ),
    CropSpec(
        "juretic_2015_fig6_flow",
        "juretic_2015_batch_flow",
        "Fig. 6",
        Path("docs/references/figures/juretic_2015/page-3.png"),
        (90, 760, 760, 1350),
        Path("data/literature/digitization_crops/juretic_2015_fig6_flow.png"),
        "Continuous-flow 2-HTA concentration vs amplitude and flow rate.",
    ),
    CropSpec(
        "juretic_2015_fig9_batch_flow_energy",
        "juretic_2015_batch_flow",
        "Fig. 9",
        Path("docs/references/figures/juretic_2015/page-5.png"),
        (90, 1290, 770, 2040),
        Path("data/literature/digitization_crops/juretic_2015_fig9_batch_flow_energy.png"),
        "Batch vs continuous OH formation as a function of ultrasonic energy densities.",
    ),
    CropSpec(
        "juretic_2015_fig10_energy_ratio",
        "juretic_2015_batch_flow",
        "Fig. 10",
        Path("docs/references/figures/juretic_2015/page-5.png"),
        (880, 100, 1510, 770),
        Path("data/literature/digitization_crops/juretic_2015_fig10_energy_ratio.png"),
        "OH-to-energy ratio as a function of amplitude for batch and flow systems.",
    ),
)


def crop_or_copy(spec: CropSpec) -> None:
    if not spec.source_image.exists():
        raise FileNotFoundError(spec.source_image)

    with Image.open(spec.source_image) as image:
        image = image.convert("RGB")
        if spec.crop_box is None:
            output = image
        else:
            output = image.crop(spec.crop_box)
        spec.output_image.parent.mkdir(parents=True, exist_ok=True)
        output.save(spec.output_image)


def write_manifest(path: Path, specs: tuple[CropSpec, ...]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "target_id",
                "source_id",
                "figure",
                "source_image",
                "crop_box",
                "output_image",
                "notes",
            ],
        )
        writer.writeheader()
        for spec in specs:
            writer.writerow(
                {
                    "target_id": spec.target_id,
                    "source_id": spec.source_id,
                    "figure": spec.figure,
                    "source_image": spec.source_image,
                    "crop_box": spec.crop_box or "full_image",
                    "output_image": spec.output_image,
                    "notes": spec.notes,
                }
            )


def main() -> None:
    for spec in CROPS:
        crop_or_copy(spec)
        print(spec.output_image)
    write_manifest(Path("data/literature/digitization_crops_manifest.csv"), CROPS)


if __name__ == "__main__":
    main()

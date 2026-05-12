"""Fill normalized SL and H2O2 columns in the Kanthale 2008 extraction CSV."""

from __future__ import annotations

import csv
from pathlib import Path


INPUT = Path("data/literature/kanthale_2008.csv")


def as_float(value: str) -> float | None:
    if value == "":
        return None
    return float(value)


def main() -> None:
    with INPUT.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        fieldnames = reader.fieldnames

    if fieldnames is None:
        raise RuntimeError("CSV has no header")

    max_sl = max(as_float(row["SL_raw"]) or 0.0 for row in rows)
    max_h2o2 = max(as_float(row["H2O2_raw"]) or 0.0 for row in rows)

    for row in rows:
        sl = as_float(row["SL_raw"])
        h2o2 = as_float(row["H2O2_raw"])
        if sl is not None and max_sl > 0:
            row["SL_norm"] = f"{sl / max_sl:.6f}"
        if h2o2 is not None and max_h2o2 > 0:
            row["H2O2_norm"] = f"{h2o2 / max_h2o2:.6f}"

    with INPUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"rows={len(rows)} max_sl={max_sl} max_h2o2={max_h2o2}")


if __name__ == "__main__":
    main()

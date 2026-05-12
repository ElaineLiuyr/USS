# 2026-05-11 Digitization Prep and Kanthale Extraction

## What Was Done

1. Generated page-level contact sheets for the three validation PDFs.
2. Found that the local Kanthale 2008 PDF is malformed for page extraction: the figure pages are missing/repeated in converted output.
3. Retrieved Kanthale 2008 article figure images from the Elsevier image endpoint and saved them locally.
4. Corrected `data/literature/digitization_targets.csv` so each target points to the right page or figure image.
5. Cropped the key RSC 2025 and Juretic 2015 figures into `data/literature/digitization_crops/`.
6. Replaced the partial RSC 2025 correlation CSV with the complete Fig. 15 matrix values.
7. Added approximate visual digitization for Kanthale Fig. 1 and Fig. 2 into `data/literature/kanthale_2008.csv`, including normalized columns.

## Results

* `data/literature/kanthale_2008.csv` now has 44 approximate points:
  * 22 SL points from Fig. 1.
  * 22 H2O2 points from Fig. 2.
* `data/literature/extracted/rsc_2025_reported_correlations.csv` now has 20 rows:
  * 10 observable pairs.
  * Pearson `r` and Spearman `rho` for each pair.
* `data/literature/digitization_crops_manifest.csv` records all crop paths and source images.

## Notes

The Kanthale values are marked as `visual_digitization_approx`. They are adequate for preliminary normalized trend checks, but should be replaced with WebPlotDigitizer exports if exact point-level reproduction is required.

# Literature Digitization Preparation

This document records the current state of figure localization and extraction assets for the three external model-checking studies.

## Outputs

* Contact sheets for PDF pages:
  * `docs/references/figures/contact_sheets/kanthale_2008_contact.png`
  * `docs/references/figures/contact_sheets/rsc_2025_contact.png`
  * `docs/references/figures/contact_sheets/juretic_2015_contact.png`
* Cropped working images for digitization:
  * `data/literature/digitization_crops/`
  * `data/literature/digitization_crops_manifest.csv`
  * `data/literature/digitization_crops/contact/digitization_crops_contact.png`
* Corrected digitization target registry:
  * `data/literature/digitization_targets.csv`

## Kanthale 2008

The local ScienceDirect PDF is malformed for extraction: page conversion repeats the end pages and does not expose the figure pages. The figure images were therefore obtained from Elsevier's article image endpoint and saved under:

* `docs/references/figures/kanthale_2008/online/gr1.jpg`: SL intensity vs acoustic power.
* `docs/references/figures/kanthale_2008/online/gr2.jpg`: H2O2 yield vs acoustic power.
* `docs/references/figures/kanthale_2008/online/gr3.jpg`: Tmax vs acoustic power.
* `docs/references/figures/kanthale_2008/online/gr4.jpg`: R/R0 time trace.

The current `data/literature/kanthale_2008.csv` contains approximate visual digitization of Fig. 1 and Fig. 2. These values are suitable for preliminary normalized-trend checks, not final archival data. If final accuracy becomes critical, replace them with WebPlotDigitizer point exports from the same figure images.

## RSC 2025

Corrected page targets:

* Fig. 8: `docs/references/figures/rsc_2025/page-09.png`
* Fig. 9: `docs/references/figures/rsc_2025/page-10.png`
* Fig. 13 and Fig. 14: `docs/references/figures/rsc_2025/page-13.png`
* Fig. 15: `docs/references/figures/rsc_2025/page-14.png`

The Fig. 15 correlation matrix has been transcribed to `data/literature/extracted/rsc_2025_reported_correlations.csv`. In Fig. 15, the lower triangle is Pearson `r` and the upper triangle is Spearman `rho`.

## Juretic 2015

Corrected page targets:

* Fig. 4: `docs/references/figures/juretic_2015/page-2.png`
* Fig. 5 and Fig. 6: `docs/references/figures/juretic_2015/page-3.png`
* Fig. 9 and Fig. 10: `docs/references/figures/juretic_2015/page-5.png`

Table 1 has already been extracted to `data/literature/extracted/juretic_2015_table1_gas_sparging_rates.csv`.

## Remaining Work

* Digitize RSC 2025 Fig. 8, Fig. 9, Fig. 13 and Fig. 14 if curve/bubble-level comparisons are needed.
* Digitize Juretic 2015 Fig. 4, Fig. 5, Fig. 6, Fig. 9 and Fig. 10 for batch/flow model checking.
* Optionally replace Kanthale 2008 approximate values with point-level WebPlotDigitizer exports.

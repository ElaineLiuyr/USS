# 2026-05-14 Reference Expansion and BibTeX Management

## What Was Done

- Expanded `docs/references/references.bib` from 12 to 37 entries.
- Added BibTeX entries for:
  - Keller--Miksis and compressible bubble dynamics;
  - bubbly-liquid attenuation and cavitation shielding;
  - sonochemistry and sonoluminescence hot-spot/plasma foundations;
  - OH/TA, KI, H2O2 and general sonochemical dosimetry;
  - frequency, power, reactor-geometry and multi-frequency sonochemistry studies;
  - active bubble population and cluster-scale chemical activity precedents.
- Added LaTeX citations in Introduction, Methods and Discussion so all 37 BibTeX entries are used by the manuscript bibliography.
- Clarified in `docs/references/README.md` that `literature_manifest.csv` tracks downloaded/core PDFs, while `references.bib` is the full manuscript bibliography.

## Result

- `references.bib` now contains 37 managed BibTeX records.
- The manuscript now cites 37 unique keys.
- The added references strengthen coverage for the reviewer concern that the bibliography was too narrow for an Ultrasonics Sonochemistry modeling paper.

## Main Reference Categories

| Category | Representative keys |
|---|---|
| Bubble dynamics | `keller1980largeAmplitude`, `prosperetti1986compressibleBubble` |
| Bubbly attenuation / shielding | `commander1989bubblyLiquids`, `louisnard2012propagationPartI`, `louisnard2012propagationPartII` |
| Sonochemistry / SL foundations | `suslick1990sonochemistry`, `suslick1990origin`, `suslick1999chemicalConsequences`, `didenko1999hotSpot`, `flannigan2005plasma`, `brenner2002singleBubbleSL` |
| Vapor and chemistry sensitivity | `storey2000waterVapor`, `kalmar2022chemicalMechanisms`, `kerboua2021frequencyScaling` |
| Dosimetry | `koda2003standardMethod`, `iida2005dosimetry`, `mason1994terephthalate`, `fang1996terephthalatePartI`, `mark1998terephthalatePartII`, `price1997medicalUltrasoundTA` |
| Frequency / reactor effects | `hua1997advancedOxidation`, `beckett2001frequencyImpact`, `kanthale2008frequencyPower`, `zare2023dualFrequencyParacetamol`, `wong2023convergingOH` |
| Population / cluster context | `ashokkumar2011characterization`, `merouani2013activeBubbleSize`, `merouani2015activeBubbles`, `dehane2022numberDensity`, `fattahi2024clusterActivity` |


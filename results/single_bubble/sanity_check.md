# Keller-Miksis Sanity Check

This run verifies that the baseline solver produces finite radius traces and summary features.

Figure: `figures/draft/km_sanity_radius_traces.png`

Summary CSV: `results/single_bubble/sanity_check_summary.csv`

| case | failure | Rmax/R0 | Rmin/R0 | Tmax K | max wall velocity m/s | E_abs proxy J |
|---|---:|---:|---:|---:|---:|---:|
| case_1 | False | 1.234 | 0.8818 | 340.9 | 1.666 | 8.1174e-13 |
| case_2 | False | 2.677 | 0.1682 | 2489 | 205.2 | 5.2852e-10 |
| case_3 | False | 4.578 | 0.3434 | 1057 | 254.2 | 7.5272e-09 |

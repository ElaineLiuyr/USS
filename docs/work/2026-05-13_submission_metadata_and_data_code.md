# Submission Metadata and Data/Code Availability

Date: 2026-05-13

## What Was Done

- Replaced the LaTeX author placeholder with `Yirong Liu`.
- Replaced the affiliation placeholder with `School of Medical Imaging, Hebei Medical University`, `Shijiazhuang`, `China`.
- Confirmed Figure 1 was not in the main LaTeX draft and inserted it into the Methods study-design section.
- Updated the declaration sections:
  - CRediT authorship contribution statement;
  - Funding;
  - Declaration of competing interest;
  - Declaration of generative AI and AI-assisted technologies;
  - Data and code availability;
  - Acknowledgements.
- Created `docs/data_code_availability.md` for repository/archive preparation.

## Result

- `manuscript/elsarticle/labp_manuscript.tex` now contains Fig. 1 via `Fig1_framework_v1.png` and label `fig:framework`.
- The compiled PDF is `manuscript/elsarticle/labp_manuscript.pdf`.
- Data/code availability is documented as a release plan with:
  - repository scope;
  - data categories;
  - frozen artifacts needed for artifact-mode reproduction;
  - suggested archive layout;
  - manuscript statement;
  - license/DOI placeholders;
  - pre-release checklist.

## Verification

- Ran:

```bash
cd manuscript/elsarticle
pdflatex -interaction=nonstopmode labp_manuscript.tex
bibtex labp_manuscript
pdflatex -interaction=nonstopmode labp_manuscript.tex
pdflatex -interaction=nonstopmode labp_manuscript.tex
```

- Output: 22-page PDF.
- Checked the LaTeX log for unresolved references, undefined citations and missing figure files; no such warnings remain.

## Remaining Before Submission

- Add a corresponding author email if required by the submission system.
- Replace repository URL and archive DOI placeholders once GitHub/Zenodo/OSF records are created.
- Confirm whether the funding statement should remain `no specific funding` or be replaced with grant details.
- Decide final code and data licenses.

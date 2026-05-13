# LABP Elsarticle Draft

This directory contains the Elsevier `elsarticle` LaTeX draft for the LABP manuscript.

## Main Files

- `labp_manuscript.tex`: project manuscript draft.
- `labp_manuscript.pdf`: compiled preview PDF.
- `elsarticle.cls`: class generated from `elsarticle.ins`.
- `elsarticle-num.bst`: numeric bibliography style used by the draft.

## Build

Run from `manuscript/elsarticle/`:

```bash
pdflatex -interaction=nonstopmode labp_manuscript.tex
bibtex labp_manuscript
pdflatex -interaction=nonstopmode labp_manuscript.tex
pdflatex -interaction=nonstopmode labp_manuscript.tex
```

The bibliography is read from `../../docs/references/references.bib`.

## Current Scope

The current LaTeX draft contains the submission-style front matter, full Introduction, expanded Methods, expanded Results, figure placeholders, limitations, conclusions and declaration sections. It is a working manuscript draft, not yet the final submission manuscript.

# 2026-05-14 Nomenclature, Polytropic Limitation and Terminology Scan

## What Was Done

- Added a compact nomenclature/symbol table to SI Section S1A.
- Added a main-text pointer from Study design to the SI nomenclature table.
- Moved the polytropic air/vapor limitation into the Methods immediately after the gas-pressure model.
- Scanned active manuscript materials for terminology likely to overstate validation or confuse naming.
- Updated current manuscript/SI/caption/README wording from internal validation to internal simulated-prior checks where appropriate.

## Result

- The manuscript now states early that the polytropic model is a low-fidelity state-prior model and does not include heat conduction, evaporation/condensation, vapor transport, gas diffusion or non-equilibrium thermal relaxation.
- SI S1A now defines the main notation used in the LABP workflow, including `\xi`, `u`, `q_\phi`, `S_\phi`, `n_u`, `n_\theta`, `\pi_s^\mathrm{phys}`, `Q_{m,s}`, shielding terms, integrated-head coefficients and diagnostics.
- External literature comparisons remain framed as qualitative consistency/model-checking cases, not setting-level validation.
- Historical file paths and artifact names containing `validation` were not renamed to avoid breaking reproduction scripts.


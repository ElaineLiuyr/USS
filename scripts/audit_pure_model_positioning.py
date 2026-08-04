#!/usr/bin/env python3
"""Audit the current manuscript and SI for bounded pure-computation claims.

The audit checks the actual section structure of the state-free manuscript.  It
does not depend on superseded supplementary section numbers.  Its claim
boundary is deliberately narrow:

* the study is purely computational;
* the matched direct network is an internal architectural control, not an
  external validation exercise;
* no new wet-laboratory experiment is reported;
* no physical bubble-state or population recovery is claimed; and
* dimensionless virtual proxies are not presented as absolute chemical yields.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "manuscript_short/manuscript_short.tex"
SI_SOURCE = ROOT / "manuscript_short/supplementary_information.tex"
OUT = ROOT / "results/simulation_prior_robustness"


Requirement = tuple[str, tuple[str, ...]]


def between(text: str, start: str, end: str) -> str:
    """Return text between two unique literal markers."""

    try:
        return text.split(start, 1)[1].split(end, 1)[0]
    except IndexError as error:
        raise RuntimeError(f"Could not locate block between {start!r} and {end!r}") from error


def latex_section(text: str, title: str) -> str:
    """Return one top-level LaTeX section, ending at the next section."""

    marker = re.compile(r"\\section\*?\{" + re.escape(title) + r"\}")
    match = marker.search(text)
    if match is None:
        raise RuntimeError(f"Could not locate current section {title!r}")
    next_section = re.compile(r"\\section\*?\{").search(text, match.end())
    end = next_section.start() if next_section is not None else len(text)
    return text[match.end() : end]


def before_first_numbered_si_section(text: str) -> str:
    """Return the SI front matter and scope statement before Section S1."""

    match = re.search(r"\\section\*?\{S1\.", text)
    if match is None:
        raise RuntimeError("Could not locate the first numbered SI section.")
    return text[: match.start()]


def normalized(text: str) -> str:
    """Normalize whitespace and case while retaining claim wording."""

    return re.sub(r"\s+", " ", text).strip().lower()


def evaluate_requirements(
    content: str,
    requirements: list[Requirement],
) -> tuple[list[str], list[str]]:
    """Return matched alternatives and labels of unsatisfied requirements."""

    haystack = normalized(content)
    matched: list[str] = []
    missing: list[str] = []
    for label, alternatives in requirements:
        found = next((phrase for phrase in alternatives if phrase.lower() in haystack), None)
        if found is None:
            missing.append(label)
        else:
            matched.append(f"{label}: {found}")
    return matched, missing


def requirement_description(requirements: list[Requirement]) -> str:
    """Serialize the accepted phrases for the machine-readable CSV."""

    return " | ".join(
        f"{label}: " + " OR ".join(alternatives)
        for label, alternatives in requirements
    )


def negated_nearby(text: str, start: int) -> bool:
    """Return whether an otherwise risky phrase is locally negated."""

    prefix = normalized(text[max(0, start - 140) : start])
    return bool(
        re.search(
            r"(?:\bnot\b|\bno\b|\bnever\b|\bcannot\b|\bdoes not\b|\bdo not\b|"
            r"\bneither\b|\bwithout\b)[^.!?;:]{0,110}$",
            prefix,
        )
    )


def affirmative_risk_hits(sources: dict[str, str]) -> list[dict[str, str]]:
    """Find affirmative claims that would exceed the declared evidence."""

    risky_patterns = {
        "claims experimental validation": (
            r"\b(?:model|framework|study)\s+(?:is|was|has been)\s+experimentally validated\b"
        ),
        "claims absolute chemical-yield prediction": (
            r"\b(?:model|framework|study|we)\s+(?:predicts?|recovers?|estimate[sd]?)\s+"
            r"(?:absolute\s+)?(?:chemical|experimental)\s+yields?\b"
        ),
        "claims physical state/population recovery": (
            r"\b(?:model|framework|study|we)\s+(?:recovers?|identif(?:y|ies)|reconstructs?)\s+"
            r"(?:a\s+|the\s+)?physical\s+(?:bubble\s+)?(?:states?|population|distribution)\b"
        ),
        "claims independent physical validation": (
            r"\b(?:provides?|constitutes?|establishes?)\s+(?:an?\s+)?"
            r"(?:independent|external)\s+physical\s+validation\b"
        ),
        "claims external validation": r"\bexternally validated\b",
        "claims reactor independence": r"\breactor-independent\s+(?:model|predictor|prediction)\b",
    }
    hits: list[dict[str, str]] = []
    for source_name, text in sources.items():
        for label, pattern in risky_patterns.items():
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                if negated_nearby(text, match.start()):
                    continue
                context = re.sub(
                    r"\s+",
                    " ",
                    text[max(0, match.start() - 80) : match.end() + 80],
                ).strip()
                hits.append(
                    {
                        "source": source_name,
                        "risk": label,
                        "match": match.group(0),
                        "context": context,
                    }
                )
    return hits


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    si_text = SI_SOURCE.read_text(encoding="utf-8")
    title_match = re.search(r"\\title\{([^}]*)\}", text)
    if not title_match:
        raise RuntimeError("Manuscript title not found.")

    sections = {
        "Title": title_match.group(1),
        "Abstract": between(text, r"\begin{abstract}", r"\end{abstract}"),
        "Introduction": latex_section(text, "Introduction"),
        "Methods": latex_section(text, "Methods"),
        "Results": latex_section(text, "Results"),
        "Discussion": latex_section(text, "Discussion"),
        "Limitations": latex_section(text, "Limitations"),
        "Conclusion": latex_section(text, "Conclusion"),
        "SI overview": before_first_numbered_si_section(si_text),
        "SI integrity and limitations": latex_section(
            si_text,
            "S7. Integrity Record, Scope and Limitations",
        ),
        "Cross-document claim boundary": text + "\n" + si_text,
    }

    requirements: dict[str, list[Requirement]] = {
        "Title": [
            ("state-free scope", ("state-free",)),
            ("population-integral framework", ("population-integral",)),
            ("forward-emulation wording", ("emulation", "emulator")),
        ],
        "Abstract": [
            ("pure-computation declaration", ("purely computational study",)),
            ("simulation-prior scope", ("simulation-prior",)),
            ("internal comparator", ("parameter-matched direct control",)),
            (
                "bounded interpretation",
                (
                    "it does not independently validate population additivity, identify physical bubble states, or calibrate chemical yields",
                ),
            ),
        ],
        "Introduction": [
            ("internal-control role", ("parameter-matched direct internal control",)),
            ("not a benchmark suite", ("not a benchmark suite",)),
            ("entirely computational", ("study is entirely computational",)),
            (
                "no yield/state/measured-signal inference",
                (
                    "makes no claim of absolute chemical yield, physical state recovery or inference from measured dosimetry",
                ),
            ),
        ],
        "Methods": [
            (
                "no experimental observations in fitting",
                ("no experimental observation enters training",),
            ),
            (
                "oracle forward task",
                ("forward emulation with oracle simulator coordinates",),
            ),
            ("not inverse recovery", ("not inverse recovery from measured proxy signals",)),
            ("internal-control definition", ("internal control for the observable calculation path",)),
            (
                "not independent physical validation",
                ("none of these levels constitutes chemical calibration or independent physical validation",),
            ),
        ],
        "Results": [
            (
                "internal control, not external benchmark",
                ("internal architectural control, not an external benchmark",),
            ),
            (
                "no universal architecture claim",
                ("does not establish superiority over all possible neural architectures",),
            ),
            (
                "no real-reactor validation",
                ("cannot independently establish that real sonochemical reactors obey this closure",),
            ),
            (
                "no state or experimental-yield claim",
                ("no state identification, cross-generator transfer or experimental-yield claim is made",),
            ),
            (
                "radius accounting not recovered population",
                ("is not a learned population result", "not recovered emulator factors"),
            ),
        ],
        "Discussion": [
            ("one internal control", ("one internal architectural control",)),
            ("not benchmark generators", ("not a suite of benchmark generators",)),
            (
                "no physical population recovery",
                ("does not prove that $g_b$ recovers the physical bubble population",),
            ),
            ("no cross-solver validation", ("does not provide cross-solver validation",)),
            ("no new experiment", ("present work contains no new experiment",)),
            (
                "wet-laboratory boundary",
                ("do not require new wet-laboratory experiments",),
            ),
        ],
        "Limitations": [
            ("virtual proxy outputs", ("outputs are dimensionless virtual proxies",)),
            (
                "no physical-unit output",
                ("do not provide concentrations, production rates, photon counts or assay calibration",),
            ),
            (
                "not validated physical distributions",
                (
                    "neither the computational cells nor the optional diagnostic states are validated physical distributions",
                ),
            ),
            ("not experimental inversion", ("different from experimental inversion",)),
            ("no experimental-yield validation", ("no experimental yield validation",)),
            (
                "no independent central validation",
                ("does not independently validate the central physical approximation",),
            ),
        ],
        "Conclusion": [
            ("internal comparator", ("parameter-matched direct internal control",)),
            (
                "three explicit non-claims",
                (
                    "it does not establish physical factor recovery, chemical-yield accuracy or independent validation of population additivity",
                ),
            ),
        ],
        "SI overview": [
            ("forward simulation-prior role", ("forward emulator of a simulation prior",)),
            (
                "not inversion, calibration or yield model",
                (
                    "it is not an inverse population-identification method, an experimental calibration or a chemical-yield model",
                ),
            ),
            ("macroscopic-only supervision", ("sole supervised output",)),
        ],
        "SI integrity and limitations": [
            ("architectural-control role", ("direct architectural control",)),
            ("not independent validation", ("not independent physical validation",)),
            ("factor non-identifiability", ("non-identifiable",)),
            (
                "no recovered radius distribution",
                ("must not be presented as a recovered physical radius distribution",),
            ),
            (
                "no experimental validation",
                ("no experimental chemical-yield or dosimetry validation",),
            ),
            ("no universal superiority", ("not as a universal superiority claim",)),
        ],
        "Cross-document claim boundary": [
            ("purely computational", ("purely computational study", "study is entirely computational")),
            (
                "internal control, not external validation",
                ("internal architectural control, not an external benchmark",),
            ),
            (
                "no wet experiment",
                ("present work contains no new experiment", "no new wet-laboratory experiments"),
            ),
            (
                "no physical state/population recovery",
                ("no state identification", "does not establish physical factor recovery"),
            ),
            (
                "no absolute chemical yield",
                ("no claim of absolute chemical yield", "does not turn them into chemical yields"),
            ),
        ],
    }

    roles = {
        "Title": "Names the state-free population-integral task as emulation.",
        "Abstract": "Declares the computational scope and the three principal non-claims.",
        "Introduction": "Frames one model plus an internal control, without inversion or yield claims.",
        "Methods": "Defines oracle forward inputs and separates internal tests from physical validation.",
        "Results": "Reports the matched calculation-path control without state recovery or external claims.",
        "Discussion": "Bounds interpretation, solver dependence and wet-laboratory scope.",
        "Limitations": "States missing calibration, physical units, state identification and external evidence.",
        "Conclusion": "Restates the narrow methodological contribution and non-claims.",
        "SI overview": "Defines the forward-emulator role before technical details.",
        "SI integrity and limitations": "Records no factor recovery, no external validation and no yield validation.",
        "Cross-document claim boundary": "Requires all five pure-computation claim families somewhere in the package.",
    }

    rows: list[dict[str, str]] = []
    failed: list[str] = []
    for section, content in sections.items():
        section_requirements = requirements[section]
        matched, missing = evaluate_requirements(content, section_requirements)
        status = "pass" if not missing else "fail"
        if missing:
            failed.append(f"{section}: {missing}")
        rows.append(
            {
                "section": section,
                "status": status,
                "required_phrases": requirement_description(section_requirements),
                "matched_phrases": " | ".join(matched),
                "missing_phrases": " | ".join(missing),
                "positioning_role": roles[section],
            }
        )

    risky_hits = affirmative_risk_hits(
        {
            str(SOURCE.relative_to(ROOT)): text,
            str(SI_SOURCE.relative_to(ROOT)): si_text,
        }
    )
    if risky_hits:
        failed.extend(
            f"{hit['source']} / {hit['risk']}: {hit['match']}"
            for hit in risky_hits
        )

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "pure_model_positioning_audit.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    report = [
        "# Pure-model positioning audit",
        "",
        f"Sources: `{SOURCE.relative_to(ROOT)}` and `{SI_SOURCE.relative_to(ROOT)}`",
        "",
        "| section/check | status | role |",
        "|---|---|---|",
    ]
    report.extend(
        f"| {row['section']} | {row['status']} | {row['positioning_role']} |"
        for row in rows
    )
    report.extend(
        [
            "",
            f"Affirmative out-of-scope claim hits: **{len(risky_hits)}**.",
        ]
    )
    if risky_hits:
        report.extend(
            [
                "",
                "| source | risk | match | context |",
                "|---|---|---|---|",
            ]
        )
        report.extend(
            "| {source} | {risk} | {match} | {context} |".format(
                **{key: value.replace("|", "\\|") for key, value in hit.items()}
            )
            for hit in risky_hits
        )
    report.extend(
        [
            "",
            "The audit verifies claim positioning and placement, not scientific validity. It requires explicit "
            "pure-computation, internal-control, no-wet-experiment, no-state-recovery and no-absolute-yield "
            "boundaries across the manuscript package.",
        ]
    )
    (OUT / "pure_model_positioning_audit.md").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )

    if failed:
        raise SystemExit("Pure-model positioning audit failed: " + "; ".join(failed))
    print(
        "pure_model_positioning=pass "
        f"checks={len(sections)} risky_affirmative_claims=0 sources=2"
    )


if __name__ == "__main__":
    main()

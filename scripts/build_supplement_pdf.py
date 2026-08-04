"""Build the current TeX submission PDFs or a legacy Markdown-derived SI.

The authoritative submission now lives in ``manuscript_short``. The legacy
Markdown converter remains available for provenance, while ``--current-tex``
compiles and combines the authoritative main manuscript and SI directly.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="manuscript/supplementary_information_draft_v0.md")
    parser.add_argument("--tex", default="manuscript/elsarticle/supplementary_information.tex")
    parser.add_argument("--compile", action="store_true", help="Compile the generated LaTeX file with latexmk.")
    parser.add_argument("--combine", action="store_true", help="Combine main manuscript PDF and SI PDF.")
    parser.add_argument("--main-pdf", default="manuscript/elsarticle/labp_manuscript.pdf")
    parser.add_argument("--combined-pdf", default="manuscript/elsarticle/labp_manuscript_with_supplement.pdf")
    parser.add_argument("--current-tex", action="store_true", help="Use the authoritative manuscript_short TeX sources.")
    args = parser.parse_args()

    if args.current_tex:
        build_current_tex(compile_pdf=args.compile, combine=args.combine)
        return

    source = ROOT / args.source
    tex_path = ROOT / args.tex
    tex_path.parent.mkdir(parents=True, exist_ok=True)

    lines = source.read_text(encoding="utf-8").splitlines()
    latex = markdown_to_latex(lines, tex_path.parent)
    tex_path.write_text(latex, encoding="utf-8")
    print(f"Wrote {tex_path}")

    if args.compile:
        subprocess.run(
            ["latexmk", "-pdf", "-interaction=nonstopmode", tex_path.name],
            cwd=tex_path.parent,
            check=True,
        )

    if args.combine:
        si_pdf = tex_path.with_suffix(".pdf")
        combined_pdf = ROOT / args.combined_pdf
        subprocess.run(
            ["pdfunite", str(ROOT / args.main_pdf), str(si_pdf), str(combined_pdf)],
            cwd=ROOT,
            check=True,
        )
        print(f"Wrote {combined_pdf}")


def build_current_tex(*, compile_pdf: bool, combine: bool) -> None:
    manuscript_dir = ROOT / "manuscript_short"
    main_tex = manuscript_dir / "manuscript_short.tex"
    si_tex = manuscript_dir / "supplementary_information.tex"
    if compile_pdf:
        for source in (main_tex, si_tex):
            subprocess.run(
                ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", source.name],
                cwd=manuscript_dir,
                check=True,
            )
    if combine:
        main_pdf = main_tex.with_suffix(".pdf")
        si_pdf = si_tex.with_suffix(".pdf")
        combined_pdf = manuscript_dir / "manuscript_short_with_supplement.pdf"
        subprocess.run(["pdfunite", str(main_pdf), str(si_pdf), str(combined_pdf)], cwd=ROOT, check=True)
        print(f"Wrote {combined_pdf}")


def markdown_to_latex(lines: list[str], tex_dir: Path) -> str:
    out = preamble()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            out.append("")
            i += 1
            continue

        if stripped.startswith("```"):
            kind = stripped.strip("`").strip()
            block: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            if kind == "math":
                out.append(r"\[")
                out.extend(block)
                out.append(r"\]")
            else:
                out.append(r"\begin{verbatim}")
                out.extend(block)
                out.append(r"\end{verbatim}")
            continue

        if is_table_start(lines, i):
            table_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            out.extend(pipe_table_to_latex(table_lines))
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            title = inline_text(heading.group(2))
            command = {
                1: "section",
                2: "section",
                3: "subsection",
                4: "subsubsection",
                5: "paragraph",
                6: "paragraph",
            }[level]
            out.append(f"\\{command}*{{{title}}}")
            i += 1
            continue

        if stripped.startswith("- "):
            out.append(r"\begin{itemize}")
            while i < len(lines) and lines[i].strip().startswith("- "):
                out.append(r"\item " + inline_text(lines[i].strip()[2:]))
                i += 1
            out.append(r"\end{itemize}")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            out.append(r"\begin{enumerate}")
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                item = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                out.append(r"\item " + inline_text(item))
                i += 1
            out.append(r"\end{enumerate}")
            continue

        image_ref = extract_image_file_ref(stripped)
        if image_ref is not None:
            out.append(inline_text(stripped))
            image_path = ROOT / image_ref
            if image_path.exists():
                rel_path = Path(os.path.relpath(image_path, tex_dir))
                out.extend(include_graphics_block(rel_path))
            else:
                out.append(r"\textit{Image file not found: " + escape_latex(image_ref) + "}")
            out.append("")
            i += 1
            continue

        paragraph = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith("|")
                or nxt.startswith("- ")
                or re.match(r"^\d+\.\s+", nxt)
            ):
                break
            paragraph.append(nxt)
            i += 1
        out.append(inline_text(" ".join(paragraph)))
        out.append("")

    out.append(r"\end{document}")
    return "\n".join(out) + "\n"


def preamble() -> list[str]:
    return [
        r"\documentclass[11pt]{article}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage{amsmath,amssymb}",
        r"\usepackage{booktabs,longtable,array,geometry,graphicx,hyperref,xcolor,xurl,seqsplit}",
        r"\geometry{margin=0.75in}",
        r"\setlength{\parindent}{0pt}",
        r"\setlength{\parskip}{0.55em}",
        r"\sloppy",
        r"\renewcommand{\arraystretch}{1.18}",
        r"\newcolumntype{P}[1]{>{\raggedright\arraybackslash}p{#1}}",
        r"\hypersetup{colorlinks=true,linkcolor=blue,urlcolor=blue,citecolor=blue}",
        r"\begin{document}",
    ]


def extract_image_file_ref(text: str) -> str | None:
    match = re.fullmatch(r"File:\s+`([^`]+\.(?:png|pdf|jpg|jpeg))`", text, flags=re.IGNORECASE)
    if match:
        return match.group(1)
    return None


def include_graphics_block(path: Path) -> list[str]:
    return [
        r"\begin{center}",
        rf"\includegraphics[width=\textwidth,height=0.78\textheight,keepaspectratio]{{{escape_graphics_path(path)}}}",
        r"\end{center}",
    ]


def escape_graphics_path(path: Path) -> str:
    return str(path).replace("\\", "/")


def is_table_start(lines: list[str], i: int) -> bool:
    if i + 1 >= len(lines):
        return False
    current = lines[i].strip()
    nxt = lines[i + 1].strip()
    return current.startswith("|") and bool(re.match(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?$", nxt))


def pipe_table_to_latex(table_lines: list[str]) -> list[str]:
    rows = [split_pipe_row(line) for line in table_lines]
    if len(rows) < 2:
        return []
    header = rows[0]
    body = rows[2:]
    ncols = len(header)
    width = max(0.07, min(0.30, 0.96 / max(ncols, 1)))
    colspec = "@{}" + "".join([f"P{{{width:.3f}\\textwidth}}" for _ in range(ncols)]) + "@{}"
    out = [f"\\begin{{longtable}}{{{colspec}}}", r"\toprule"]
    out.append(" & ".join(inline_text(cell) for cell in header) + r" \\")
    out.append(r"\midrule")
    out.append(r"\endfirsthead")
    out.append(r"\toprule")
    out.append(" & ".join(inline_text(cell) for cell in header) + r" \\")
    out.append(r"\midrule")
    out.append(r"\endhead")
    for row in body:
        row = row[:ncols] + [""] * max(0, ncols - len(row))
        out.append(" & ".join(inline_text(cell) for cell in row[:ncols]) + r" \\")
    out.append(r"\bottomrule")
    out.append(r"\end{longtable}")
    return out


def split_pipe_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def inline_text(text: str) -> str:
    parts: list[str] = []
    pos = 0
    for match in re.finditer(r"`([^`]*)`", text):
        parts.append(inline_non_code_text(text[pos : match.start()]))
        parts.append(latex_path(match.group(1)))
        pos = match.end()
    parts.append(inline_non_code_text(text[pos:]))
    return "".join(parts)


def inline_non_code_text(text: str) -> str:
    parts: list[str] = []
    pos = 0
    for match in re.finditer(r"\*\*([^*]+)\*\*", text):
        parts.append(escape_latex(text[pos : match.start()]))
        parts.append(r"\textbf{" + escape_latex(match.group(1)) + "}")
        pos = match.end()
    parts.append(escape_latex(text[pos:]))
    return "".join(parts)


def latex_path(text: str) -> str:
    for delimiter in ("|", "!", "+", ";", ":"):
        if delimiter not in text:
            return rf"\path{delimiter}{text}{delimiter}"
    return r"\texttt{" + escape_latex(text) + "}"


def escape_latex(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(ch, ch) for ch in text)


if __name__ == "__main__":
    main()

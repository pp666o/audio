#!/usr/bin/env python3
from __future__ import annotations

import re
import sys
from pathlib import Path


SPECIALS = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "&": r"\&",
    "%": r"\%",
    "#": r"\#",
    "_": r"\_",
    "^": r"\textasciicircum{}",
    "~": r"\textasciitilde{}",
}


def escape_text(text: str) -> str:
    return "".join(SPECIALS.get(ch, ch) for ch in text)


def inline_code_to_tex(match: re.Match[str]) -> str:
    code = match.group(1)
    code = code.replace("\\", r"\textbackslash{}")
    code = code.replace("{", r"\{").replace("}", r"\}")
    code = code.replace("$", r"\$").replace("&", r"\&").replace("%", r"\%")
    code = code.replace("#", r"\#").replace("_", r"\_")
    code = code.replace("^", r"\textasciicircum{}").replace("~", r"\textasciitilde{}")
    return r"\code{" + code + "}"


def convert_inline(text: str) -> str:
    parts: list[str] = []
    pos = 0
    for match in re.finditer(r"`([^`]+)`", text):
        parts.append(escape_text(text[pos : match.start()]))
        parts.append(inline_code_to_tex(match))
        pos = match.end()
    parts.append(escape_text(text[pos:]))
    return "".join(parts)


def close_list(output: list[str], current_list: str | None) -> None:
    if current_list == "enumerate":
        output.append(r"\end{enumerate}")
    elif current_list == "itemize":
        output.append(r"\end{itemize}")


def convert_markdown(md_path: Path, tex_path: Path) -> None:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    title = "CODE WALKTHROUGH"
    output: list[str] = []
    in_code = False
    current_list: str | None = None
    first_h1_consumed = False

    preamble = [
        r"\documentclass[UTF8,a4paper,11pt]{ctexart}",
        r"\usepackage[margin=2.2cm]{geometry}",
        r"\usepackage{xcolor}",
        r"\usepackage{hyperref}",
        r"\usepackage{enumitem}",
        r"\usepackage{fvextra}",
        r"\usepackage{microtype}",
        r"\hypersetup{colorlinks=true, linkcolor=blue, urlcolor=blue}",
        r"\setlist{nosep,leftmargin=2em}",
        r"\DefineVerbatimEnvironment{CodeBlock}{Verbatim}{breaklines=true,breakanywhere=true,fontsize=\small,frame=single,framesep=2mm,rulecolor=\color{black!30}}",
        r"\newcommand{\code}[1]{\texttt{\colorbox{black!5}{#1}}}",
        r"\setlength{\parskip}{0.45em}",
        r"\setlength{\parindent}{0pt}",
        "",
    ]

    body: list[str] = []
    for raw in lines:
        line = raw.rstrip()

        if line.startswith("```"):
            close_list(body, current_list)
            current_list = None
            if in_code:
                body.append(r"\end{CodeBlock}")
                body.append("")
                in_code = False
            else:
                body.append(r"\begin{CodeBlock}")
                in_code = True
            continue

        if in_code:
            body.append(raw)
            continue

        if not line.strip():
            close_list(body, current_list)
            current_list = None
            body.append("")
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            close_list(body, current_list)
            current_list = None
            level = len(heading.group(1))
            text = convert_inline(heading.group(2))
            if level == 1 and not first_h1_consumed:
                title = heading.group(2)
                first_h1_consumed = True
                continue
            if level <= 2:
                body.append(r"\section{" + text + "}")
            elif level == 3:
                body.append(r"\subsection{" + text + "}")
            else:
                body.append(r"\subsubsection{" + text + "}")
            continue

        numbered = re.match(r"^\s*\d+\.\s+(.*)$", line)
        if numbered:
            if current_list != "enumerate":
                close_list(body, current_list)
                body.append(r"\begin{enumerate}")
                current_list = "enumerate"
            body.append(r"\item " + convert_inline(numbered.group(1)))
            continue

        bullet = re.match(r"^\s*[-*]\s+(.*)$", line)
        if bullet:
            if current_list != "itemize":
                close_list(body, current_list)
                body.append(r"\begin{itemize}")
                current_list = "itemize"
            body.append(r"\item " + convert_inline(bullet.group(1)))
            continue

        close_list(body, current_list)
        current_list = None
        body.append(convert_inline(line))

    close_list(body, current_list)
    if in_code:
        body.append(r"\end{CodeBlock}")

    output.extend(preamble)
    output.append(r"\title{" + escape_text(title) + "}")
    output.append(r"\author{}")
    output.append(r"\date{}")
    output.append(r"\begin{document}")
    output.append(r"\maketitle")
    output.append(r"\tableofcontents")
    output.append(r"\newpage")
    output.extend(body)
    output.append(r"\end{document}")
    output.append("")

    tex_path.write_text("\n".join(output), encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: md_to_tex.py INPUT.md OUTPUT.tex", file=sys.stderr)
        return 2
    convert_markdown(Path(sys.argv[1]), Path(sys.argv[2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

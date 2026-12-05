"""LaTeX helpers: escaping and reference resolution."""

from __future__ import annotations

from perdix.text.blocks import REF

_ESC = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
        "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
        "±": r"$\pm$"}


def escape(s: str) -> str:
    return "".join(_ESC.get(ch, ch) for ch in s)


def text_to_latex(text: str, labels: dict[str, str]) -> str:
    """Escape plain text and turn {ref:id} placeholders into \\ref{label}."""
    out, pos = [], 0
    for m in REF.finditer(text):
        out.append(escape(text[pos:m.start()]))
        out.append(r"\ref{" + labels[m.group(1)] + "}")
        pos = m.end()
    out.append(escape(text[pos:]))
    return "".join(out).replace(r" \ref", r"~\ref")

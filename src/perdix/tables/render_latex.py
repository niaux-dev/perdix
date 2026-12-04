"""TableSpec -> booktabs LaTeX."""

from __future__ import annotations

from perdix.paper.latex import escape
from perdix.tables.numeric import TableSpec


def table_to_latex(spec: TableSpec) -> str:
    align = "l" + "r" * (len(spec.columns) - 1)
    lines = [r"\begin{tabular}{" + align + "}", r"\toprule",
             " & ".join(escape(c.header) for c in spec.columns) + r" \\", r"\midrule"]
    for row in spec.cells:
        lines.append(" & ".join(escape(c) for c in row) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"

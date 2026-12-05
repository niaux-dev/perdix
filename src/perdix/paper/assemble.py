"""Build main_vector.tex and main_raster.tex from text blocks, figures and tables."""

from __future__ import annotations

from pathlib import Path

import jinja2

from perdix.paper.latex import text_to_latex
from perdix.text.blocks import REF, TextBlock

_ENV = jinja2.Environment(
    loader=jinja2.PackageLoader("perdix", "paper/templates"),
    variable_start_string="<<", variable_end_string=">>",
    block_start_string="<%", block_end_string="%>",
    comment_start_string="<#", comment_end_string="#>",
    trim_blocks=False, lstrip_blocks=False, autoescape=False, keep_trailing_newline=True,
)


def assemble(blocks: list[TextBlock], figure_ids: list[str], table_ids: list[str],
             labels: dict[str, str], latex_dir: Path, fontsize: int = 11) -> dict[str, Path]:
    captions = {b.target: b for b in blocks if b.role == "caption"}
    title = next(b.text for b in blocks if b.role == "title")
    abstract = next(b.text for b in blocks if b.role == "abstract")

    body, placed = [], set()
    for b in blocks:
        if b.role == "section":
            body.append({"kind": "section", "text": text_to_latex(b.text, labels)})
        elif b.role == "paragraph":
            body.append({"kind": "paragraph", "text": text_to_latex(b.text, labels)})
            for ref in REF.findall(b.text):
                if ref in placed:
                    continue
                placed.add(ref)
                kind = "figure" if ref in figure_ids else "table"
                body.append({
                    "kind": kind,
                    "file": ref if kind == "figure" else f"tables/{ref}.tex",
                    "caption": text_to_latex(captions[ref].text, labels),
                    "label": labels[ref],
                })
    missing = set(figure_ids + table_ids) - placed
    if missing:
        raise ValueError(f"figures/tables never referenced in the text: {sorted(missing)}")

    tpl = _ENV.get_template("article.tex.j2")
    out = {}
    for variant, ext in (("vector", "pdf"), ("raster", "png")):
        path = latex_dir / f"main_{variant}.tex"
        path.write_text(tpl.render(title=text_to_latex(title, labels),
                                   abstract=text_to_latex(abstract, labels),
                                   body=body, ext=ext, fontsize=fontsize))
        out[variant] = path
    return out

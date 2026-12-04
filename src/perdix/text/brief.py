"""Content brief: everything the text writer must know, built from the generated truth.

Text providers (template now; ACP agent / API later) write the paper from this brief,
so the text quotes the same numbers as the figures and tables.
"""

from __future__ import annotations

from perdix.plots.spec import PlotSpec
from perdix.tables.numeric import TableSpec
from perdix.text.topics import Topic


def fmt(v: float, sig: int = 3) -> str:
    """Format a number with `sig` significant digits, as quoted in the text."""
    return f"{float(v):.{sig}g}"


def figure_facts(spec: PlotSpec, data: dict) -> dict:
    x = data["x"]
    series = []
    for s in spec.series:
        y = data[s.name]
        series.append({"name": s.name, "x_first": fmt(x[0]), "y_first": fmt(y[0]),
                       "x_last": fmt(x[-1]), "y_last": fmt(y[-1])})
    return {"id": spec.id, "kind": spec.kind,
            "x": {"name": spec.x.quantity["name"], "unit": spec.x.quantity["unit"]},
            "y": {"name": spec.y.quantity["name"], "unit": spec.y.quantity["unit"]},
            "series": series}


def table_facts(spec: TableSpec) -> dict:
    return {"id": spec.id, "n_rows": spec.n_rows,
            "row_label": spec.columns[0].header,
            "columns": [c.quantity["name"] for c in spec.columns[1:]],
            "first_row": spec.cells[0], "last_row": spec.cells[-1]}


def build_brief(topic: Topic, figures: list[tuple[PlotSpec, dict]], tables: list[TableSpec]) -> dict:
    return {"topic": topic.to_dict(),
            "outline": ["title", "abstract", "Introduction", "Detector layout", "Results", "Conclusions"],
            "figures": [figure_facts(s, d) for s, d in figures],
            "tables": [table_facts(t) for t in tables]}

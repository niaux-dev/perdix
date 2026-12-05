"""Content brief: everything the text writer must know, built from the generated truth.

Text providers (template now; ACP agent / API later) write the paper from this brief,
so the text quotes the same numbers as the figures and tables.
"""

from __future__ import annotations

from perdix.plots.facts import fmt  # noqa: F401  (re-exported for callers)
from perdix.plots.spec import PlotSpec
from perdix.tables.numeric import TableSpec
from perdix.text.topics import Topic


def figure_facts(spec: PlotSpec, data: dict) -> dict:
    from perdix.plots.registry import get_plot_generator
    return get_plot_generator(spec.kind).facts(spec, data)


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

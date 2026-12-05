"""`pie`: pie chart of a breakdown (material, power, cost, event fractions, ...)."""

from __future__ import annotations

import numpy as np

from perdix.plots.facts import fmt, unit
from perdix.plots.registry import register_plot
from perdix.plots.spec import PlotSpec, SeriesSpec

BREAKDOWNS = [
    ("material budget", "% X0", ["sensors", "mechanical support", "cooling", "cables", "front-end chips",
                                 "services", "beam pipe", "readout boards"]),
    ("power consumption", "kW", ["front-end chips", "data links", "cooling plant", "power converters",
                                 "sensors", "heaters", "monitoring"]),
    ("construction cost", "MCHF", ["sensors", "front-end electronics", "mechanics", "cooling",
                                   "off-detector electronics", "assembly", "infrastructure", "contingency"]),
    ("reconstructed events", "", ["two-track", "three-track", "four-track", "single-track",
                                  "zero-track", "high multiplicity"]),
    ("CPU time", "s", ["clustering", "seeding", "track finding", "track fitting", "vertexing",
                       "ambiguity resolution", "output"]),
]


def pie_facts(spec: PlotSpec, data: dict) -> dict:
    labels, values = data["labels"], np.asarray(data["values"], dtype=float)
    total = values.sum()
    pct = [f"{100.0 * v / total:.1f}" for v in values]
    q, u = spec.extra["quantity"], spec.extra["unit"]
    i = int(np.argmax(values))
    vals = [fmt(v) for v in values]
    statements = [f"The total {q} is {fmt(total)}{unit(u)}, split into {len(labels)} parts."]
    statements += [f"The {labels[k]} account for {vals[k]}{unit(u)} ({pct[k]}%)." for k in range(len(labels))]
    return {
        "id": spec.id, "kind": spec.kind,
        "quantity": q, "unit": u, "total": fmt(total),
        "slices": [{"label": labels[k], "value": vals[k], "percent": pct[k]} for k in range(len(labels))],
        "subject": f"the breakdown of the {q}",
        "statements": statements,
        "abstract": f"The largest share of the {q} comes from the {labels[i]} ({pct[i]}%).",
        "caption": f"Breakdown of the {q}" + (f" (total {fmt(total)}{unit(u)})." if u else "."),
        "quoted": [fmt(total), str(len(labels))] + vals + pct,
    }


@register_plot(
    "pie",
    description="pie chart with 3-8 slices of a detector breakdown (material, power, cost, event "
                "classes, CPU time); labels on slices or in a legend, with or without percentages",
    data_format="JSON: labels (n), values (n, in the unit in the spec)",
    facts=pie_facts,
    file_format="json",
)
def make_pie(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict]:
    q, u, pool = BREAKDOWNS[int(rng.integers(len(BREAKDOWNS)))]
    n = int(rng.integers(3, min(8, len(pool)) + 1))
    labels = [str(v) for v in rng.choice(pool, size=n, replace=False)]
    shares = rng.dirichlet(np.full(n, float(rng.uniform(0.8, 3.0))))
    shares = np.maximum(shares, 0.02)
    scale = {"% X0": 5.0, "kW": 80.0, "MCHF": 60.0, "": 100_000.0, "s": 2.0}[u]
    values = shares / shares.sum() * scale * rng.uniform(0.5, 1.5)
    values = np.round(values) if u == "" else np.round(values, 3)
    values = np.maximum(values, 1.0 if u == "" else 0.001)
    order = np.argsort(-values) if rng.random() < 0.5 else np.arange(n)   # sorted or as listed
    labels, values = [labels[k] for k in order], values[order]
    spec = PlotSpec(
        id=fig_id, kind="pie",
        series=[SeriesSpec(name=q, generator={"concentration": "dirichlet", "n": n})],
        legend_loc="center left",
        figsize=[float(rng.choice([4.0, 4.5, 5.0])), float(rng.choice([3.0, 3.5, 4.0]))],
        extra={"quantity": q, "unit": u},
    )
    return spec, {"labels": labels, "values": values.astype(int) if u == "" else values}

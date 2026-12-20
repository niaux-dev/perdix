"""`hist1d`: one 1D histogram (filled, step or with error bars)."""

from __future__ import annotations

import numpy as np

from perdix.data.distributions import sample_1d
from perdix.data.quantities import HIST_QUANTITIES
from perdix.plots.axes import axis_rng, entries_label, hist_binning
from perdix.plots.facts import fmt, unit
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec

SAMPLE_NAMES = ["data", "simulation", "test beam", "Run 1", "single muons", "minimum bias"]


def hist1d_facts(spec: PlotSpec, data: dict) -> dict:
    edges, counts = np.asarray(data["edges"]), np.asarray(data["counts"])
    xq = spec.x.quantity
    centres = 0.5 * (edges[1:] + edges[:-1])
    imax = int(np.argmax(counts))
    total = str(int(counts.sum()))
    peak_x, peak_n = fmt(centres[imax]), str(int(counts[imax]))
    mean = fmt(np.sum(centres * counts) / max(counts.sum(), 1))
    name = spec.series[0].name
    return {
        "id": spec.id, "kind": spec.kind,
        "x": {"name": xq["name"], "unit": xq["unit"]},
        "n_bins": len(counts), "entries": total, "peak": {"x": peak_x, "count": peak_n}, "mean": mean,
        "subject": f"the distribution of the {xq['name']} for {name}",
        "statements": [
            f"The histogram contains {total} entries in {len(counts)} bins.",
            f"The most populated bin is at {peak_x}{unit(xq['unit'])} with {peak_n} entries,"
            f" and the mean is {mean}{unit(xq['unit'])}.",
        ],
        "abstract": f"The {xq['name']} distribution peaks at {peak_x}{unit(xq['unit'])}.",
        "caption": f"Distribution of the {xq['name']} for {name}.",
        "quoted": [total, str(len(counts)), peak_x, peak_n, mean],
    }


@register_plot(
    "hist1d",
    description="one 1D histogram, 200 to 200k entries; 10-80 equal bins, variable bins, or a log x "
                "axis (equal or variable bins in log10); drawn filled, as a step line or as points with "
                "sqrt(N) errors; optional log y axis",
    data_format="JSON: edges (n+1), counts (n, integers)",
    facts=hist1d_facts,
    file_format="json",
    styles=("matplotlib", "root", "paw"),
)
def make_hist1d(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict]:
    q = HIST_QUANTITIES[rng.integers(len(HIST_QUANTITIES))]
    n = int(np.exp(rng.uniform(np.log(200), np.log(200_000))))
    u, gen = sample_1d(rng, n)
    b = hist_binning(rng, axis_rng(rng), q, u=u)
    q, edges = b["q"], b["edges"]
    counts, _ = np.histogram(b["to_x"](u), bins=edges)
    ylog = bool(rng.random() < 0.25)
    cmax = counts.max()
    ylim = [0.5, float(cmax * 3)] if ylog else [0.0, float(cmax * 1.15 + 1)]
    name = str(rng.choice(SAMPLE_NAMES))
    spec = PlotSpec(
        id=fig_id, kind="hist1d",
        x=AxisSpec(q.to_dict(), q.label(), b["scale"], [float(edges[0]), float(edges[-1])]),
        y=AxisSpec({"name": "entries", "symbol": "N", "unit": "", "lo": 0.0, "hi": float(cmax), "log": ylog},
                   entries_label(edges, q, b["binning"]), "log" if ylog else "linear", ylim),
        series=[SeriesSpec(name=name, generator=dict(gen, n_generated=n))],
        legend_loc=str(rng.choice(["upper right", "upper left", "best"])),
        figsize=[float(rng.choice([4.0, 4.5, 5.0, 6.0])), float(rng.choice([3.0, 3.5, 4.0]))],
        extra={} if b["binning"] == "equal" else {"x_binning": b["binning"]},
    )
    return spec, {"edges": edges, "counts": counts.astype(int)}

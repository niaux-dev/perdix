"""`hist_stacked`: stacked 1D histogram with 2-6 components (e.g. signal + backgrounds)."""

from __future__ import annotations

import numpy as np

from perdix.data.distributions import sample_1d
from perdix.data.quantities import HIST_QUANTITIES
from perdix.plots.facts import join_names
from perdix.plots.axes import axis_rng, entries_label, hist_binning
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec

COMPONENTS = ["signal", "ttbar", "W+jets", "Z+jets", "QCD multijet", "single top", "diboson",
              "pile-up", "noise", "beam halo", "cosmics", "conversions"]


def hist_stacked_facts(spec: PlotSpec, data: dict) -> dict:
    xq = spec.x.quantity
    comps = data["components"]
    totals = {name: int(np.sum(c)) for name, c in comps.items()}
    total = sum(totals.values())
    fractions = {name: f"{100.0 * n / max(total, 1):.1f}" for name, n in totals.items()}
    biggest = max(totals, key=totals.get)
    names = list(comps)
    statements = [f"The stack contains {total} entries in total, from {len(names)} components."]
    statements += [f"{name.capitalize() if name[0].islower() else name} contributes {totals[name]} entries"
                   f" ({fractions[name]}%)." for name in names]
    quoted = [str(total), str(len(names))] + [str(totals[n]) for n in names] + [fractions[n] for n in names]
    return {
        "id": spec.id, "kind": spec.kind,
        "x": {"name": xq["name"], "unit": xq["unit"]},
        "components": [{"name": n, "entries": str(totals[n]), "percent": fractions[n]} for n in names],
        "entries": str(total),
        "subject": f"the stacked distribution of the {xq['name']} for {join_names(names)}",
        "statements": statements,
        "abstract": f"The largest contribution to the {xq['name']} distribution comes from {biggest}"
                    f" ({fractions[biggest]}%).",
        "caption": f"Stacked distribution of the {xq['name']}; components from bottom to top:"
                   f" {join_names(names)}.",
        "quoted": quoted,
    }


@register_plot(
    "hist_stacked",
    description="stacked 1D histogram, 2-6 named components on common bins (10-80 equal, variable, "
                "or on a log x axis), legend required; optional log y axis",
    data_format="JSON: edges (n+1), components {name: counts (n, integers)} in stacking order, bottom first",
    facts=hist_stacked_facts,
    file_format="json",
    styles=("matplotlib", "root", "paw"),
)
def make_hist_stacked(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict]:
    q = HIST_QUANTITIES[rng.integers(len(HIST_QUANTITIES))]
    b = hist_binning(rng, axis_rng(rng), q)
    q, edges = b["q"], b["edges"]
    ncomp = int(rng.integers(2, 7))
    names = [str(v) for v in rng.choice(COMPONENTS, size=ncomp, replace=False)]
    comps, series = {}, []
    for name in names:
        n = int(np.exp(rng.uniform(np.log(100), np.log(50_000))))
        u, gen = sample_1d(rng, n)
        counts, _ = np.histogram(b["to_x"](u), bins=edges)
        comps[name] = counts.astype(int)
        series.append(SeriesSpec(name=name, generator=dict(gen, n_generated=n)))
    total = np.sum(list(comps.values()), axis=0)
    ylog = bool(rng.random() < 0.25)
    ylim = [0.5, float(total.max() * 5)] if ylog else [0.0, float(total.max() * 1.25 + 1)]
    spec = PlotSpec(
        id=fig_id, kind="hist_stacked",
        x=AxisSpec(q.to_dict(), q.label(), b["scale"], [float(edges[0]), float(edges[-1])]),
        y=AxisSpec({"name": "entries", "symbol": "N", "unit": "", "lo": 0.0, "hi": float(total.max()),
                    "log": ylog}, entries_label(edges, q, b["binning"]), "log" if ylog else "linear", ylim),
        series=series,
        legend_loc=str(rng.choice(["upper right", "upper left", "best"])),
        figsize=[float(rng.choice([4.5, 5.0, 6.0])), float(rng.choice([3.5, 4.0, 4.5]))],
        extra={} if b["binning"] == "equal" else {"x_binning": b["binning"]},
    )
    return spec, {"edges": edges, "components": comps}

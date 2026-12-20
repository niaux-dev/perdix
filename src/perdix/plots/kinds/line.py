"""Draw data + spec for a line plot."""

from __future__ import annotations

import numpy as np

from perdix.data.quantities import X_QUANTITIES, Y_QUANTITIES
from perdix.data.series import draw_series, round_sig
from perdix.plots.facts import fmt, join_names, unit
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec

SERIES_NAMES = [
    "Layout A", "Layout B", "Layout C", "Layout D", "baseline", "upgrade",
    "single muons", "single pions", "single electrons", "barrel", "endcap",
    "simulation", "test beam", "pitch 25 um", "pitch 50 um",
]
LEGEND_LOCS = ["best", "upper right", "upper left", "lower right", "lower left"]


def line_facts(spec: PlotSpec, data: dict) -> dict:
    x = data["x"]
    xq, yq = spec.x.quantity, spec.y.quantity
    series, statements, quoted = [], [], []
    for s in spec.series:
        y = data[s.name]
        f = {"name": s.name, "x_first": fmt(x[0]), "y_first": fmt(y[0]),
             "x_last": fmt(x[-1]), "y_last": fmt(y[-1])}
        series.append(f)
        statements.append(f"For {s.name}, it changes from {f['y_first']}{unit(yq['unit'])} at"
                          f" {f['x_first']}{unit(xq['unit'])} to {f['y_last']}{unit(yq['unit'])}"
                          f" at {f['x_last']}{unit(xq['unit'])}.")
        quoted += [f["x_first"], f["y_first"], f["x_last"], f["y_last"]]
    who = join_names([s.name for s in spec.series])
    s0 = series[0]
    return {
        "id": spec.id, "kind": spec.kind,
        "x": {"name": xq["name"], "unit": xq["unit"]},
        "y": {"name": yq["name"], "unit": yq["unit"]},
        "series": series,
        "subject": f"the {yq['name']} as a function of the {xq['name']} for {who}",
        "statements": statements,
        "abstract": (f"For {s0['name']}, the {yq['name']} changes from {s0['y_first']}{unit(yq['unit'])}"
                     f" to {s0['y_last']}{unit(yq['unit'])} over the studied range of {xq['name']}."),
        "caption": f"{yq['name'].capitalize()} versus {xq['name']} for {who}.",
        "quoted": quoted,
    }


@register_plot(
    "line",
    description="1-4 line series (optionally with markers) over 8-40 x points; "
                "linear or log axes; detector quantities with units",
    data_format="CSV, column x plus one column per series (exact plotted values)",
    facts=line_facts,
    styles=("matplotlib", "root", "paw"),
)
def make_line_plot(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict[str, np.ndarray]]:
    qx = X_QUANTITIES[rng.integers(len(X_QUANTITIES))]
    qy = Y_QUANTITIES[rng.integers(len(Y_QUANTITIES))]
    xlog = bool(qx.log and qx.lo > 0 and rng.random() < 0.6)
    ylog = bool(qy.log and qy.lo > 0 and rng.random() < 0.4)

    n = int(rng.integers(8, 41))
    x = np.geomspace(qx.lo, qx.hi, n) if xlog else np.linspace(qx.lo, qx.hi, n)
    x = round_sig(x)
    u = (np.log(x / qx.lo) / np.log(qx.hi / qx.lo)) if xlog else (x - qx.lo) / (qx.hi - qx.lo)

    nser = int(rng.integers(1, 5))
    names = list(rng.choice(SERIES_NAMES, size=nser, replace=False))
    noise = float(rng.choice([0.0, 0.0, 0.01, 0.03]))
    columns: dict[str, np.ndarray] = {"x": x}
    series = []
    for name in names:
        y, gen = draw_series(rng, x, u, qy.lo, qy.hi, noise)
        columns[str(name)] = y
        series.append(SeriesSpec(name=str(name), generator=gen))

    ys = np.concatenate([columns[s.name] for s in series])
    ypad = 0.08 * (ys.max() - ys.min() or 1.0)
    ylim = [float(ys.min() - ypad), float(ys.max() + ypad)]
    if ylog:
        ylim = [float(ys.min() / 1.3), float(ys.max() * 1.3)]
    spec = PlotSpec(
        id=fig_id,
        kind="line",
        x=AxisSpec(qx.to_dict(), qx.label(), "log" if xlog else "linear", [float(x.min()), float(x.max())]),
        y=AxisSpec(qy.to_dict(), qy.label(), "log" if ylog else "linear", ylim),
        series=series,
        legend_loc=str(rng.choice(LEGEND_LOCS)),
        figsize=[float(rng.choice([4.0, 4.5, 5.0, 6.0])), float(rng.choice([3.0, 3.5, 4.0]))],
    )
    return spec, columns

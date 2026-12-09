"""`multipanel`: a grid of 2-4 line panels sharing one x quantity, labelled (a), (b), ..."""

from __future__ import annotations

import numpy as np

from perdix.data.quantities import X_QUANTITIES, Y_QUANTITIES
from perdix.data.series import draw_series, round_sig
from perdix.plots.axes import axis_rng, can_log, log_lim
from perdix.plots.facts import fmt, join_names, unit
from perdix.plots.kinds.line import SERIES_NAMES
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec

LAYOUTS = {2: [[1, 2], [2, 1]], 3: [[1, 3], [3, 1]], 4: [[2, 2]]}


def multipanel_facts(spec: PlotSpec, data: dict) -> dict:
    xq = spec.x.quantity
    x = data["x"]
    x0, x1 = fmt(x[0]), fmt(x[-1])
    statements, quoted, panels = [], [x0, x1], []
    for pinfo, pdata in zip(spec.extra["panels"], data["panels"]):
        yq = pinfo["y"]["quantity"]
        name = next(iter(pdata["series"]))
        v = pdata["series"][name]
        a, b = fmt(v[0]), fmt(v[-1])
        panels.append({"label": pinfo["label"], "quantity": yq["name"], "series": list(pdata["series"]),
                       "first": a, "last": b})
        statements.append(f"Panel {pinfo['label']} shows the {yq['name']}; for {name} it goes from {a} to"
                          f" {b}{unit(yq['unit'])} between {x0} and {x1}{unit(xq['unit'])}.")
        quoted += [a, b]
    qs = join_names([p["quantity"] for p in panels])
    names = sorted({s for p in panels for s in p["series"]})
    return {
        "id": spec.id, "kind": spec.kind, "layout": spec.extra["layout"],
        "x": {"name": xq["name"], "unit": xq["unit"]}, "panels": panels,
        "subject": f"the {qs} as a function of the {xq['name']} in {len(panels)} panels",
        "statements": statements,
        "abstract": f"The {qs} are studied as a function of the {xq['name']}.",
        "caption": f"{qs.capitalize()} versus {xq['name']} for {join_names(names)}, panels "
                   f"{spec.extra['panels'][0]['label']} to {spec.extra['panels'][-1]['label']}.",
        "quoted": quoted,
    }


@register_plot(
    "multipanel",
    description="grid of 2-4 line panels (1x2, 2x1, 1x3, 3x1 or 2x2) sharing one x quantity, each with its own "
                "y quantity (linear or log) and 1-3 series, panels labelled (a), (b), ...; shared or repeated x labels",
    data_format="JSON: x (n), panels [{label, series {name: values (n)}}] in reading order; axes in the spec's extra.panels",
    facts=multipanel_facts,
    file_format="json",
)
def make_multipanel(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict]:
    qx = X_QUANTITIES[rng.integers(len(X_QUANTITIES))]
    npan = int(rng.integers(2, 5))
    layout = LAYOUTS[npan][int(rng.integers(len(LAYOUTS[npan])))]
    xlog = bool(qx.log and rng.random() < 0.4)
    n = int(rng.integers(8, 31))
    x = round_sig(np.geomspace(qx.lo, qx.hi, n) if xlog else np.linspace(qx.lo, qx.hi, n))
    u = (np.log(x / qx.lo) / np.log(qx.hi / qx.lo)) if xlog else (x - qx.lo) / (qx.hi - qx.lo)
    names = [str(v) for v in rng.choice(SERIES_NAMES, size=int(rng.integers(1, 4)), replace=False)]
    yqs = [Y_QUANTITIES[k] for k in rng.choice(len(Y_QUANTITIES), size=npan, replace=False)]
    panels_spec, panels_data, gens = [], [], []
    arng = axis_rng(rng)
    for k, qy in enumerate(yqs):
        ylog = bool(can_log(qy) and arng.random() < 0.25)
        series = {}
        for name in names:
            y, g = draw_series(rng, x, u, qy.lo, qy.hi, noise=float(rng.choice([0.0, 0.01])), log=ylog)
            series[name] = y
            gens.append(dict(g, panel=k, series=name))
        allv = np.concatenate(list(series.values()))
        pad = 0.08 * (allv.max() - allv.min() or 1)
        lim = log_lim(allv.min() / 1.3, allv.max() * 1.3) if ylog else \
            [float(allv.min() - pad), float(allv.max() + pad)]
        label = f"({chr(ord('a') + k)})"
        panels_spec.append({"label": label, "y": {"quantity": qy.to_dict(), "label": qy.label(),
                                                  "scale": "log" if ylog else "linear", "lim": lim}})
        panels_data.append({"label": label, "series": series})
    rows, cols = layout
    spec = PlotSpec(
        id=fig_id, kind="multipanel",
        x=AxisSpec(qx.to_dict(), qx.label(), "log" if xlog else "linear", [float(x.min()), float(x.max())]),
        series=[SeriesSpec(name=nm, generator={"panels": [g for g in gens if g["series"] == nm]}) for nm in names],
        legend_loc=str(rng.choice(["best", "upper right", "lower right"])),
        figsize=[float(2.8 * cols + 0.6), float(2.3 * rows + 0.4)],
        extra={"layout": layout, "panels": panels_spec, "sharex": bool(rows > 1 and rng.random() < 0.6)},
    )
    return spec, {"x": x, "panels": panels_data}

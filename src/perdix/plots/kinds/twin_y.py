"""`twin_y`: two quantities against one x axis, on a left and a right y axis."""

from __future__ import annotations

import numpy as np

from perdix.data.quantities import X_QUANTITIES, Y_QUANTITIES
from perdix.data.series import draw_series, round_sig
from perdix.plots.axes import axis_rng, can_log
from perdix.plots.facts import fmt, unit
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec


def twin_y_facts(spec: PlotSpec, data: dict) -> dict:
    x = data["x"]
    xq, lq, rq = spec.x.quantity, spec.y.quantity, spec.extra["y2"]["quantity"]
    xu = unit(xq["unit"])
    vals = {k: (fmt(data[k][0]), fmt(data[k][-1])) for k in ("left", "right")}
    x0, x1 = fmt(x[0]), fmt(x[-1])
    return {
        "id": spec.id, "kind": spec.kind,
        "x": {"name": xq["name"], "unit": xq["unit"]},
        "left": {"name": lq["name"], "unit": lq["unit"], "first": vals["left"][0], "last": vals["left"][1]},
        "right": {"name": rq["name"], "unit": rq["unit"], "first": vals["right"][0], "last": vals["right"][1]},
        "subject": f"the {lq['name']} (left axis) and the {rq['name']} (right axis) as a function of the {xq['name']}",
        "statements": [
            f"Between {x0}{xu} and {x1}{xu}, the {lq['name']} changes from {vals['left'][0]} to"
            f" {vals['left'][1]}{unit(lq['unit'])}.",
            f"Over the same range the {rq['name']} goes from {vals['right'][0]} to {vals['right'][1]}{unit(rq['unit'])}.",
        ],
        "abstract": f"Both the {lq['name']} and the {rq['name']} are studied as a function of the {xq['name']}.",
        "caption": f"{lq['name'].capitalize()} (left axis) and {rq['name']} (right axis) versus {xq['name']}.",
        "quoted": [x0, x1, vals["left"][0], vals["left"][1], vals["right"][0], vals["right"][1]],
    }


@register_plot(
    "twin_y",
    description="two different quantities against one x axis, one on the left and one on the right y axis "
                "(twinx), each axis coloured like its curve; 8-40 points; linear or log x, each y axis "
                "linear or log",
    data_format="CSV: x, left, right; the right axis is described in the spec's extra.y2",
    facts=twin_y_facts,
)
def make_twin_y(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict[str, np.ndarray]]:
    qx = X_QUANTITIES[rng.integers(len(X_QUANTITIES))]
    i, j = rng.choice(len(Y_QUANTITIES), size=2, replace=False)
    ql, qr = Y_QUANTITIES[i], Y_QUANTITIES[j]
    n = int(rng.integers(8, 41))
    xlog = bool(qx.log and rng.random() < 0.4)
    x = round_sig(np.geomspace(qx.lo, qx.hi, n) if xlog else np.linspace(qx.lo, qx.hi, n))
    u = (np.log(x / qx.lo) / np.log(qx.hi / qx.lo)) if xlog else (x - qx.lo) / (qx.hi - qx.lo)
    arng = axis_rng(rng)
    llog = bool(can_log(ql) and arng.random() < 0.25)
    rlog = bool(can_log(qr) and arng.random() < 0.25)
    left, gl = draw_series(rng, x, u, ql.lo, ql.hi, noise=float(rng.choice([0.0, 0.01])), log=llog)
    right, gr = draw_series(rng, x, u, qr.lo, qr.hi, noise=float(rng.choice([0.0, 0.01])), log=rlog)

    def lim(v, log=False):
        if log:
            return [float(v.min() / 1.3), float(v.max() * 1.3)]
        pad = 0.08 * (v.max() - v.min() or 1)
        return [float(v.min() - pad), float(v.max() + pad)]

    spec = PlotSpec(
        id=fig_id, kind="twin_y",
        x=AxisSpec(qx.to_dict(), qx.label(), "log" if xlog else "linear", [float(x.min()), float(x.max())]),
        y=AxisSpec(ql.to_dict(), ql.label(), "log" if llog else "linear", lim(left, llog)),
        series=[SeriesSpec(name="left", generator=gl), SeriesSpec(name="right", generator=gr)],
        legend_loc=str(rng.choice(["best", "upper center", "lower center"])),
        figsize=[float(rng.choice([4.5, 5.0, 6.0])), float(rng.choice([3.0, 3.5, 4.0]))],
        extra={"y2": {"quantity": qr.to_dict(), "label": qr.label(), "scale": "log" if rlog else "linear",
                      "lim": lim(right, rlog)}},
    )
    return spec, {"x": x, "left": left, "right": right}

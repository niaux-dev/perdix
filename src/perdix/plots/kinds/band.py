"""`band`: central curve(s) with a shaded uncertainty band, optionally with data points."""

from __future__ import annotations

import numpy as np

from perdix.data.quantities import X_QUANTITIES, Y_QUANTITIES
from perdix.data.series import draw_series, round_sig
from perdix.plots.axes import axis_rng, can_log, log_lim
from perdix.plots.facts import fmt, join_names, unit
from perdix.plots.kinds.line import LEGEND_LOCS
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec

BAND_NAMES = ["prediction", "simulation", "fit", "NLO calculation", "parametrisation", "model A", "model B"]


def band_facts(spec: PlotSpec, data: dict) -> dict:
    x = data["x"]
    xq, yq = spec.x.quantity, spec.y.quantity
    yu, xu = unit(yq["unit"]), unit(xq["unit"])
    statements, quoted, series = [], [], []
    for s in spec.series:
        c, lo, hi = data[s.name], data[f"{s.name}:lo"], data[f"{s.name}:hi"]
        f = {"name": s.name, "x_first": fmt(x[0]), "c_first": fmt(c[0]), "lo_first": fmt(lo[0]),
             "hi_first": fmt(hi[0]), "x_last": fmt(x[-1]), "c_last": fmt(c[-1]), "lo_last": fmt(lo[-1]),
             "hi_last": fmt(hi[-1])}
        series.append(f)
        statements.append(f"The {s.name} gives {f['c_first']}{yu} at {f['x_first']}{xu}, with a band from"
                          f" {f['lo_first']} to {f['hi_first']}{yu}, and {f['c_last']}{yu} at {f['x_last']}{xu}"
                          f" (band {f['lo_last']} to {f['hi_last']}{yu}).")
        quoted += [f[k] for k in ("x_first", "c_first", "lo_first", "hi_first", "x_last", "c_last", "lo_last", "hi_last")]
    who = join_names([s.name for s in spec.series])
    pts = spec.extra.get("points_name")
    return {
        "id": spec.id, "kind": spec.kind,
        "x": {"name": xq["name"], "unit": xq["unit"]}, "y": {"name": yq["name"], "unit": yq["unit"]},
        "series": series, "band_meaning": spec.extra["band_label"], "has_points": bool(pts),
        "subject": f"the {yq['name']} as a function of the {xq['name']} for the {who}"
                   + (f", compared with {pts}" if pts else ""),
        "statements": statements,
        "abstract": f"The {series[0]['name']} predicts {series[0]['c_last']}{yu} at the highest {xq['name']}.",
        "caption": f"{yq['name'].capitalize()} versus {xq['name']}. The shaded bands show the"
                   f" {spec.extra['band_label']} of the {who}." + (f" Points show {pts}." if pts else ""),
        "quoted": quoted,
    }


@register_plot(
    "band",
    description="1-2 central curves with shaded uncertainty bands (fill_between), optionally with "
                "data points on top; linear or log x, linear or log y (relative band)",
    data_format="CSV: x, per curve '<name>', '<name>:lo', '<name>:hi'; optional 'points', 'points:err'",
    facts=band_facts,
    styles=("matplotlib", "root", "paw"),
)
def make_band(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict[str, np.ndarray]]:
    qx = X_QUANTITIES[rng.integers(len(X_QUANTITIES))]
    qy = Y_QUANTITIES[rng.integers(len(Y_QUANTITIES))]
    xlog = bool(qx.log and qx.lo > 0 and rng.random() < 0.5)
    ylog = bool(can_log(qy) and axis_rng(rng).random() < 0.3)
    n = int(rng.integers(20, 61))
    x = round_sig(np.geomspace(qx.lo, qx.hi, n) if xlog else np.linspace(qx.lo, qx.hi, n))
    u = (np.log(x / qx.lo) / np.log(qx.hi / qx.lo)) if xlog else (x - qx.lo) / (qx.hi - qx.lo)
    ncurves = int(rng.integers(1, 3))
    names = [str(v) for v in rng.choice(BAND_NAMES, size=ncurves, replace=False)]
    cols: dict[str, np.ndarray] = {"x": x}
    series = []
    for name in names:
        c, gen = draw_series(rng, x, u, qy.lo, qy.hi, noise=0.0, log=ylog)
        w0, w1 = rng.uniform(0.02, 0.12, 2) * (qy.hi - qy.lo)
        width = w0 + (w1 - w0) * u
        asym = float(rng.uniform(0.7, 1.3))
        cols[name] = c
        if ylog:  # relative band: a factor down and up, as wide on the page everywhere
            f = 1.0 + 3.0 * (w0 + (w1 - w0) * u) / (qy.hi - qy.lo)
            lo, hi = c / f, c * f ** asym
        else:
            lo, hi = c - width, c + width * asym
            if qy.lo >= 0:  # physical quantities (resolutions, efficiencies, ...) stay non-negative
                lo = np.maximum(lo, 0.0)
        cols[f"{name}:lo"] = round_sig(lo)
        cols[f"{name}:hi"] = round_sig(hi)
        series.append(SeriesSpec(name=name, generator=dict(gen, width=[float(w0), float(w1)], asym=asym)))
    points_name = None
    if rng.random() < 0.5:
        points_name = str(rng.choice(["data", "test-beam data", "measurement"]))
        ref = cols[names[0]]
        err = np.abs(ref) * (0.1 if ylog else 0.04) + (0.0 if ylog else 0.01 * (qy.hi - qy.lo))
        cols["points"] = round_sig(ref + rng.normal(0, 1, n) * err)
        cols["points:err"] = round_sig(err)
    allv = np.concatenate([v for k, v in cols.items() if k != "x" and k != "points:err"])
    if "points" in cols:
        allv = np.concatenate([allv, cols["points"] + cols["points:err"], cols["points"] - cols["points:err"]])
    pad = 0.08 * (allv.max() - allv.min() or 1)
    ylim = log_lim(allv.min() / 1.3, allv.max() * 1.3) if ylog else \
        [float(allv.min() - pad), float(allv.max() + pad)]
    spec = PlotSpec(
        id=fig_id, kind="band",
        x=AxisSpec(qx.to_dict(), qx.label(), "log" if xlog else "linear", [float(x.min()), float(x.max())]),
        y=AxisSpec(qy.to_dict(), qy.label(), "log" if ylog else "linear", ylim),
        series=series,
        legend_loc=str(rng.choice(LEGEND_LOCS)),
        figsize=[float(rng.choice([4.0, 4.5, 5.0, 6.0])), float(rng.choice([3.0, 3.5, 4.0]))],
        extra={"band_label": str(rng.choice(["68% uncertainty band", "±1σ uncertainty", "systematic uncertainty",
                                             "scale uncertainty"])),
               "points_name": points_name},
    )
    return spec, cols

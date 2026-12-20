"""`markers`: data points with error bars (measurement-style plots)."""

from __future__ import annotations

import numpy as np

from perdix.data.quantities import X_QUANTITIES, Y_QUANTITIES
from perdix.data.series import draw_series, round_sig
from perdix.plots.axes import axis_rng, can_log
from perdix.plots.facts import fmt, join_names, unit
from perdix.plots.kinds.line import LEGEND_LOCS, SERIES_NAMES
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec


def markers_facts(spec: PlotSpec, data: dict) -> dict:
    x = data["x"]
    xq, yq = spec.x.quantity, spec.y.quantity
    yu, xu = unit(yq["unit"]), unit(xq["unit"])
    series, statements, quoted = [], [], []
    for s in spec.series:
        y, e = data[s.name], data[f"{s.name}:yerr"]
        f = {"name": s.name, "x_first": fmt(x[0]), "y_first": fmt(y[0]), "err_first": fmt(e[0], 2),
             "x_last": fmt(x[-1]), "y_last": fmt(y[-1]), "err_last": fmt(e[-1], 2)}
        series.append(f)
        statements.append(f"For {s.name}, the measured value is {f['y_first']} ± {f['err_first']}{yu} at"
                          f" {f['x_first']}{xu} and {f['y_last']} ± {f['err_last']}{yu} at {f['x_last']}{xu}.")
        quoted += [f["y_first"], f["err_first"], f["x_first"], f["y_last"], f["err_last"], f["x_last"]]
    who = join_names([s.name for s in spec.series])
    s0 = series[0]
    return {
        "id": spec.id, "kind": spec.kind,
        "x": {"name": xq["name"], "unit": xq["unit"]},
        "y": {"name": yq["name"], "unit": yq["unit"]},
        "series": series, "has_xerr": "xerr" in data,
        "subject": f"the measured {yq['name']} as a function of the {xq['name']} for {who}",
        "statements": statements,
        "abstract": (f"The measured {yq['name']} for {s0['name']} is {s0['y_first']} ± {s0['err_first']}{yu}"
                     f" at the lowest {xq['name']}."),
        "caption": f"Measured {yq['name']} versus {xq['name']} for {who}. Error bars show the uncertainties.",
        "quoted": quoted,
    }


@register_plot(
    "markers",
    description="1-3 series of data points with symmetric y error bars (optional x error bars); "
                "6-25 points; linear or log x, linear or log y (relative errors)",
    data_format="CSV, column x (and xerr if present), per series a value column and a '<series>:yerr' column",
    facts=markers_facts,
    styles=("matplotlib", "root", "paw"),
)
def make_markers_plot(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict[str, np.ndarray]]:
    qx = X_QUANTITIES[rng.integers(len(X_QUANTITIES))]
    qy = Y_QUANTITIES[rng.integers(len(Y_QUANTITIES))]
    xlog = bool(qx.log and qx.lo > 0 and rng.random() < 0.5)
    ylog = bool(can_log(qy) and axis_rng(rng).random() < 0.3)

    n = int(rng.integers(6, 26))
    x = np.geomspace(qx.lo, qx.hi, n) if xlog else np.linspace(qx.lo, qx.hi, n)
    if not xlog:  # measurements are rarely on an exact grid
        x = x + rng.uniform(-0.2, 0.2, n) * (x[1] - x[0])
        x = np.clip(np.sort(x), qx.lo, qx.hi)
    x = round_sig(x)
    u = (np.log(x / qx.lo) / np.log(qx.hi / qx.lo)) if xlog else (x - qx.lo) / (qx.hi - qx.lo)

    columns: dict[str, np.ndarray] = {"x": x}
    if rng.random() < 0.3:
        half = np.diff(x).min() / 2 if xlog is False else 0.0
        if half > 0:
            columns["xerr"] = round_sig(np.full(n, half * rng.uniform(0.3, 0.9)))

    nser = int(rng.integers(1, 4))
    names = [str(v) for v in rng.choice(SERIES_NAMES, size=nser, replace=False)]
    rel_err = float(rng.uniform(0.02, 0.08))
    series = []
    for name in names:
        y, gen = draw_series(rng, x, u, qy.lo, qy.hi, noise=rel_err / 2, log=ylog)
        rel = np.abs(rng.normal(rel_err, rel_err / 4, n))
        # on a log axis the errors are relative (and below the value, so the bar stays positive)
        err = round_sig(np.minimum(3 * rel, 0.6) * y if ylog else rel * (qy.hi - qy.lo) + 1e-3 * (qy.hi - qy.lo))
        columns[name] = y
        columns[f"{name}:yerr"] = err
        series.append(SeriesSpec(name=name, generator=dict(gen, rel_err=rel_err)))

    lo = min(float((columns[s.name] - columns[f"{s.name}:yerr"]).min()) for s in series)
    hi = max(float((columns[s.name] + columns[f"{s.name}:yerr"]).max()) for s in series)
    pad = 0.08 * (hi - lo or 1.0)
    ylim = [lo / 1.3, hi * 1.3] if ylog else [lo - pad, hi + pad]
    xpad = 0.03 * (x.max() - x.min())
    xlim = [float(x.min() / 1.15), float(x.max() * 1.15)] if xlog else [float(x.min() - xpad), float(x.max() + xpad)]
    spec = PlotSpec(
        id=fig_id, kind="markers",
        x=AxisSpec(qx.to_dict(), qx.label(), "log" if xlog else "linear", xlim),
        y=AxisSpec(qy.to_dict(), qy.label(), "log" if ylog else "linear", ylim),
        series=series,
        legend_loc=str(rng.choice(LEGEND_LOCS)),
        figsize=[float(rng.choice([4.0, 4.5, 5.0, 6.0])), float(rng.choice([3.0, 3.5, 4.0]))],
    )
    return spec, columns

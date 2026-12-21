"""PAW drawer for `twin_y`: the left quantity in a NULL frame with GRAPH; the right one mapped
onto the left axis' coordinates and drawn with GRAPH too, and its axis drawn by hand on the
right edge of the frame in picture coordinates (SELNT 1, cm): axis line, ticks, labels (ITX)
and the title turned by 90 degrees, as PAW users made second axes (the AXIS command's label
sizes do not follow SET VSIZ). In colour figures each axis may take its curve's colour
(SET YCOL for the left one).
"""

from __future__ import annotations

import numpy as np
from matplotlib.ticker import MaxNLocator

from perdix.plots.spec import AxisSpec
from perdix.plots.styles.paw import (COLOUR_HEX, MARKER_UNIT_CM, axis_titles, drawer, fmt, label_chars,
                                     null_frame, paw_text)

TICK_CM = 0.3          # PAW's default tick length (SET YTIC)


def _y2(spec) -> AxisSpec:
    y2 = spec.extra["y2"]
    return AxisSpec(y2["quantity"], y2["label"], y2["scale"], list(y2["lim"]))


def _margins(spec, data, software, rng):
    return {"right_chars": label_chars(_y2(spec))}


def _ticks(axis: AxisSpec) -> tuple[list[float], list[float], list[str]]:
    """Major tick values, minor tick values and labels (PAW text) of a right axis."""
    lo, hi = axis.lim
    if axis.scale == "log":
        e0, e1 = int(np.floor(np.log10(lo))), int(np.ceil(np.log10(hi)))
        major = [10.0 ** e for e in range(e0, e1 + 1) if lo <= 10.0 ** e <= hi]
        minor = [k * 10.0 ** e for e in range(e0, e1 + 1) for k in range(2, 10) if lo <= k * 10.0 ** e <= hi]
        labels = ["1" if v == 1 else ("10" if v == 10 else f"10^{int(round(np.log10(v)))}!") for v in major]
        if len(major) < 2:          # less than a decade: 1, 2 and 5 times a power of ten, as numbers
            steps = [k * 10.0 ** e for e in range(e0, e1 + 1) for k in range(1, 10) if lo <= k * 10.0 ** e <= hi]
            major = [v for v in steps if round(v / 10.0 ** np.floor(np.log10(v) + 1e-9)) in (1, 2, 5)]
            if len(major) < 2:
                major = steps
            minor = [v for v in steps if v not in major]
            labels = [f"{v:.10g}" for v in major]
        return major, minor, labels
    major = [float(v) for v in MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]).tick_values(lo, hi)
             if lo - 1e-9 * (hi - lo) <= v <= hi + 1e-9 * (hi - lo)]
    step = major[1] - major[0] if len(major) > 1 else hi - lo
    sub = 4 if round(step / 10 ** np.floor(np.log10(step)), 3) == 2 else 5
    minor = [v for v in np.arange(major[0] - step, hi + step, step / sub) if lo <= v <= hi]
    labels = [f"{v:.10g}" if abs(v) > 1e-12 * step else "0" for v in major]
    return major, minor, labels


@drawer("twin_y", margins=_margins)
def draw_twin_y(m, spec, data, rng, ctx):
    colour = ctx["colour"]
    c1, c2 = (4, 2) if colour else (1, 1)
    lt1, lt2 = (1, 1) if colour else (1, 2)
    mt1, mt2 = (int(v) for v in rng.choice([20, 21, 22, 24, 25, 26], size=2, replace=False))
    with_markers = bool(rng.random() < 0.5)
    color_axes = colour and bool(rng.random() < 0.6)
    lw = int(rng.choice([1, 2]))
    show_legend = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"color_axes": color_axes, "legend": show_legend, "line_width": lw,
               "markers": [mt1, mt2] if with_markers else None,
               "series": [{"name": "left", "color": COLOUR_HEX[c1], "line_type": lt1},
                          {"name": "right", "color": COLOUR_HEX[c2], "line_type": lt2}],
               "right_axis": "drawn by hand"})
    y1, y2 = spec.y, _y2(spec)
    if color_axes:
        m(f"set ycol {c1}")
    null_frame(m, spec.x, y1)
    n = len(data["x"])
    x = m.vector(data["x"], "x")

    def f(v, ax):
        v = np.asarray(v, dtype=float)
        return np.log10(v) if ax.scale == "log" else v

    # the right values in the left axis' coordinates
    a0, a1 = f(y1.lim, y1)
    b0, b1 = f(y2.lim, y2)
    mapped = a0 + (f(data["right"], y2) - b0) / (b1 - b0) * (a1 - a0)
    if y1.scale == "log":
        mapped = 10.0 ** mapped
    opt = "LP" if with_markers else "L"
    for vals, ci, lt, mt in ((data["left"], c1, lt1, mt1), (mapped, c2, lt2, mt2)):
        y = m.vector(vals, "y")
        m(f"igset plci {ci}", f"igset ltyp {lt}", f"igset lwid {lw}")
        if with_markers:
            m(f"igset pmci {ci}", f"igset mtyp {mt}", f"igset mscf {fmt(0.18 / MARKER_UNIT_CM)}")
        m(f"graph {n} {x} {y} '{opt}'")
    m("igset ltyp 1", "igset lwid 1", "igset plci 1")
    axis_titles(m, ctx, spec.x.label, y1.label)
    if color_axes:
        m("set ycol 1")
    # the right axis, in cm
    x0, fy0, x1, fy1 = ctx["frame"]
    major, minor, labels = _ticks(y2)

    def ypos(v):
        return fy0 + (f(v, y2) - b0) / (b1 - b0) * (fy1 - fy0)

    ac = c2 if color_axes else 1
    vsiz, asiz, sw = ctx["vsiz"], ctx["asiz"], ctx["software"]
    m("selnt 1", f"igset plci {ac}", "igset lwid 1", f"dline {fmt(x1)} {fmt(x1)} {fmt(fy0)} {fmt(fy1)}")
    for v in minor:
        m(f"dline {fmt(x1 - TICK_CM / 2)} {fmt(x1)} {fmt(ypos(v))} {fmt(ypos(v))}")
    for v in major:
        m(f"dline {fmt(x1 - TICK_CM)} {fmt(x1)} {fmt(ypos(v))} {fmt(ypos(v))}")
    m(f"igset chhe {fmt(vsiz)}", f"igset txci {ac}", "igset txal 12")
    for v, lab in zip(major, labels):
        m(f"itx {fmt(x1 + ctx['xval'])} {fmt(ypos(v))} '{lab}'")
    width = max((len(lab.replace("^", "").replace("!", "")) for lab in labels), default=1) * 0.85 * ctx["char_w"]
    title = paw_text(y2.label, sw)
    m(f"igset chhe {fmt(asiz)}", "igset tang 90", "igset txal 31",   # turned: the text lies right of the point
      f"itx {fmt(x1 + ctx['xval'] + width + 0.25)} {fmt(fy1)} '{title}'",
      "igset tang 0", "igset txci 1", "igset plci 1")
    ch["labels_drawn"]["y2"] = title.replace("''", "'")
    ch["y2_ticks"] = [float(v) for v in major]
    entries = []
    for nm, ci, lt, mt in ((y1.quantity["name"], c1, lt1, mt1), (y2.quantity["name"], c2, lt2, mt2)):
        sample = {"line": {"ci": ci, "lt": lt, "lw": lw}}
        if with_markers:
            sample["marker"] = {"ci": ci, "mt": mt, "size_cm": 0.18}
        entries.append((sample, nm))
    return entries if show_legend else None

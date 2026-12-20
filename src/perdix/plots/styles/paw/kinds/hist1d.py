"""PAW drawer for `hist1d`: HISTOGRAM/CREATE (/1DHISTO or /BINS for variable bins),
PUT_VECT/CONTENTS, HISTOGRAM/PLOT as a step line, hatched, filled or with errors ("E")."""

from __future__ import annotations

import numpy as np

from perdix.plots.styles.paw import (COLOUR_HEX, HATCHES, MARKERS, axis_titles, colour_or_black,
                                     drawer, fmt, paw_text, set_scales)

MODES = ["step", "hatched", "filled", "points"]


def book(m, hid: int, edges, counts, title: str, errors=None) -> None:
    """Book histogram `hid` with these bins and fill it from vectors."""
    edges = np.asarray(edges, dtype=float)
    widths = np.diff(edges)
    n = len(widths)
    if np.allclose(widths, widths[0], rtol=1e-6, atol=0):
        m(f"histogram/create/1dhisto {hid} '{title}' {n} {fmt(edges[0])} {fmt(edges[-1])}")
    else:
        e = m.vector(edges, "e")
        m(f"histogram/create/bins {hid} '{title}' {n} {e}")
    c = m.vector(counts, "c")
    m(f"histogram/put_vect/contents {hid} {c}")
    if errors is not None:
        er = m.vector(errors, "s")
        m(f"histogram/put_vect/errors {hid} {er}")


@drawer("hist1d")
def draw_hist1d(m, spec, data, rng, ctx):
    mode = MODES[int(rng.integers(len(MODES)))]
    ci = colour_or_black(ctx, int(rng.integers(3)))
    show_stat = bool(rng.random() < 0.35)
    x_as_htitle = bool(rng.random() < 0.4)     # PAW prints the histogram title under the x axis
    show_legend = bool(rng.random() < 0.4) and not show_stat
    lw = int(rng.choice([1, 2, 3]))
    hatch = int(rng.choice(HATCHES))
    marker = int(rng.choice(MARKERS[:3]))
    ch = ctx["choices"]
    ch.update({"mode": mode, "color": COLOUR_HEX[ci], "stat_box": show_stat, "legend": show_legend,
               "x_label_as_histogram_title": x_as_htitle, "line_width": lw})
    counts = np.asarray(data["counts"], dtype=float)
    sw = ctx["software"]
    title = paw_text(spec.x.label, sw) if x_as_htitle else paw_text(spec.series[0].name, sw)
    errors = np.sqrt(np.clip(counts, 0, None)) if mode == "points" else None
    book(m, 10, data["edges"], counts, title, errors)
    m(f"histogram/set/minimum 10 {fmt(spec.y.lim[0])}", f"histogram/set/maximum 10 {fmt(spec.y.lim[1])}")
    set_scales(m, spec.x, spec.y)
    if x_as_htitle:
        m("opt htit", f"set yhti {fmt(ctx['ylab'])}", f"set tsiz {fmt(ctx['asiz'])}")
    if show_stat:
        m("opt stat")
    m(f"set hcol {ci}", f"set hwid {lw}")
    if mode == "hatched":
        ch["hatch"] = hatch
        m(f"set htyp {hatch}")
    elif mode == "filled":
        if ctx["colour"]:
            fill = ci
        else:                       # a grey, defined the PAW way
            grey = float(rng.choice([0.6, 0.75, 0.85]))
            fill = 20
            m(f"color_table 20 {grey} {grey} {grey}")
            ch["grey"] = grey
        ch["fill_color_index"] = fill
        m(f"set hcol {1000 + fill}")
    if mode == "points":
        ch["marker"] = marker
        ksiz = 0.16 + 0.04 * int(rng.integers(3))
        m(f"set mtyp {marker}", f"set ksiz {fmt(ksiz)}", f"set pmci {ci}")
        m("histogram/plot 10 E")
    else:
        m("histogram/plot 10")
    m("set htyp 0", "set hcol 1", "set hwid 1", "opt nsta", "opt utit")
    axis_titles(m, ctx, None if x_as_htitle else spec.x.label, spec.y.label)
    if not show_legend:
        return None
    if mode == "points":
        sample = {"marker": {"ci": ci, "mt": marker, "size_cm": ksiz}, "line": {"ci": ci}}
    elif mode == "hatched":
        sample = {"fill": {"ci": ci, "fais": 3, "fasi": hatch}}
    elif mode == "filled":
        sample = {"fill": {"ci": ch["fill_color_index"], "fais": 1}}
    else:
        sample = {"line": {"ci": ci, "lw": lw}}
    return [(sample, spec.series[0].name)]

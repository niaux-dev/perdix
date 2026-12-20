"""PAW drawer for `hist2d`.

Equal bins on linear axes: HISTOGRAM/CREATE/2DHISTO, filled from a vector (x fastest), drawn
with HISTOGRAM/PLOT 'BOX' (box area grows with the content), 'COL' or 'COLZ' (colour cells,
with PAW's colour scale on the right). HBOOK has no variable-bin or log-binned 2D histograms,
so those are drawn as a NULL frame with one fill area (FA) per bin, coloured (or sized, for
boxes) by the content, as PAW users drew them from ntuples. Black and white figures use a
grey ramp (COLOR_TABLE 8-23, SET NCOL 16) or boxes. A log colour scale is OPT LOGZ, which
needs the histogram minimum set above zero.
"""

from __future__ import annotations

import numpy as np

from perdix.plots.styles.paw import axis_titles, drawer, fmt, null_frame, world

GREY_STEPS = 16
# colour ramp for fill-area cells (light to dark, like PAW's COL palette runs white -> black)
HEAT = [(1.0, 1.0, 0.85), (1.0, 0.9, 0.4), (1.0, 0.7, 0.0), (1.0, 0.45, 0.0), (0.9, 0.15, 0.0),
        (0.7, 0.0, 0.2), (0.45, 0.0, 0.4), (0.2, 0.0, 0.35)]


def _equal(edges) -> bool:
    w = np.diff(np.asarray(edges, dtype=float))
    return bool(np.allclose(w, w[0], rtol=1e-6, atol=0))


def _margins(spec, data, software, rng):
    """Picks the drawing (it decides whether PAW's colour scale needs room on the right)."""
    as_hist = spec.x.scale == "linear" and spec.y.scale == "linear" \
        and _equal(data["x_edges"]) and _equal(data["y_edges"])
    r = float(rng.random())
    mode = "box" if r < 0.25 else ("col" if r < 0.45 else "colz")
    if not as_hist and mode == "colz":
        mode = "col"
    out = {"mode": mode, "as_hist": as_hist}
    if mode == "colz":
        top = int(np.max(data["counts"]))
        out["right_chars"] = len(str(top)) + 1
        out["right_extra"] = 1.2             # the colour bar itself
    return out


def _levels(counts, logz: bool) -> tuple[float, float]:
    c = np.asarray(counts, dtype=float)
    hi = float(c.max()) if c.max() > 0 else 1.0
    lo = 0.5 if logz else 0.0
    return lo, hi


@drawer("hist2d", margins=_margins)
def draw_hist2d(m, spec, data, rng, ctx):
    hook = ctx["hook"]
    mode, as_hist = hook["mode"], hook["as_hist"]
    # box sizes on a log scale hardly differ: PAW users drew boxes linear
    logz = spec.extra.get("z_scale") == "log" and mode != "box"
    counts = np.asarray(data["counts"], dtype=float)
    xe, ye = np.asarray(data["x_edges"], float), np.asarray(data["y_edges"], float)
    nx, ny = counts.shape
    colour = ctx["colour"]
    # colour cells: PAW's own palette (or a heat ramp for fill areas); greys in black and white
    palette = ("PAW default" if as_hist else "heat") if colour else "grey ramp"
    ch = ctx["choices"]
    ch.update({"mode": mode.upper(), "log_z": logz, "colorbar": mode == "colz"})
    if mode != "box":
        ch["palette"] = palette
    if palette == "grey ramp" and mode != "box":
        for k in range(GREY_STEPS):
            g = 1 - (k + 1) / (GREY_STEPS + 1)
            m(f"color_table {8 + k} {fmt(g)} {fmt(g)} {fmt(g)}")
        m(f"set ncol {GREY_STEPS}")
    m(f"opt {'logz' if logz else 'linz'}")
    if as_hist:
        ch["drawn_as"] = "histogram"
        m(f"histogram/create/2dhisto 20 ' ' {nx} {fmt(xe[0])} {fmt(xe[-1])} {ny} {fmt(ye[0])} {fmt(ye[-1])}")
        c = m.vector(counts.T.ravel(), "c")        # HBOOK order: x fastest
        m(f"histogram/put_vect/contents 20 {c}")
        if logz:
            m("histogram/set/minimum 20 0.5")
        m("opt linx", "opt liny", f"histogram/plot 20 {mode.upper()}")
    else:
        ch["drawn_as"] = "fill areas"
        null_frame(m, spec.x, spec.y)
        wx, wy = world(xe, spec.x), world(ye, spec.y)
        lo, hi = _levels(counts, logz)
        if mode == "box":
            m("igset fais 0", "igset plci 1")
        else:
            if palette == "grey ramp":
                cis = [8 + k for k in range(GREY_STEPS)]
            else:
                cis = [40 + k for k in range(len(HEAT))]
                for ci, (r, g, b) in zip(cis, HEAT):
                    m(f"color_table {ci} {r} {g} {b}")
            m("igset fais 1")
        for ix in range(nx):
            for iy in range(ny):
                v = counts[ix, iy]
                if v <= 0 or (logz and v < lo):
                    continue
                f = (np.log10(v) - np.log10(lo)) / (np.log10(hi) - np.log10(lo)) if logz else v / hi
                x0, x1, y0, y1 = wx[ix], wx[ix + 1], wy[iy], wy[iy + 1]
                if mode == "box":                    # box area proportional to the content
                    s = np.sqrt(f)
                    cx, cy, hw, hh = (x0 + x1) / 2, (y0 + y1) / 2, s * (x1 - x0) / 2, s * (y1 - y0) / 2
                    m(f"box {fmt(cx - hw)} {fmt(cx + hw)} {fmt(cy - hh)} {fmt(cy + hh)}")
                else:
                    k = min(int(f * len(cis)), len(cis) - 1)
                    m(f"igset faci {cis[k]}", f"box {fmt(x0)} {fmt(x1)} {fmt(y0)} {fmt(y1)}")
        m("igset fais 0")
    m("opt linz")
    axis_titles(m, ctx, spec.x.label, spec.y.label)
    return None

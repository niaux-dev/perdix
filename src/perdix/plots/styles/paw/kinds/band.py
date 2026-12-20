"""PAW drawer for `band`: NULL frame; each band is a fill area (FA) through lo and back along hi,
the central curve a GRAPH 'L' on top; optional data points with HPLOT/ERRORS. FA works in
world coordinates, so on a log axis the band's numbers are log10'd (GRAPH does that itself)."""

from __future__ import annotations

import numpy as np

from perdix.plots.styles.paw import (COLOUR_HEX, LINE_TYPES, area_fill, axis_titles, colour_or_black, drawer,
                                     fill_record, fill_sample, fill_styles, fmt, null_frame, world)


@drawer("band")
def draw_band(m, spec, data, rng, ctx):
    lw = int(rng.choice([1, 2]))
    outline = bool(rng.random() < 0.4)
    show_legend = bool(rng.random() < 0.85) or len(spec.series) > 1
    ch = ctx["choices"]
    ch.update({"line_width": lw, "band_outline": outline, "legend": show_legend, "series": []})
    styles = fill_styles(m, ctx, rng, len(spec.series))
    null_frame(m, spec.x, spec.y)
    xd = np.asarray(data["x"], dtype=float)
    x = m.vector(xd, "x")
    n = len(xd)
    entries = []
    for i, s in enumerate(spec.series):
        st = styles[i]
        ci = colour_or_black(ctx, i)
        lo, hi = np.asarray(data[f"{s.name}:lo"], float), np.asarray(data[f"{s.name}:hi"], float)
        px = m.vector(world(np.concatenate([xd, xd[::-1], xd[:1]]), spec.x), "bx")
        py = m.vector(world(np.concatenate([lo, hi[::-1], lo[:1]]), spec.y), "by")
        area_fill(m, st)
        m(f"fa {2 * n + 1} {px} {py}")
        if outline:
            m("igset plci 1", "igset ltyp 1", "igset lwid 1", f"pline {2 * n + 1} {px} {py}")
        lt = 1 if ctx["colour"] else LINE_TYPES[i % len(LINE_TYPES)]
        y = m.vector(data[s.name], "y")
        m(f"igset plci {ci}", f"igset ltyp {lt}", f"igset lwid {lw}", f"graph {n} {x} {y} 'L'")
        sample = fill_sample(st)
        sample["line"] = {"ci": ci, "lt": lt, "lw": lw}
        entries.append((sample, s.name))
        ch["series"].append({"name": s.name, "color": COLOUR_HEX[ci], "line_type": lt, "band": fill_record(st)})
    m("igset ltyp 1", "igset lwid 1", "igset plci 1", "igset fais 0")
    pname = spec.extra.get("points_name")
    if pname and "points" in data:
        mt = int(rng.choice([20, 21, 24]))
        ey = m.vector(data["points:err"], "ey")
        ex = m.vector(np.zeros(n), "ex")
        yp = m.vector(data["points"], "yp")
        m("set hcol 1", "set pmci 1", f"hplot/errors {x} {yp} {ex} {ey} {n} {mt} 0.2")
        entries.append(({"marker": {"ci": 1, "mt": mt, "size_cm": 0.2}, "line": {"ci": 1}}, pname))
        ch["points_marker"] = mt
    axis_titles(m, ctx, spec.x.label, spec.y.label)
    return entries if show_legend else None

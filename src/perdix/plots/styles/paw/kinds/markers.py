"""PAW drawer for `markers`: NULL frame, then HPLOT/ERRORS x y ex ey per series."""

from __future__ import annotations

import numpy as np

from perdix.plots.styles.paw import (COLOUR_HEX, MARKERS, OPEN_MARKERS, axis_titles, colour_or_black,
                                     drawer, fmt, null_frame)


@drawer("markers")
def draw_markers(m, spec, data, rng, ctx):
    open_markers = bool(rng.random() < 0.3)
    size = float(rng.choice([0.18, 0.22, 0.28]))     # marker size in cm
    show_legend = bool(rng.random() < 0.8) or len(spec.series) > 1
    ch = ctx["choices"]
    ch.update({"open_markers": open_markers, "marker_size_cm": size, "legend": show_legend, "series": []})
    null_frame(m, spec.x, spec.y)
    n = len(data["x"])
    x = m.vector(data["x"], "x")
    ex = m.vector(data["xerr"] if "xerr" in data else np.zeros(n), "ex")
    entries = []
    for i, s in enumerate(spec.series):
        ci = colour_or_black(ctx, i)
        # black and white: tell series apart by marker shape
        mt = (OPEN_MARKERS if open_markers else MARKERS)[i % len(MARKERS)]
        y = m.vector(data[s.name], "y")
        ey = m.vector(data[f"{s.name}:yerr"], "ey")
        m(f"igset plci {ci}", f"igset pmci {ci}", f"set pmci {ci}", f"set plci {ci}", f"set hcol {ci}",
          f"hplot/errors {x} {y} {ex} {ey} {n} {mt} {fmt(size)}")
        entries.append(({"marker": {"ci": ci, "mt": mt, "size_cm": size}, "line": {"ci": ci}}, s.name))
        ch["series"].append({"name": s.name, "color": COLOUR_HEX[ci], "marker": mt})
    m("igset plci 1", "igset pmci 1", "set pmci 1", "set plci 1", "set hcol 1")
    axis_titles(m, ctx, spec.x.label, spec.y.label)
    return entries if show_legend else None

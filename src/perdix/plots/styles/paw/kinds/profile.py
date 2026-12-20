"""PAW drawer for `profile`: per sample a histogram holding the means, with the uncertainties of
the means as errors (PUT_VECT/ERRORS), drawn with option 'E': PAW's error crosses show the bin
width as the x error, as for a profile histogram. Later samples are superimposed ('E S')."""

from __future__ import annotations

import numpy as np

from perdix.plots.styles.paw import (COLOUR_HEX, MARKERS, OPEN_MARKERS, axis_titles, book, colour_or_black,
                                     drawer, fmt, paw_text, set_scales)


@drawer("profile")
def draw_profile(m, spec, data, rng, ctx):
    open_markers = bool(rng.random() < 0.3)
    ksiz = float(rng.choice([0.16, 0.2, 0.25]))
    show_legend = len(spec.series) > 1 or bool(rng.random() < 0.6)
    ch = ctx["choices"]
    ch.update({"open_markers": open_markers, "marker_size_cm": ksiz, "legend": show_legend, "series": []})
    edges = np.concatenate([data["x_lo"], data["x_hi"][-1:]])
    sw = ctx["software"]
    set_scales(m, spec.x, spec.y)
    m(f"set ksiz {fmt(ksiz)}")
    entries = []
    for i, s in enumerate(spec.series):
        ci = colour_or_black(ctx, i)
        mt = (OPEN_MARKERS if open_markers else MARKERS)[i % 5]
        hid = 10 + i
        book(m, hid, edges, data[f"{s.name}:mean"], paw_text(s.name, sw), data[f"{s.name}:err"])
        # every one: a superimposed ('S') histogram is drawn on its own scale
        m(f"histogram/set/minimum {hid} {fmt(spec.y.lim[0])}", f"histogram/set/maximum {hid} {fmt(spec.y.lim[1])}")
        m(f"set mtyp {mt}", f"set pmci {ci}", f"set hcol {ci}", f"set plci {ci}",
          f"histogram/plot {hid} {'E' if i == 0 else 'E S'}")
        entries.append(({"marker": {"ci": ci, "mt": mt, "size_cm": ksiz}, "line": {"ci": ci}}, s.name))
        ch["series"].append({"name": s.name, "color": COLOUR_HEX[ci], "marker": mt})
    m("set hcol 1", "set pmci 1", "set plci 1")
    axis_titles(m, ctx, spec.x.label, spec.y.label)
    return entries if show_legend else None

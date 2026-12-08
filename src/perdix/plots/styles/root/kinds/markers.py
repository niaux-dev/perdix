"""ROOT drawer for `markers`: one TGraphErrors per series (markers with error bars)."""

from __future__ import annotations

import numpy as np
import ROOT

from perdix.plots.styles.root import MARKERS, OPEN_MARKERS, as_doubles, drawer, frame, hex_color


@drawer("markers")
def draw_markers(canvas, spec, data, rng, ctx):
    end_caps = bool(rng.random() < 0.4)
    open_markers = bool(rng.random() < 0.3)
    legend_frame = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"end_caps": end_caps, "open_markers": open_markers, "legend_frame": legend_frame,
               "series": []})
    if end_caps:
        ROOT.gStyle.SetEndErrorSize(3)
    frame(canvas, spec.x, spec.y, spec.title)
    x = as_doubles(data["x"])
    xerr = as_doubles(data["xerr"]) if "xerr" in data else np.zeros_like(x)
    entries = []
    for i, s in enumerate(spec.series):
        color = ctx["colors"][i % len(ctx["colors"])]
        g = ctx["keep"](ROOT.TGraphErrors(len(x), x, as_doubles(data[s.name]), xerr,
                                          as_doubles(data[f"{s.name}:yerr"])))
        g.SetName(f"series_{i}")
        g.SetTitle(s.name)
        g.SetMarkerStyle((OPEN_MARKERS if open_markers else MARKERS)[i % len(MARKERS)])
        g.SetMarkerColor(color)
        g.SetMarkerSize(0.9)
        g.SetLineColor(color)
        g.Draw("P" if end_caps else "PZ")
        entries.append((g, s.name, "lep"))
        ch["series"].append({"name": s.name, "color": hex_color(color),
                             "marker": g.GetMarkerStyle()})
    return {"entries": entries, "loc": spec.legend_loc, "frame": legend_frame}

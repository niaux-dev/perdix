"""ROOT drawer for `line`: one TGraph per series, drawn as a line (optionally with markers)."""

from __future__ import annotations

import ROOT

from perdix.plots.styles.root import LINESTYLES, MARKERS, as_doubles, drawer, frame, hex_color


@drawer("line")
def draw_line(canvas, spec, data, rng, ctx):
    with_markers = bool(rng.random() < 0.5)
    vary_linestyle = bool(rng.random() < 0.4)
    legend_frame = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"markers": with_markers, "vary_linestyle": vary_linestyle, "legend_frame": legend_frame,
               "series": []})
    frame(canvas, spec.x, spec.y, spec.title)
    x = as_doubles(data["x"])
    entries = []
    for i, s in enumerate(spec.series):
        color = ctx["colors"][i % len(ctx["colors"])]
        g = ctx["keep"](ROOT.TGraph(len(x), x, as_doubles(data[s.name])))
        g.SetName(f"series_{i}")
        g.SetTitle(s.name)
        g.SetLineColor(color)
        g.SetLineWidth(2)
        g.SetLineStyle(LINESTYLES[i % len(LINESTYLES)] if vary_linestyle else 1)
        g.SetMarkerColor(color)
        g.SetMarkerStyle(MARKERS[i % len(MARKERS)])
        g.SetMarkerSize(0.8)
        g.Draw("LP" if with_markers else "L")
        entries.append((g, s.name, "lp" if with_markers else "l"))
        ch["series"].append({"name": s.name, "color": hex_color(color),
                             "line_style": g.GetLineStyle()})
    return {"entries": entries, "loc": spec.legend_loc, "frame": legend_frame}

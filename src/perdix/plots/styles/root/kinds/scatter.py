"""ROOT drawer for `scatter`: one TGraph per group, drawn as markers only."""

from __future__ import annotations

import ROOT

from perdix.plots.styles.root import as_doubles, drawer, frame, hex_color

MARKERS = [20, 7, 21, 22, 5, 2]     # circle, small dot, square, triangle, x, +


@drawer("scatter")
def draw_scatter(canvas, spec, data, rng, ctx):
    marker = int(rng.choice(MARKERS))
    size = float(rng.choice([0.4, 0.6, 0.9]))
    alpha = float(rng.choice([0.5, 0.8, 1.0]))
    legend_frame = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"marker": marker, "marker_size": size, "alpha": alpha, "legend_frame": legend_frame,
               "series": []})
    frame(canvas, spec.x, spec.y, spec.title)
    entries = []
    for i, s in enumerate(spec.series):
        color = ctx["colors"][i % len(ctx["colors"])]
        x, y = as_doubles(data[f"{s.name}:x"]), as_doubles(data[f"{s.name}:y"])
        g = ctx["keep"](ROOT.TGraph(len(x), x, y))
        g.SetName(f"series_{i}")
        g.SetTitle(s.name)
        g.SetMarkerStyle(marker)
        g.SetMarkerSize(size)
        g.SetMarkerColorAlpha(color, alpha)
        g.Draw("P")
        entries.append((g, s.name, "p"))
        ch["series"].append({"name": s.name, "color": hex_color(color)})
    return {"entries": entries, "loc": spec.legend_loc, "frame": legend_frame}

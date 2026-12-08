"""ROOT drawer for `profile`: per sample a TGraphErrors of bin means (x error = half bin).

The saved data are the profile's summary (mean, error per bin), not the raw entries a
TProfile would need, so the points are drawn as a graph; it looks like TProfile's "E".
"""

from __future__ import annotations

import ROOT

from perdix.plots.styles.root import MARKERS, OPEN_MARKERS, as_doubles, drawer, frame, hex_color


@drawer("profile")
def draw_profile(canvas, spec, data, rng, ctx):
    open_markers = bool(rng.random() < 0.3)
    legend_frame = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"open_markers": open_markers, "legend_frame": legend_frame, "series": []})
    frame(canvas, spec.x, spec.y, spec.title)
    lo, hi = as_doubles(data["x_lo"]), as_doubles(data["x_hi"])
    xc, xe = 0.5 * (lo + hi), 0.5 * (hi - lo)
    entries = []
    for i, s in enumerate(spec.series):
        color = ctx["colors"][i % len(ctx["colors"])]
        g = ctx["keep"](ROOT.TGraphErrors(len(xc), xc, as_doubles(data[f"{s.name}:mean"]), xe,
                                          as_doubles(data[f"{s.name}:err"])))
        g.SetName(f"profile_{i}")
        g.SetTitle(s.name)
        g.SetMarkerStyle((OPEN_MARKERS if open_markers else MARKERS)[i % len(MARKERS)])
        g.SetMarkerColor(color)
        g.SetMarkerSize(0.8)
        g.SetLineColor(color)
        g.Draw("PZ")
        entries.append((g, s.name, "lep"))
        ch["series"].append({"name": s.name, "color": hex_color(color),
                             "marker": g.GetMarkerStyle()})
    return {"entries": entries, "loc": spec.legend_loc, "frame": legend_frame}

"""ROOT drawer for `band`: per curve a TGraphAsymmErrors band ("3") and its central TGraph."""

from __future__ import annotations

import ROOT

from perdix.plots.styles.root import LINESTYLES, as_doubles, drawer, frame, hex_color


@drawer("band")
def draw_band(canvas, spec, data, rng, ctx):
    alpha = float(rng.choice([0.25, 0.35, 0.5]))
    hatched = bool(rng.random() < 0.25)
    legend_frame = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"band_alpha": alpha, "hatched": hatched, "legend_frame": legend_frame, "series": []})
    frame(canvas, spec.x, spec.y, spec.title)
    x = as_doubles(data["x"])
    zeros = x * 0.0
    entries = []
    for i, s in enumerate(spec.series):
        color = ctx["colors"][i % len(ctx["colors"])]
        y = as_doubles(data[s.name])
        lo, hi = as_doubles(data[f"{s.name}:lo"]), as_doubles(data[f"{s.name}:hi"])
        band = ctx["keep"](ROOT.TGraphAsymmErrors(len(x), x, y, zeros, zeros, y - lo, hi - y))
        band.SetName(f"band_{i}")
        band.SetTitle(f"{s.name} ({spec.extra['band_label']})")
        if hatched:
            band.SetFillStyle(3004 + i % 3)
            band.SetFillColor(color)
        else:
            band.SetFillColorAlpha(color, alpha)
        band.SetLineColor(color)
        band.Draw("3")
        line = ctx["keep"](ROOT.TGraph(len(x), x, y))
        line.SetName(f"central_{i}")
        line.SetTitle(s.name)
        line.SetLineColor(color)
        line.SetLineWidth(2)
        line.SetLineStyle(LINESTYLES[i % 2])
        line.Draw("L")
        entries.append((band, f"{s.name} ({spec.extra['band_label']})", "lf"))
        ch["series"].append({"name": s.name, "color": hex_color(color)})
    if spec.extra.get("points_name"):
        pts = ctx["keep"](ROOT.TGraphErrors(len(x), x, as_doubles(data["points"]), zeros,
                                            as_doubles(data["points:err"])))
        pts.SetName("points")
        pts.SetTitle(spec.extra["points_name"])
        pts.SetMarkerStyle(20)
        pts.SetMarkerSize(0.7)
        pts.Draw("PZ")
        entries.append((pts, spec.extra["points_name"], "lep"))
    return {"entries": entries, "loc": spec.legend_loc, "frame": legend_frame}

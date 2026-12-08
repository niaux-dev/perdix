"""ROOT drawer for `twin_y`: left series on the frame, right series mapped onto it and a
second axis (TGaxis) on the right, the usual ROOT recipe for two y axes."""

from __future__ import annotations

import numpy as np
import ROOT

from perdix.plots.styles.root import MARKERS, as_doubles, drawer, frame, hex_color, legend, tlatex


@drawer("twin_y", manages_pads=True)
def draw_twin_y(canvas, spec, data, rng, ctx):
    color_axes = bool(rng.random() < 0.7)
    show_legend = bool(rng.random() < 0.5)
    m1 = MARKERS[int(rng.integers(len(MARKERS)))]
    m2 = MARKERS[int(rng.integers(len(MARKERS)))]
    c1, c2 = ctx["colors"][0], ctx["colors"][1]
    ctx["choices"].update({"color_axes": color_axes, "legend": show_legend, "markers": [m1, m2],
                           "colors": [hex_color(c1), hex_color(c2)]})
    canvas.cd()
    canvas.SetRightMargin(0.15)
    canvas.SetTicky(0)
    canvas.SetGrid(int(ctx["choices"]["grid"]), int(ctx["choices"]["grid"]))
    fr = frame(canvas, spec.x, spec.y, spec.title)
    x = as_doubles(data["x"])
    left = ctx["keep"](ROOT.TGraph(len(x), x, as_doubles(data["left"])))
    left.SetName("left")
    left.SetTitle(spec.y.quantity["name"])
    left.SetLineColor(c1)
    left.SetMarkerColor(c1)
    left.SetMarkerStyle(m1)
    left.SetLineWidth(2)
    left.Draw("LP")

    y0, y1 = spec.y.lim
    y2 = spec.extra["y2"]
    r0, r1 = y2["lim"]
    right_vals = as_doubles(data["right"])
    # the right values at the same height on the left axis: the same fraction of each axis,
    # taken in log10 on a log axis
    t1 = np.log10 if spec.y.scale == "log" else (lambda v: v)
    t2 = np.log10 if y2["scale"] == "log" else (lambda v: v)
    frac = (t2(right_vals) - t2(r0)) / (t2(r1) - t2(r0))
    mapped = t1(y0) + frac * (t1(y1) - t1(y0))
    if spec.y.scale == "log":
        mapped = 10.0 ** mapped
    right = ctx["keep"](ROOT.TGraph(len(x), x, as_doubles(mapped)))
    right.SetName("right_on_left_axis")
    right.SetTitle(y2["quantity"]["name"])
    right.SetLineColor(c2)
    right.SetMarkerColor(c2)
    right.SetMarkerStyle(m2)
    right.SetLineStyle(2)
    right.SetLineWidth(2)
    right.Draw("LP")
    # the right series in its own units, for readers of the .root file
    raw = ctx["keep"](ROOT.TGraph(len(x), x, right_vals))
    raw.SetName("right")
    raw.SetTitle(y2["quantity"]["name"])

    x1 = spec.x.lim[1]
    axis = ctx["keep"](ROOT.TGaxis(x1, y0, x1, y1, r0, r1, 510, "+LG" if y2["scale"] == "log" else "+L"),
                       store=False)
    if y2["scale"] == "log" and r1 / r0 < 100:
        axis.SetMoreLogLabels()
    axis.SetTitle(tlatex(y2["label"]))
    axis.SetLabelFont(ctx["font"])
    axis.SetTitleFont(ctx["font"])
    axis.SetLabelSize(0.85 * ctx["text_size"])
    axis.SetTitleSize(ctx["text_size"])
    axis.SetTitleOffset(1.3)
    if color_axes:
        for ax, c in ((fr.GetYaxis(), c1),):
            ax.SetAxisColor(c)
            ax.SetLabelColor(c)
            ax.SetTitleColor(c)
        axis.SetLineColor(c2)
        axis.SetLabelColor(c2)
        axis.SetTitleColor(c2)
    axis.Draw()
    if show_legend:
        legend(canvas, [(left, spec.y.quantity["name"], "lp"), (right, y2["quantity"]["name"], "lp")],
               spec.legend_loc, True, ctx)
    return None

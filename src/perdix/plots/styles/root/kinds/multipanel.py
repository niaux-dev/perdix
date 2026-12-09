"""ROOT drawer for `multipanel`: the canvas divided into pads (TCanvas::Divide), one frame
with TGraphs per panel, panel labels inside the pad or above it."""

from __future__ import annotations

import ROOT

from perdix.plots.spec import AxisSpec
from perdix.plots.styles.root import MARKERS, as_doubles, drawer, frame, hex_color, legend, pad_text_size, size_axes, tlatex


# bold variant of each font (ROOT font 15 = 132 + 20 is the Symbol font, not bold Times)
BOLD = {42: 62, 132: 22}


@drawer("multipanel", manages_pads=True)
def draw_multipanel(canvas, spec, data, rng, ctx):
    marker = MARKERS[int(rng.integers(len(MARKERS)))]
    label_pos = str(rng.choice(["inside", "title"]))
    legend_panel = int(rng.integers(len(data["panels"])))
    ch = ctx["choices"]
    ch.update({"marker": marker, "panel_label_position": label_pos, "legend_panel": legend_panel, "series": []})
    rows, cols = spec.extra["layout"]
    sharex = spec.extra["sharex"]
    names = [s.name for s in spec.series]
    colors = {nm: ctx["colors"][i % len(ctx["colors"])] for i, nm in enumerate(names)}
    ch["series"] = [{"name": nm, "color": hex_color(c)} for nm, c in colors.items()]
    canvas.Divide(cols, rows, 0.002, 0.002)
    x = as_doubles(data["x"])
    for k, (pinfo, pdata) in enumerate(zip(spec.extra["panels"], data["panels"])):
        pad = canvas.cd(k + 1)
        pad.SetLeftMargin(0.18)
        pad.SetRightMargin(0.04)
        pad.SetBottomMargin(0.2)
        pad.SetTopMargin(0.1)
        pad.SetGrid(int(ch["grid"]), int(ch["grid"]))
        y = pinfo["y"]
        bottom_row = k >= (rows - 1) * cols
        fr = frame(pad, spec.x, AxisSpec(y["quantity"], y["label"], y["scale"], y["lim"]),
                   x_label=bottom_row or not sharex)
        ts = pad_text_size(pad, ctx)
        size_axes(fr, ts, 1.6)
        entries = []
        for nm, vals in pdata["series"].items():
            g = ctx["keep"](ROOT.TGraph(len(x), x, as_doubles(vals)))
            g.SetName(f"panel_{k}_{names.index(nm)}")
            g.SetTitle(f"{pinfo['label']} {nm}")
            g.SetLineColor(colors[nm])
            g.SetMarkerColor(colors[nm])
            g.SetMarkerStyle(marker)
            g.SetMarkerSize(0.6)
            g.SetLineWidth(2)
            g.Draw("LP")
            entries.append((g, nm, "lp"))
        lab = ctx["keep"](ROOT.TLatex(), store=False)
        lab.SetNDC()
        lab.SetTextFont(BOLD[ctx["font"]])
        lab.SetTextSize(ts)
        if label_pos == "inside":
            lab.SetTextAlign(13)
            lab.DrawLatex(0.22, 0.86, tlatex(pinfo["label"]))
        else:
            lab.SetTextAlign(11)
            lab.DrawLatex(0.18, 0.92, tlatex(pinfo["label"]))
        if k == legend_panel and len(names) > 1:
            legend(pad, entries, spec.legend_loc, False, ctx)
        pad.RedrawAxis()
    return None

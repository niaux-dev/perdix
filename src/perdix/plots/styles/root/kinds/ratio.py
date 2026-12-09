"""ROOT drawer for `ratio`: data points over the prediction (TH1Ds) in a top pad, data /
prediction in a bottom pad with a line at 1."""

from __future__ import annotations

import numpy as np
import ROOT

from perdix.plots.styles.root import as_doubles, drawer, hex_color, legend, pad_text_size, size_axes, th1, tlatex


@drawer("ratio", manages_pads=True)
def draw_ratio(canvas, spec, data, rng, ctx):
    pred_color = ctx["colors"][int(rng.integers(3))]
    legend_frame = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"prediction_color": hex_color(pred_color), "legend_frame": legend_frame})
    hr = spec.extra["height_ratios"]
    split = hr[1] / (hr[0] + hr[1])
    keep = ctx["keep"]

    canvas.cd()
    top = keep(ROOT.TPad("top", "", 0, split, 1, 1), store=False)
    bot = keep(ROOT.TPad("bottom", "", 0, 0, 1, split), store=False)
    for pad in (top, bot):
        pad.SetLeftMargin(0.15)
        pad.SetRightMargin(0.05)
        pad.SetGrid(int(ch["grid"]), int(ch["grid"]))
    top.SetTopMargin(0.06 / (1 - split))
    top.SetBottomMargin(0.02)
    bot.SetTopMargin(0.03)
    bot.SetBottomMargin(0.15 / split)
    top.Draw()
    bot.Draw()

    edges = as_doubles(data["edges"])
    top.cd()
    if spec.x.scale == "log":
        top.SetLogx()
    if spec.y.scale == "log":
        top.SetLogy()
    fr = top.DrawFrame(edges[0], spec.y.lim[0], edges[-1], spec.y.lim[1])
    fr.GetYaxis().SetTitle(tlatex(spec.y.label))
    ts_top = pad_text_size(top, ctx)
    size_axes(fr, ts_top, 1.35)
    fr.GetXaxis().SetLabelSize(0)
    pred = keep(th1("prediction", edges, data["prediction"], np.zeros(len(edges) - 1),
                    title=spec.extra["prediction_name"]))
    pred.SetFillColorAlpha(pred_color, 0.5)
    pred.SetLineColor(pred_color)
    pred.Draw("HIST SAME")
    dat = keep(th1("data", edges, data["data"], title=spec.extra["data_name"]))
    dat.SetMarkerStyle(20)
    dat.SetMarkerSize(0.6)
    dat.Draw("E1 X0 SAME")
    top.RedrawAxis()
    legend(top, [(dat, spec.extra["data_name"], "lep"), (pred, spec.extra["prediction_name"], "f")],
           spec.legend_loc, legend_frame, ctx)

    bot.cd()
    rlo, rhi = spec.extra["ratio_axis"]["lim"]
    if spec.x.scale == "log":
        bot.SetLogx()
    fr2 = bot.DrawFrame(edges[0], rlo, edges[-1], rhi)
    fr2.GetXaxis().SetTitle(tlatex(spec.x.label))
    fr2.GetYaxis().SetTitle(tlatex(spec.extra["ratio_axis"]["label"]))
    # same text size on the page as the top pad: the bottom pad is shorter, so a larger fraction
    ts_bot = ts_top * top.GetAbsHNDC() / bot.GetAbsHNDC()
    size_axes(fr2, ts_bot, 1.35 * ts_top / ts_bot)
    fr2.GetXaxis().SetTitleOffset(1.0)
    fr2.GetYaxis().SetNdivisions(503)
    fr2.GetXaxis().SetTickLength(0.03 * top.GetAbsHNDC() / bot.GetAbsHNDC())
    one = keep(ROOT.TLine(edges[0], 1.0, edges[-1], 1.0), store=False)
    one.SetLineColor(pred_color)
    one.Draw()
    ratio = [np.nan if v is None else v for v in data["ratio"]]
    rerr = [np.nan if v is None else v for v in data["ratio_err"]]
    centres = 0.5 * (edges[1:] + edges[:-1])
    ok = np.isfinite(ratio) & (np.asarray(data["data"]) > 0)
    g = keep(ROOT.TGraphErrors(int(ok.sum()), as_doubles(centres[ok]), as_doubles(np.asarray(ratio)[ok]),
                               as_doubles(np.zeros(ok.sum())), as_doubles(np.asarray(rerr)[ok])))
    g.SetName("ratio")
    g.SetTitle(spec.extra["ratio_axis"]["label"])
    g.SetMarkerStyle(20)
    g.SetMarkerSize(0.6)
    g.Draw("PZ")
    bot.RedrawAxis()
    return None

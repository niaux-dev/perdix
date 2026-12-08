"""ROOT drawer for `hist2d`: a TH2D drawn "COLZ" with a ROOT colour palette."""

from __future__ import annotations

import ROOT

from perdix.plots.styles.root import as_doubles, drawer, tlatex

PALETTES = {"bird": "kBird", "viridis": "kViridis", "black body": "kBlackBody", "cividis": "kCividis",
            "deep sea": "kDeepSea", "rainbow": "kRainBow", "dark body radiator": "kDarkBodyRadiator"}


@drawer("hist2d")
def draw_hist2d(canvas, spec, data, rng, ctx):
    palette = str(rng.choice(list(PALETTES)))
    empty_white = bool(rng.random() < 0.5)
    log_z = spec.extra["z_scale"] == "log"
    ctx["choices"].update({"palette": palette, "empty_bins_white": empty_white, "z_scale": spec.extra["z_scale"],
                           "grid": False})
    ROOT.gStyle.SetPalette(getattr(ROOT, PALETTES[palette]))
    canvas.SetGrid(0, 0)
    canvas.SetRightMargin(0.16)
    if spec.x.scale == "log":
        canvas.SetLogx()
    if spec.y.scale == "log":
        canvas.SetLogy()
    xe, ye = as_doubles(data["x_edges"]), as_doubles(data["y_edges"])
    h = ctx["keep"](ROOT.TH2D("hist2d", "", len(xe) - 1, xe, len(ye) - 1, ye))
    for ix, col in enumerate(data["counts"]):
        for iy, v in enumerate(col):
            h.SetBinContent(ix + 1, iy + 1, float(v))
    h.GetXaxis().SetTitle(tlatex(spec.x.label))
    h.GetYaxis().SetTitle(tlatex(spec.y.label))
    h.GetZaxis().SetTitle(tlatex(spec.extra["z_label"]))
    h.GetZaxis().SetTitleOffset(1.3)
    # the axes span the bins (spec lim = first and last edge); SetRangeUser on the last edge
    # would take in the overflow bin and draw one empty bin too many
    if log_z:
        canvas.SetLogz()
        h.SetMinimum(1)
    elif not empty_white:
        h.SetMinimum(0)
    h.Draw("COLZ" if empty_white or log_z else "COLZ0")
    return None

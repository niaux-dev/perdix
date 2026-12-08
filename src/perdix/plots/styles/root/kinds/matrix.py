"""ROOT drawer for `matrix`: a TH2D with labelled bins drawn "COL" (optionally "COLZ"), with
the printed value in every cell.

ROOT leaves cells with content 0 empty and skips them in "TEXT", but a printed matrix shows
its zeros; so the frame is filled with the palette colour of 0 and the values are drawn as
TLatex (white on dark cells), every cell, as one would in a ROOT macro for a paper.
"""

from __future__ import annotations

import numpy as np
import ROOT

from perdix.plots.styles.root import drawer, pad_text_size, tlatex

# matplotlib colour maps of the spec -> closest ROOT palettes
PALETTES = {"RdBu_r": "kTemperatureMap", "Blues": "kDeepSea", "viridis": "kViridis",
            "YlGnBu": "kBlueGreenYellow", "Greens": "kAvocado"}


def palette_color(value: float, lo: float, hi: float) -> int:
    n = ROOT.TColor.GetNumberOfColors()
    k = int(round((min(max(value, lo), hi) - lo) / (hi - lo) * (n - 1)))
    return ROOT.TColor.GetColorPalette(k)


def is_dark(color: int) -> bool:
    c = ROOT.gROOT.GetColor(color)
    return 0.299 * c.GetRed() + 0.587 * c.GetGreen() + 0.114 * c.GetBlue() < 0.5


@drawer("matrix")
def draw_matrix(canvas, spec, data, rng, ctx):
    colorbar = bool(rng.random() < 0.6)
    rotate = bool(rng.random() < 0.5)
    palette = PALETTES.get(spec.extra["cmap"], "kBird")
    ctx["choices"].update({"colorbar": colorbar, "rotate_xlabels": rotate, "palette": palette, "grid": False})
    ROOT.gStyle.SetPalette(getattr(ROOT, palette))
    if palette == "kDeepSea":
        ROOT.TColor.InvertPalette()          # light for small values, like matplotlib's Blues
    canvas.SetGrid(0, 0)
    canvas.SetTickx(0)
    canvas.SetTicky(0)
    m = np.asarray(data["values"], dtype=float)
    labels, dec = data["labels"], int(data["decimals"])
    n = len(labels)
    lo, hi = spec.extra["vrange"]
    h = ctx["keep"](ROOT.TH2D("matrix", "", n, 0, n, n, 0, n))
    for i in range(n):                       # row i is drawn from the top, like the printed matrix
        for j in range(n):
            h.SetBinContent(j + 1, n - i, m[i, j])
    for k, lab in enumerate(labels):
        h.GetXaxis().SetBinLabel(k + 1, tlatex(lab))
        h.GetYaxis().SetBinLabel(n - k, tlatex(lab))
    if rotate:
        h.GetXaxis().LabelsOption("d")
    h.SetMinimum(lo)
    h.SetMaximum(hi)
    size = ctx["text_size"]
    h.GetXaxis().SetLabelSize(size)
    h.GetYaxis().SetLabelSize(size)
    canvas.SetLeftMargin(0.2)
    canvas.SetBottomMargin(0.2 if rotate else 0.15)
    if spec.extra["row_label"]:
        h.GetYaxis().SetTitle(tlatex(spec.extra["row_label"]))
        h.GetXaxis().SetTitle(tlatex(spec.extra["col_label"]))
        h.GetYaxis().SetTitleOffset(2.0)
    if colorbar:
        canvas.SetRightMargin(0.15)
    zero = palette_color(0.0, lo, hi)
    canvas.SetFrameFillColor(zero)
    h.Draw("COLZ" if colorbar else "COL")
    cell = min(pad_text_size(canvas, ctx, 1.0), 0.6 / n)
    text = ctx["keep"](ROOT.TLatex(), store=False)
    text.SetTextAlign(22)
    text.SetTextFont(ctx["font"])
    text.SetTextSize(max(0.5 * cell, min(cell, 0.9 * size)))
    for i in range(n):
        for j in range(n):
            v = m[i, j]
            text.SetTextColor(ROOT.kWhite if is_dark(palette_color(v, lo, hi)) else ROOT.kBlack)
            text.DrawLatex(j + 0.5, n - i - 0.5, f"{v:.{dec}f}")
    return None

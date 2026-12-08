"""ROOT drawer for `contour`: the -2 Delta lnL grid as a TH2D, its contours found by ROOT
("CONT LIST") and drawn as TGraphs (lines, or filled regions), plus the best-fit point."""

from __future__ import annotations

import numpy as np
import ROOT

from perdix.plots.styles.root import LINESTYLES, as_doubles, drawer, frame, hex_color

BEST_FIT_MARKERS = [29, 34, 5, 20]   # star, cross, x, circle


def _edges(centres: np.ndarray) -> np.ndarray:
    mid = 0.5 * (centres[1:] + centres[:-1])
    return np.concatenate([[2 * centres[0] - mid[0]], mid, [2 * centres[-1] - mid[-1]]])


def contour_graphs(x, y, z, levels) -> list[list]:
    """ROOT's contour lines of z (on the grid points x, y) at `levels`: per level a list of TGraphs."""
    xe, ye = as_doubles(_edges(np.asarray(x))), as_doubles(_edges(np.asarray(y)))
    h = ROOT.TH2D("deltaLL", "", len(xe) - 1, xe, len(ye) - 1, ye)
    for ix, col in enumerate(z):
        for iy, v in enumerate(col):
            h.SetBinContent(ix + 1, iy + 1, float(v))
    h.SetContour(len(levels), as_doubles(levels))
    scratch = ROOT.TCanvas("contour_scratch", "", 100, 100)
    h.Draw("CONT LIST")
    scratch.Update()
    found = ROOT.gROOT.GetListOfSpecials().FindObject("contours")
    graphs = [[g.Clone() for g in found.At(k)] for k in range(len(levels))]
    scratch.Close()
    return graphs


@drawer("contour")
def draw_contour(canvas, spec, data, rng, ctx):
    color = ctx["colors"][int(rng.integers(3))]
    marker = int(rng.choice(BEST_FIT_MARKERS))
    filled = bool(spec.extra["filled"])
    ch = ctx["choices"]
    ch.update({"color": hex_color(color), "best_fit_marker": marker, "filled": filled})
    levels, names = list(data["levels"]), list(data["level_names"])
    graphs = contour_graphs(data["x"], data["y"], data["z"], levels)
    canvas.cd()
    frame(canvas, spec.x, spec.y, spec.title)
    entries = []
    alphas = np.linspace(0.3, 0.75, len(levels))       # inner region darkest
    order = range(len(levels) - 1, -1, -1) if filled else range(len(levels))
    for k in order:
        for j, g in enumerate(graphs[k]):
            g = ctx["keep"](g)
            g.SetName(f"contour_{k}_{j}")
            g.SetTitle(names[k])
            g.SetLineColor(color)
            g.SetLineWidth(2)
            if filled:
                g.SetFillColorAlpha(color, float(alphas[len(levels) - 1 - k]))
                g.Draw("F")
                g.Draw("L")
            else:
                g.SetLineStyle(LINESTYLES[k % len(LINESTYLES)])
                g.Draw("L")
            if j == 0:
                entries.append((g, names[k], "f" if filled else "l"))
    if filled:
        entries = entries[::-1]
    bx, by = data["best_fit"]
    best = ctx["keep"](ROOT.TGraph(1, as_doubles([bx]), as_doubles([by])))
    best.SetName("best_fit")
    best.SetTitle("best fit")
    best.SetMarkerStyle(marker)
    best.SetMarkerSize(1.6)
    best.Draw("P")
    entries.append((best, "best fit", "p"))
    return {"entries": entries, "loc": spec.legend_loc}

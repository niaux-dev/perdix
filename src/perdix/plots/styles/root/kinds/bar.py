"""ROOT drawer for `bar`: one TH1D with labelled bins per group, drawn "BAR" or "HBAR".

Grouped bars use ROOT's bar width/offset; stacked bars draw the cumulative sums from the
top down, each over the previous one, as one does in ROOT.
"""

from __future__ import annotations

import numpy as np
import ROOT

from perdix.plots.styles.root import drawer, hex_color, tlatex


@drawer("bar")
def draw_bar(canvas, spec, data, rng, ctx):
    value_labels = bool(rng.random() < 0.35)
    outline = bool(rng.random() < 0.4)
    legend_frame = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"value_labels": value_labels, "outline": outline, "legend_frame": legend_frame, "groups": [],
               "grid": False})
    canvas.SetGrid(0, 0)
    ex = spec.extra
    cats, groups = data["categories"], data["groups"]
    n, ng = len(cats), len(groups)
    horiz = ex["orientation"] == "horizontal"
    stacked = ex["mode"] == "stacked"
    vals = {g: np.asarray(v, dtype=float) for g, v in groups.items()}
    if stacked:
        cum, base = {}, np.zeros(n)
        for g, v in vals.items():
            base = base + v
            cum[g] = base
        heights = cum
    else:
        heights = vals
    top = max(float(np.max(v)) for v in heights.values())
    if ex["log_scale"]:
        (canvas.SetLogx if horiz else canvas.SetLogy)()
        lo, hi = 0.5 * min(float(np.min(v[v > 0])) for v in vals.values()), top * 3
    else:
        lo, hi = 0.0, top * 1.15
    if horiz:
        canvas.SetLeftMargin(0.22)

    width = 0.8 / ng if ex["mode"] == "grouped" else 0.7
    hists, entries = [], []
    for i, g in enumerate(groups):
        color = ctx["colors"][i % len(ctx["colors"])]
        h = ctx["keep"](ROOT.TH1D(f"group_{i}", tlatex(g), n, 0, n))
        for k, c in enumerate(cats):
            h.GetXaxis().SetBinLabel(k + 1, tlatex(str(c)))
            h.SetBinContent(k + 1, float(heights[g][k]))
        h.SetFillColor(color)
        h.SetLineColor(ROOT.kBlack if outline else color)
        h.SetBarWidth(width)
        h.SetBarOffset(0.1 + i * width if ex["mode"] == "grouped" else 0.15)
        h.SetMinimum(lo)
        h.SetMaximum(hi)
        hists.append(h)
        entries.append((h, g, "f"))
        ch["groups"].append({"name": g, "color": hex_color(color)})
    first = hists[-1] if stacked else hists[0]
    first.GetXaxis().SetTitle(tlatex(ex["category_name"].capitalize()))
    first.GetYaxis().SetTitle(tlatex(ex["value_label"]))
    first.GetXaxis().SetLabelSize(ctx["text_size"])
    if horiz:
        first.GetXaxis().SetTitleOffset(2.2)
    opt = "HBAR" if horiz else "BAR"
    order = hists[::-1] if stacked else hists            # stacked: tallest (cumulative) first
    for k, h in enumerate(order):
        h.Draw(opt if k == 0 else opt + " SAME")
    if value_labels and not stacked:
        for i, (g, v) in enumerate(vals.items()):
            for k in range(n):
                centre = k + hists[i].GetBarOffset() + width / 2
                t = ROOT.TLatex(v[k], centre, f"{v[k]:g}") if horiz else ROOT.TLatex(centre, v[k], f"{v[k]:g}")
                t = ctx["keep"](t, store=False)
                t.SetTextSize(ctx["text_size"] * 0.7)
                t.SetTextAlign(12 if horiz else 21)
                t.Draw()
    if ng == 1:
        return None
    return {"entries": entries, "loc": spec.legend_loc, "frame": legend_frame}

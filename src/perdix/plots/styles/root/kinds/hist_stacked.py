"""ROOT drawer for `hist_stacked`: a THStack of TH1Ds, bottom component first."""

from __future__ import annotations

import ROOT

from perdix.plots.styles.root import drawer, frame, hex_color, th1


@drawer("hist_stacked")
def draw_hist_stacked(canvas, spec, data, rng, ctx):
    outline = bool(rng.random() < 0.5)
    legend_frame = bool(rng.random() < 0.5)
    reverse_legend = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"outline": outline, "legend_frame": legend_frame, "reverse_legend": reverse_legend,
               "components": []})
    frame(canvas, spec.x, spec.y, spec.title)
    stack = ctx["keep"](ROOT.THStack("stack", ""))
    entries = []
    for i, (name, counts) in enumerate(data["components"].items()):
        color = ctx["colors"][i % len(ctx["colors"])]
        h = ctx["keep"](th1(f"component_{i}", data["edges"], counts, title=name))
        h.SetFillColor(color)
        h.SetLineColor(ROOT.kBlack if outline else color)
        h.SetLineWidth(1)
        stack.Add(h)
        entries.append((h, name, "f"))
        ch["components"].append({"name": name, "color": hex_color(color)})
    stack.Draw("HIST SAME")
    if reverse_legend:      # top component first, as in many physics papers
        entries = entries[::-1]
    return {"entries": entries, "loc": spec.legend_loc, "frame": legend_frame}

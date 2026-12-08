"""ROOT drawer for `pie`: a TPie (labels on the slices, or a legend), optionally a donut."""

from __future__ import annotations

import ROOT

from perdix.plots.styles.root import as_doubles, drawer, legend, tlatex


@drawer("pie", manages_pads=True)
def draw_pie(canvas, spec, data, rng, ctx):
    labels_on_slices = bool(rng.random() < 0.5)
    show_pct = bool(rng.random() < 0.6)
    donut = bool(rng.random() < 0.25)
    offset = float(rng.choice([0, 90, 140]))
    ctx["choices"].update({"labels_on_slices": labels_on_slices, "percentages": show_pct,
                           "donut": donut, "angular_offset": offset})
    labels = list(data["labels"])
    n = len(labels)
    colors = ROOT.std.vector("int")([ctx["colors"][k % len(ctx["colors"])] for k in range(n)])
    canvas.cd()
    pie = ctx["keep"](ROOT.TPie("pie", "", n, as_doubles(data["values"]), colors.data()))
    for k, lab in enumerate(labels):
        pie.SetEntryLabel(k, tlatex(lab))
        pie.SetEntryLineColor(k, ROOT.kWhite)
    pie.SetAngularOffset(offset)
    pie.SetRadius(0.32)
    pie.SetTextFont(ctx["font"])
    pie.SetTextSize(ctx["text_size"] * 0.9)
    pie.SetPercentFormat("%.1f")
    if labels_on_slices:
        pie.SetLabelFormat("#splitline{%txt}{(%perc)}" if show_pct else "%txt")
        pie.SetLabelsOffset(0.02)
        pie.SetX(0.5)
    else:
        pie.SetLabelFormat("%perc" if show_pct else "")
        pie.SetLabelsOffset(-0.1 if show_pct else 0.0)
        # the radius is a fraction of the canvas height: keep a wide canvas's pie inside it
        pie.SetX(max(0.3, 0.03 + 0.32 * canvas.GetWh() / canvas.GetWw()))
    pie.Draw("NOL" if not labels_on_slices else "")
    if donut:
        hole = ctx["keep"](ROOT.TEllipse(pie.GetX(), pie.GetY(), 0.32 * 0.55), store=False)
        hole.SetFillColor(ROOT.kWhite)
        hole.SetLineColor(ROOT.kWhite)
        hole.Draw()
    if not labels_on_slices:
        leg = legend(canvas, [(pie.GetSlice(k), lab, "f") for k, lab in enumerate(labels)],
                     "center right", False, ctx)
        leg.SetX1NDC(0.6)
        leg.SetX2NDC(0.99)
    return None

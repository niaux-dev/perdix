"""ROOT drawer for `hist1d`: a TH1D drawn filled, as a step line ("HIST") or as points ("E")."""

from __future__ import annotations


from perdix.plots.styles.root import drawer, frame, hex_color, th1

MODES = ["filled", "step", "points"]


@drawer("hist1d")
def draw_hist1d(canvas, spec, data, rng, ctx):
    mode = MODES[int(rng.integers(len(MODES)))]
    color = ctx["colors"][int(rng.integers(3))]
    show_legend = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"mode": mode, "color": hex_color(color), "legend": show_legend})
    frame(canvas, spec.x, spec.y, spec.title)
    name = spec.series[0].name
    h = ctx["keep"](th1("hist", data["edges"], data["counts"], title=name))
    h.SetLineColor(color)
    if mode == "filled":
        h.SetFillColorAlpha(color, 0.6)
        h.Draw("HIST SAME")
    elif mode == "step":
        h.SetLineWidth(2)
        h.Draw("HIST SAME")
    else:
        h.SetMarkerStyle(20)
        h.SetMarkerSize(0.6)
        h.SetMarkerColor(color)
        h.Draw("E1 X0 SAME")
    if not show_legend:
        return None
    return {"entries": [(h, name, {"filled": "f", "step": "l", "points": "lep"}[mode])],
            "loc": spec.legend_loc}

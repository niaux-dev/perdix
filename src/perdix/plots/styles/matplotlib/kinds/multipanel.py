"""matplotlib drawer for `multipanel`."""

from __future__ import annotations

import matplotlib

from perdix.plots.spec import AxisSpec
from perdix.plots.styles.matplotlib import MARKERS, apply_axis, drawer


@drawer("multipanel", manages_axes=True)
def draw_multipanel(fig, _ax, spec, data, rng, ctx):
    marker = MARKERS[int(rng.integers(len(MARKERS)))]
    label_pos = str(rng.choice(["inside", "title"]))
    legend_panel = int(rng.integers(len(data["panels"])))
    ch = ctx["choices"]
    ch.update({"marker": marker, "panel_label_position": label_pos, "legend_panel": legend_panel, "series": []})
    rows, cols = spec.extra["layout"]
    sharex = spec.extra["sharex"]
    axes = fig.subplots(rows, cols, sharex=sharex, squeeze=False).ravel()
    names = [s.name for s in spec.series]
    colors = {nm: ctx["colors"][i % len(ctx["colors"])] for i, nm in enumerate(names)}
    ch["series"] = [{"name": nm, "color": matplotlib.colors.to_hex(c)} for nm, c in colors.items()]
    for k, (ax, pinfo, pdata) in enumerate(zip(axes, spec.extra["panels"], data["panels"])):
        for nm, vals in pdata["series"].items():
            ax.plot(data["x"], vals, color=colors[nm], marker=marker, markersize=3, linewidth=1.2, label=nm)
        y = pinfo["y"]
        apply_axis(ax, AxisSpec(y["quantity"], y["label"], y["scale"], y["lim"]), "y")
        bottom_row = k >= (rows - 1) * cols
        apply_axis(ax, spec.x, "x", label=bottom_row or not sharex)
        if label_pos == "inside":
            ax.text(0.03, 0.92, pinfo["label"], transform=ax.transAxes, fontweight="bold", va="top")
        else:
            ax.set_title(pinfo["label"], loc="left", fontsize="medium")
        if ch["grid"]:
            ax.grid(True, alpha=0.3)
        if k == legend_panel and len(names) > 1:
            ax.legend(loc=spec.legend_loc, fontsize="x-small")
    return None

"""matplotlib drawer for `twin_y`."""

from __future__ import annotations

import matplotlib

from perdix.plots.spec import AxisSpec
from perdix.plots.styles.matplotlib import MARKERS, apply_axis, drawer


@drawer("twin_y", manages_axes=True)
def draw_twin_y(fig, _ax, spec, data, rng, ctx):
    color_axes = bool(rng.random() < 0.7)
    legend = bool(rng.random() < 0.5)
    m1 = MARKERS[int(rng.integers(len(MARKERS)))]
    m2 = MARKERS[int(rng.integers(len(MARKERS)))]
    c1, c2 = ctx["colors"][0], ctx["colors"][1]
    ctx["choices"].update({"color_axes": color_axes, "legend": legend, "markers": [m1, m2],
                           "colors": [matplotlib.colors.to_hex(c1), matplotlib.colors.to_hex(c2)]})
    ax = fig.add_subplot()
    ax2 = ax.twinx()
    l1 = ax.plot(data["x"], data["left"], color=c1, marker=m1, markersize=4, label=spec.y.quantity["name"])
    l2 = ax2.plot(data["x"], data["right"], color=c2, marker=m2, markersize=4, linestyle="--",
                  label=spec.extra["y2"]["quantity"]["name"])
    apply_axis(ax, spec.x, "x")
    apply_axis(ax, spec.y, "y")
    y2 = spec.extra["y2"]
    apply_axis(ax2, AxisSpec(y2["quantity"], y2["label"], y2["scale"], y2["lim"]), "y")
    if color_axes:
        ax.yaxis.label.set_color(c1)
        ax.tick_params(axis="y", colors=c1)
        ax2.yaxis.label.set_color(c2)
        ax2.tick_params(axis="y", colors=c2)
    if ctx["choices"]["grid"]:
        ax.grid(True, alpha=0.3)
    if legend:
        ax2.legend(handles=l1 + l2, loc=spec.legend_loc, fontsize="small")  # on the top axes
    return None

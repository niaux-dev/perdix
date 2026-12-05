"""matplotlib drawer for `contour`."""

from __future__ import annotations

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from perdix.plots.styles.matplotlib import LINESTYLES, drawer


@drawer("contour")
def draw_contour(fig, ax, spec, data, rng, ctx):
    color = ctx["colors"][int(rng.integers(3))]
    inline_labels = bool(rng.random() < 0.4) and not spec.extra["filled"]
    marker = str(rng.choice(["*", "+", "x", "o"]))
    ch = ctx["choices"]
    ch.update({"inline_labels": inline_labels, "best_fit_marker": marker, "filled": spec.extra["filled"]})
    x, y, z = np.asarray(data["x"]), np.asarray(data["y"]), np.asarray(data["z"]).T
    levels, names = data["levels"], data["level_names"]
    handles = []
    if spec.extra["filled"]:
        alphas = np.linspace(0.75, 0.3, len(levels))
        bounds = [0.0] + list(levels)
        for k in range(len(levels)):
            ax.contourf(x, y, z, levels=[bounds[k], bounds[k + 1]], colors=[color], alpha=float(alphas[k]))
            handles.append(Patch(color=color, alpha=float(alphas[k]), label=names[k]))
    else:
        styles = [LINESTYLES[k % len(LINESTYLES)] for k in range(len(levels))]
        cs = ax.contour(x, y, z, levels=levels, colors=[color], linestyles=styles, linewidths=1.5)
        if inline_labels:
            ax.clabel(cs, fmt={lv: nm for lv, nm in zip(levels, names)}, fontsize="x-small")
        handles += [Line2D([], [], color=color, linestyle=s, label=n) for s, n in zip(styles, names)]
    bf = ax.plot(*data["best_fit"], marker=marker, color="black", linestyle="none", markersize=8,
                 label="best fit")[0]
    return {"handles": handles + [bf], "loc": spec.legend_loc, "fontsize": "small"}

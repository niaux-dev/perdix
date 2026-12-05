"""matplotlib drawer for `hist1d`."""

from __future__ import annotations

import matplotlib
import numpy as np

from perdix.plots.styles.matplotlib import drawer

MODES = ["filled", "step", "points"]


@drawer("hist1d")
def draw_hist1d(fig, ax, spec, data, rng, ctx):
    mode = MODES[int(rng.integers(len(MODES)))]
    color = ctx["colors"][int(rng.integers(3))]
    show_legend = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"mode": mode, "color": matplotlib.colors.to_hex(color), "legend": show_legend})
    edges, counts = np.asarray(data["edges"]), np.asarray(data["counts"])
    name = spec.series[0].name
    if mode == "filled":
        ax.stairs(counts, edges, fill=True, color=color, alpha=0.6, label=name)
        ax.stairs(counts, edges, color=color, linewidth=1.0)
    elif mode == "step":
        ax.stairs(counts, edges, color=color, linewidth=1.5, label=name)
    else:
        centres = 0.5 * (edges[1:] + edges[:-1])
        nz = counts > 0
        ax.errorbar(centres[nz], counts[nz], yerr=np.sqrt(counts[nz]), fmt="o", color=color,
                    markersize=3, elinewidth=1, label=name)
    return {"loc": spec.legend_loc} if show_legend else None

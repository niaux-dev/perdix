"""matplotlib drawer for `hist_stacked`."""

from __future__ import annotations

import matplotlib
import numpy as np

from perdix.plots.styles.matplotlib import drawer


@drawer("hist_stacked")
def draw_hist_stacked(fig, ax, spec, data, rng, ctx):
    outline = bool(rng.random() < 0.5)
    legend_frame = bool(rng.random() < 0.6)
    reverse_legend = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"outline": outline, "legend_frame": legend_frame, "reverse_legend": reverse_legend,
               "components": []})
    edges = np.asarray(data["edges"])
    colors = ctx["colors"]
    base = np.zeros(len(edges) - 1)
    for i, (name, counts) in enumerate(data["components"].items()):
        counts = np.asarray(counts)
        color = colors[i % len(colors)]
        top = base + counts
        ax.stairs(top, edges, baseline=base, fill=True, color=color, label=name,
                  edgecolor="black" if outline else None, linewidth=0.5 if outline else 0)
        ch["components"].append({"name": name, "color": matplotlib.colors.to_hex(color)})
        base = top
    if reverse_legend:  # top component first, as in many physics papers
        handles, labels = ax.get_legend_handles_labels()
        return {"handles": handles[::-1], "labels": labels[::-1], "loc": spec.legend_loc,
                "frameon": legend_frame, "fontsize": "small"}
    return {"loc": spec.legend_loc, "frameon": legend_frame, "fontsize": "small"}

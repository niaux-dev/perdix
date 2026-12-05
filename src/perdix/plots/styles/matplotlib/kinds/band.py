"""matplotlib drawer for `band`."""

from __future__ import annotations

import matplotlib
import numpy as np

from perdix.plots.styles.matplotlib import LINESTYLES, drawer


@drawer("band")
def draw_band(fig, ax, spec, data, rng, ctx):
    alpha = float(rng.choice([0.2, 0.3, 0.4]))
    band_edges = bool(rng.random() < 0.4)
    legend_frame = bool(rng.random() < 0.7)
    ch = ctx["choices"]
    ch.update({"band_alpha": alpha, "band_edges": band_edges, "legend_frame": legend_frame, "series": []})
    colors = ctx["colors"]
    x = data["x"]
    for i, s in enumerate(spec.series):
        color = colors[i % len(colors)]
        ax.fill_between(x, data[f"{s.name}:lo"], data[f"{s.name}:hi"], color=color, alpha=alpha,
                        linewidth=0.8 if band_edges else 0, edgecolor=color if band_edges else "none",
                        label=f"{s.name} ({spec.extra['band_label']})")
        ax.plot(x, data[s.name], color=color, linestyle=LINESTYLES[i % 2], linewidth=1.5)
        ch["series"].append({"name": s.name, "color": matplotlib.colors.to_hex(color)})
    if spec.extra.get("points_name"):
        ax.errorbar(x, data["points"], yerr=data["points:err"], fmt="o", color="black", markersize=3,
                    elinewidth=1, label=spec.extra["points_name"])
    return {"loc": spec.legend_loc, "frameon": legend_frame, "fontsize": "small"}

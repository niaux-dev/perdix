"""matplotlib drawer for `line`."""

from __future__ import annotations

import matplotlib

from perdix.plots.styles.matplotlib import LINESTYLES, MARKERS, drawer


@drawer("line")
def draw_line(fig, ax, spec, data, rng, ctx):
    vary_linestyle = bool(rng.random() < 0.4)
    marker = MARKERS[int(rng.integers(len(MARKERS)))]
    legend_frame = bool(rng.random() < 0.7)
    ch = ctx["choices"]
    ch.update({"marker": marker, "vary_linestyle": vary_linestyle, "legend_frame": legend_frame,
               "series": []})
    colors = ctx["colors"]
    for i, s in enumerate(spec.series):
        color = colors[i % len(colors)]
        ls = LINESTYLES[i % len(LINESTYLES)] if vary_linestyle else "-"
        ax.plot(data["x"], data[s.name], color=color, linestyle=ls, marker=marker,
                markersize=4, linewidth=1.5, label=s.name)
        ch["series"].append({"name": s.name, "color": matplotlib.colors.to_hex(color), "linestyle": ls})
    return {"loc": spec.legend_loc, "frameon": legend_frame}

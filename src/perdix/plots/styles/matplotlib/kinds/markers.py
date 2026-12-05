"""matplotlib drawer for `markers`."""

from __future__ import annotations

import matplotlib

from perdix.plots.styles.matplotlib import drawer

FILLED = ["o", "s", "^", "v", "D"]


@drawer("markers")
def draw_markers(fig, ax, spec, data, rng, ctx):
    capsize = float(rng.choice([0.0, 2.0, 3.0]))
    open_markers = bool(rng.random() < 0.3)
    legend_frame = bool(rng.random() < 0.7)
    ch = ctx["choices"]
    ch.update({"capsize": capsize, "open_markers": open_markers, "legend_frame": legend_frame, "series": []})
    colors = ctx["colors"]
    xerr = data.get("xerr")
    for i, s in enumerate(spec.series):
        color = colors[i % len(colors)]
        marker = FILLED[i % len(FILLED)]
        ax.errorbar(data["x"], data[s.name], yerr=data[f"{s.name}:yerr"], xerr=xerr,
                    fmt=marker, color=color, markersize=4, capsize=capsize, elinewidth=1,
                    markerfacecolor="none" if open_markers else color, label=s.name)
        ch["series"].append({"name": s.name, "color": matplotlib.colors.to_hex(color), "marker": marker})
    return {"loc": spec.legend_loc, "frameon": legend_frame}

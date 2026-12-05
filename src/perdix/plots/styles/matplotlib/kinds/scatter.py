"""matplotlib drawer for `scatter`."""

from __future__ import annotations

import matplotlib

from perdix.plots.styles.matplotlib import drawer

MARKERS = ["o", ".", "s", "^", "x", "+"]


@drawer("scatter")
def draw_scatter(fig, ax, spec, data, rng, ctx):
    marker = MARKERS[int(rng.integers(len(MARKERS)))]
    size = float(rng.choice([2.0, 4.0, 8.0, 12.0]))
    alpha = float(rng.choice([0.4, 0.6, 0.8, 1.0]))
    legend_frame = bool(rng.random() < 0.7)
    ch = ctx["choices"]
    ch.update({"marker": marker, "size": size, "alpha": alpha, "legend_frame": legend_frame, "series": []})
    colors = ctx["colors"]
    for i, s in enumerate(spec.series):
        color = colors[i % len(colors)]
        ax.scatter(data[f"{s.name}:x"], data[f"{s.name}:y"], s=size, marker=marker, alpha=alpha,
                   color=color, label=s.name, linewidths=0.8 if marker in ("x", "+") else 0)
        ch["series"].append({"name": s.name, "color": matplotlib.colors.to_hex(color)})
    return {"loc": spec.legend_loc, "frameon": legend_frame, "markerscale": 2.0}

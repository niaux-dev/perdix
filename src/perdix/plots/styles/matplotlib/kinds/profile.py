"""matplotlib drawer for `profile`."""

from __future__ import annotations

import matplotlib
import numpy as np

from perdix.plots.styles.matplotlib import drawer

MARKERS = ["o", "s", "^", "v", "D"]


@drawer("profile")
def draw_profile(fig, ax, spec, data, rng, ctx):
    open_markers = bool(rng.random() < 0.3)
    legend_frame = bool(rng.random() < 0.7)
    ch = ctx["choices"]
    ch.update({"open_markers": open_markers, "legend_frame": legend_frame, "series": []})
    lo, hi = np.asarray(data["x_lo"]), np.asarray(data["x_hi"])
    xc, xe = 0.5 * (lo + hi), 0.5 * (hi - lo)
    for i, s in enumerate(spec.series):
        color = ctx["colors"][i % len(ctx["colors"])]
        mk = MARKERS[i % len(MARKERS)]
        ax.errorbar(xc, data[f"{s.name}:mean"], xerr=xe, yerr=data[f"{s.name}:err"], fmt=mk, color=color,
                    markersize=4, elinewidth=1, markerfacecolor="none" if open_markers else color, label=s.name)
        ch["series"].append({"name": s.name, "color": matplotlib.colors.to_hex(color), "marker": mk})
    return {"loc": spec.legend_loc, "frameon": legend_frame}

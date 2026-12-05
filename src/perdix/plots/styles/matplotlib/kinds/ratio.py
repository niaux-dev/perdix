"""matplotlib drawer for `ratio` (main panel + ratio panel)."""

from __future__ import annotations

import matplotlib
import numpy as np

from perdix.plots.styles.matplotlib import apply_axis, drawer


@drawer("ratio", manages_axes=True)
def draw_ratio(fig, _ax, spec, data, rng, ctx):
    pred_color = ctx["colors"][int(rng.integers(3))]
    legend_frame = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"prediction_color": matplotlib.colors.to_hex(pred_color), "legend_frame": legend_frame})
    ctx["no_tight_layout"] = True

    gs = fig.add_gridspec(2, 1, height_ratios=spec.extra["height_ratios"], hspace=0.05,
                          left=0.15, right=0.96, top=0.96, bottom=0.12)
    ax = fig.add_subplot(gs[0])
    rax = fig.add_subplot(gs[1], sharex=ax)
    edges = np.asarray(data["edges"])
    centres = 0.5 * (edges[1:] + edges[:-1])
    d, p = np.asarray(data["data"]), np.asarray(data["prediction"])
    r = np.array([np.nan if v is None else v for v in data["ratio"]])
    re = np.array([np.nan if v is None else v for v in data["ratio_err"]])

    ax.stairs(p, edges, fill=True, color=pred_color, alpha=0.5, label=spec.extra["prediction_name"])
    nz = d > 0
    ax.errorbar(centres[nz], d[nz], yerr=np.sqrt(d[nz]), fmt="o", color="black", markersize=3,
                elinewidth=1, label=spec.extra["data_name"])
    apply_axis(ax, spec.y, "y")
    ax.tick_params(labelbottom=False)
    ax.legend(loc=spec.legend_loc, frameon=legend_frame)

    ok = np.isfinite(r) & nz
    rax.errorbar(centres[ok], r[ok], yerr=re[ok], fmt="o", color="black", markersize=3, elinewidth=1)
    rax.axhline(1.0, color=pred_color, linewidth=1)
    rax.set_ylim(*spec.extra["ratio_axis"]["lim"])
    rax.set_ylabel(spec.extra["ratio_axis"]["label"])
    apply_axis(rax, spec.x, "x")
    if ch["grid"]:
        ax.grid(True, alpha=0.3)
        rax.grid(True, alpha=0.3)
    return None

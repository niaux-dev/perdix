"""matplotlib drawer for `bar`."""

from __future__ import annotations

import matplotlib
import numpy as np

from perdix.plots.styles.matplotlib import drawer


@drawer("bar")
def draw_bar(fig, ax, spec, data, rng, ctx):
    value_labels = bool(rng.random() < 0.35)
    edge = bool(rng.random() < 0.4)
    legend_frame = bool(rng.random() < 0.7)
    ch = ctx["choices"]
    ch.update({"value_labels": value_labels, "edges": edge, "legend_frame": legend_frame, "groups": []})
    ex = spec.extra
    cats, groups = data["categories"], data["groups"]
    pos = np.arange(len(cats))
    horiz = ex["orientation"] == "horizontal"
    bar = ax.barh if horiz else ax.bar
    ng = len(groups)
    width = 0.8 / ng if ex["mode"] == "grouped" else 0.7
    base = np.zeros(len(cats))
    for i, (g, vals) in enumerate(groups.items()):
        vals = np.asarray(vals, dtype=float)
        color = ctx["colors"][i % len(ctx["colors"])]
        offset = (i - (ng - 1) / 2) * width if ex["mode"] == "grouped" else 0.0
        kw = {"left": base} if horiz else {"bottom": base}
        if ex["mode"] != "stacked":
            kw = {}
        bars = bar(pos + offset, vals, width, color=color, label=g if ng > 1 else None,
                   edgecolor="black" if edge else None, linewidth=0.5 if edge else 0, **kw)
        if value_labels and ex["mode"] != "stacked":
            ax.bar_label(bars, labels=[f"{v:g}" for v in vals], fontsize="x-small", padding=1)
        if ex["mode"] == "stacked":
            base = base + vals
        ch["groups"].append({"name": g, "color": matplotlib.colors.to_hex(color)})
    if horiz:
        ax.set_yticks(pos, cats)
        ax.set_xlabel(ex["value_label"])
        ax.set_ylabel(ex["category_name"].capitalize())
        if ex["log_scale"]:
            ax.set_xscale("log")
        if ch["grid"]:
            ax.grid(True, axis="x", alpha=0.3)
    else:
        ax.set_xticks(pos, cats)
        ax.set_ylabel(ex["value_label"])
        ax.set_xlabel(ex["category_name"].capitalize())
        if ex["log_scale"]:
            ax.set_yscale("log")
        if ch["grid"]:
            ax.grid(True, axis="y", alpha=0.3)
    ctx["no_grid"] = True
    return {"loc": spec.legend_loc, "frameon": legend_frame, "fontsize": "small"} if ng > 1 else None

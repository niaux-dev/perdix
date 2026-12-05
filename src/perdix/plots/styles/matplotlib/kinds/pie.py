"""matplotlib drawer for `pie`."""

from __future__ import annotations

import numpy as np

from perdix.plots.styles.matplotlib import drawer


@drawer("pie")
def draw_pie(fig, ax, spec, data, rng, ctx):
    labels_on_slices = bool(rng.random() < 0.5)
    show_pct = bool(rng.random() < 0.6)
    donut = bool(rng.random() < 0.25)
    startangle = float(rng.choice([0, 90, 140]))
    ctx["choices"].update({"labels_on_slices": labels_on_slices, "percentages": show_pct,
                           "donut": donut, "startangle": startangle})
    colors = [ctx["colors"][k % len(ctx["colors"])] for k in range(len(data["labels"]))]
    wedges, *_ = ax.pie(np.asarray(data["values"], dtype=float),
                        labels=data["labels"] if labels_on_slices else None,
                        autopct="%1.1f%%" if show_pct else None, pctdistance=0.75 if donut else 0.6,
                        startangle=startangle, counterclock=False, colors=colors,
                        wedgeprops={"width": 0.45, "edgecolor": "white"} if donut else {"edgecolor": "white"},
                        textprops={"fontsize": "small"})
    ax.set_aspect("equal")
    if labels_on_slices:
        return None
    ctx["bbox_tight"] = True
    return {"handles": wedges, "labels": data["labels"], "loc": "center left",
            "bbox_to_anchor": (1.0, 0.5), "frameon": False, "fontsize": "small"}

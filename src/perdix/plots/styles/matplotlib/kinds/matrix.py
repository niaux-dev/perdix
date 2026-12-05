"""matplotlib drawer for `matrix`."""

from __future__ import annotations

import numpy as np

from perdix.plots.styles.matplotlib import drawer


@drawer("matrix")
def draw_matrix(fig, ax, spec, data, rng, ctx):
    colorbar = bool(rng.random() < 0.6)
    rotate = bool(rng.random() < 0.5)
    ctx["no_grid"] = True
    ctx["choices"].update({"colorbar": colorbar, "rotate_xlabels": rotate, "cmap": spec.extra["cmap"], "grid": False})
    m = np.asarray(data["values"], dtype=float)
    labels, dec = data["labels"], data["decimals"]
    lo, hi = spec.extra["vrange"]
    im = ax.imshow(m, cmap=spec.extra["cmap"], vmin=lo, vmax=hi)
    n = len(labels)
    fs = max(5.0, 10.0 - 0.5 * n)
    for i in range(n):
        for j in range(n):
            v = m[i, j]
            r, g, b, _ = im.cmap(im.norm(v))
            dark = 0.299 * r + 0.587 * g + 0.114 * b < 0.5      # text colour from the cell's luminance
            ax.text(j, i, f"{v:.{dec}f}", ha="center", va="center", fontsize=fs,
                    color="white" if dark else "black")
    ax.set_xticks(range(n), labels, rotation=45 if rotate else 0, ha="right" if rotate else "center")
    ax.set_yticks(range(n), labels)
    if spec.extra["row_label"]:
        ax.set_ylabel(spec.extra["row_label"])
        ax.set_xlabel(spec.extra["col_label"])
    if colorbar:
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    return None

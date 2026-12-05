"""matplotlib drawer for `hist2d`."""

from __future__ import annotations

import numpy as np
from matplotlib.colors import LogNorm

from perdix.plots.styles.matplotlib import drawer

CMAPS = ["viridis", "plasma", "inferno", "cividis", "Blues", "YlOrRd", "jet"]


@drawer("hist2d")
def draw_hist2d(fig, ax, spec, data, rng, ctx):
    cmap = str(rng.choice(CMAPS))
    empty_white = bool(rng.random() < 0.5)
    ctx["no_grid"] = True
    ctx["choices"].update({"cmap": cmap, "empty_bins_white": empty_white, "z_scale": spec.extra["z_scale"],
                           "grid": False})
    counts = np.asarray(data["counts"], dtype=float)
    z = np.where(counts > 0, counts, np.nan) if empty_white or spec.extra["z_scale"] == "log" else counts
    norm = LogNorm(vmin=1, vmax=max(counts.max(), 2)) if spec.extra["z_scale"] == "log" else None
    mesh = ax.pcolormesh(data["x_edges"], data["y_edges"], z.T, cmap=cmap, norm=norm)
    cb = fig.colorbar(mesh, ax=ax)
    cb.set_label(spec.extra["z_label"])
    return None

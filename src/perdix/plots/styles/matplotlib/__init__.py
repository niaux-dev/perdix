"""Plain matplotlib style (first style)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from perdix.plots.spec import PlotSpec  # noqa: E402
from perdix.plots.styles.base import FigureStyle, register  # noqa: E402

PALETTES = {
    "tab10": list(plt.get_cmap("tab10").colors),
    "dark2": list(plt.get_cmap("Dark2").colors),
    "set1": list(plt.get_cmap("Set1").colors),
}
MARKERS = ["o", "s", "^", "v", "D", None]
LINESTYLES = ["-", "--", "-.", ":"]


@register
class MatplotlibStyle(FigureStyle):
    name = "matplotlib"

    def render(self, spec: PlotSpec, data: dict[str, np.ndarray], rng: np.random.Generator,
               out_stem: Path, dpi: int) -> dict:
        if spec.kind != "line":
            raise NotImplementedError(f"matplotlib style: kind {spec.kind!r} not implemented yet")

        palette = str(rng.choice(list(PALETTES)))
        fontsize = float(rng.choice([8, 9, 10, 11]))
        grid = bool(rng.random() < 0.5)
        vary_linestyle = bool(rng.random() < 0.4)
        marker = MARKERS[int(rng.integers(len(MARKERS)))]
        legend_frame = bool(rng.random() < 0.7)

        choices = {"palette": palette, "fontsize": fontsize, "grid": grid, "marker": marker,
                   "vary_linestyle": vary_linestyle, "legend_frame": legend_frame, "series": []}
        with plt.rc_context({"font.size": fontsize, "font.family": "DejaVu Sans"}):
            fig, ax = plt.subplots(figsize=spec.figsize)
            for i, s in enumerate(spec.series):
                color = PALETTES[palette][i % len(PALETTES[palette])]
                ls = LINESTYLES[i % len(LINESTYLES)] if vary_linestyle else "-"
                ax.plot(data["x"], data[s.name], color=color, linestyle=ls, marker=marker,
                        markersize=4, linewidth=1.5, label=s.name)
                choices["series"].append({"name": s.name, "color": matplotlib.colors.to_hex(color),
                                          "linestyle": ls})
            ax.set_xscale(spec.x.scale)
            ax.set_yscale(spec.y.scale)
            ax.set_xlim(*spec.x.lim)
            ax.set_ylim(*spec.y.lim)
            ax.set_xlabel(spec.x.label)
            ax.set_ylabel(spec.y.label)
            if spec.title:
                ax.set_title(spec.title)
            if grid:
                ax.grid(True, alpha=0.3)
            ax.legend(loc=spec.legend_loc, frameon=legend_frame)
            fig.tight_layout()
            fig.savefig(out_stem.with_suffix(".pdf"), metadata={"CreationDate": None})
            fig.savefig(out_stem.with_suffix(".png"), dpi=dpi, metadata={"Software": None})
            plt.close(fig)
        return choices

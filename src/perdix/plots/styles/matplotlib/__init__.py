"""Plain matplotlib style (first style).

The common part (figure, fonts, palette, grid, axes, legend, saving) lives here; each plot
kind has a drawer in perdix/plots/styles/matplotlib/kinds/<kind>.py, registered with
`@drawer("<kind>")` and loaded automatically.
"""

from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path
from typing import Callable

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

# drawer(fig, ax, spec, data, rng, ctx) -> legend settings ({"loc", "frameon"}) or None.
# ctx has "colors" (the palette) and "choices" (dict the drawer adds its random choices to).
# A drawer registered with manages_axes=True gets ax=None and creates and labels its own
# axes (ratio pads, twin axes, panel grids); the common code then only saves the figure.
Drawer = Callable[..., "dict | None"]
DRAWERS: dict[str, Drawer] = {}
MANAGES_AXES: set[str] = set()


def drawer(kind: str, manages_axes: bool = False):
    def deco(fn: Drawer) -> Drawer:
        DRAWERS[kind] = fn
        if manages_axes:
            MANAGES_AXES.add(kind)
        return fn
    return deco


def apply_axis(ax, axis, which: str, label: bool = True) -> None:
    """Apply an AxisSpec (scale, limits, label) to the x or y axis of `ax`."""
    getattr(ax, f"set_{which}scale")(axis.scale)
    getattr(ax, f"set_{which}lim")(*axis.lim)
    if label:
        getattr(ax, f"set_{which}label")(axis.label)


def _load_drawers() -> None:
    from perdix.plots.styles.matplotlib import kinds
    for mod in pkgutil.iter_modules(kinds.__path__):
        if not mod.name.startswith("_"):
            importlib.import_module(f"perdix.plots.styles.matplotlib.kinds.{mod.name}")


@register
class MatplotlibStyle(FigureStyle):
    name = "matplotlib"

    def render(self, spec: PlotSpec, data: dict[str, np.ndarray], rng: np.random.Generator,
               out_stem: Path, dpi: int) -> dict:
        _load_drawers()
        if spec.kind not in DRAWERS:
            raise NotImplementedError(f"matplotlib style: kind {spec.kind!r} not implemented yet")

        palette = str(rng.choice(list(PALETTES)))
        fontsize = float(rng.choice([8, 9, 10, 11]))
        grid = bool(rng.random() < 0.5)
        choices = {"palette": palette, "fontsize": fontsize, "grid": grid}
        ctx = {"colors": PALETTES[palette], "choices": choices}

        with plt.rc_context({"font.size": fontsize, "font.family": "DejaVu Sans"}):
            if spec.kind in MANAGES_AXES:
                fig = plt.figure(figsize=spec.figsize)
                DRAWERS[spec.kind](fig, None, spec, data, rng, ctx)
                if not ctx.get("no_tight_layout"):
                    fig.tight_layout()
                self._save(fig, out_stem, dpi, ctx)
                plt.close(fig)
                return choices
            fig, ax = plt.subplots(figsize=spec.figsize)
            legend = DRAWERS[spec.kind](fig, ax, spec, data, rng, ctx)
            if spec.x is not None:
                ax.set_xscale(spec.x.scale)
                ax.set_xlim(*spec.x.lim)
                ax.set_xlabel(spec.x.label)
            if spec.y is not None:
                ax.set_yscale(spec.y.scale)
                ax.set_ylim(*spec.y.lim)
                ax.set_ylabel(spec.y.label)
            if spec.title:
                ax.set_title(spec.title)
            if grid and spec.x is not None and not ctx.get("no_grid"):
                ax.grid(True, alpha=0.3)
            if legend is not None:
                ax.legend(**legend)
            fig.tight_layout()
            self._save(fig, out_stem, dpi, ctx)
            plt.close(fig)
        return choices

    @staticmethod
    def _save(fig, out_stem: Path, dpi: int, ctx: dict) -> None:
        extra = {"bbox_inches": "tight"} if ctx.get("bbox_tight") else {}  # legends outside the axes
        fig.savefig(out_stem.with_suffix(".pdf"), metadata={"CreationDate": None}, **extra)
        fig.savefig(out_stem.with_suffix(".png"), dpi=dpi, metadata={"Software": None}, **extra)

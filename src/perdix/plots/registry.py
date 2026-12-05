"""Inventory of plot generators.

Each plot kind registers itself with `@register_plot`. `perdix list` and
docs/generators.md are built from this registry; a test checks that the doc is current.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

from perdix.plots.spec import PlotSpec

PlotMaker = Callable[[str, np.random.Generator], "tuple[PlotSpec, dict[str, np.ndarray]]"]


@dataclass(frozen=True)
class PlotGenerator:
    kind: str
    make: PlotMaker
    description: str
    data_format: str          # what the saved data file contains
    styles: tuple[str, ...]   # figure styles that can draw this kind


PLOT_GENERATORS: dict[str, PlotGenerator] = {}


def register_plot(kind: str, description: str, data_format: str, styles: tuple[str, ...] = ("matplotlib",)):
    def deco(fn: PlotMaker) -> PlotMaker:
        if kind in PLOT_GENERATORS:
            raise ValueError(f"plot kind {kind!r} registered twice")
        PLOT_GENERATORS[kind] = PlotGenerator(kind, fn, description, data_format, tuple(styles))
        return fn
    return deco


def get_plot_generator(kind: str) -> PlotGenerator:
    _load_all()
    if kind not in PLOT_GENERATORS:
        raise KeyError(f"unknown plot kind {kind!r}; available: {sorted(PLOT_GENERATORS)}")
    return PLOT_GENERATORS[kind]


def all_plot_generators() -> list[PlotGenerator]:
    _load_all()
    return [PLOT_GENERATORS[k] for k in sorted(PLOT_GENERATORS)]


def _load_all() -> None:
    # importing the modules registers their generators
    from perdix.plots import line  # noqa: F401

"""Inventory of plot generators.

Every module in `perdix.plots.kinds` registers one plot kind with `@register_plot`:
a data + spec generator, a `facts` function that tells the text writer what the
figure shows (with the numbers it may quote), and the format of the saved data.
`perdix list` and docs/generators.md are built from this registry; a test checks
that the doc is current.

Adding a kind = one module in perdix/plots/kinds/, one drawer per style in
perdix/plots/styles/<style>/kinds/, one Mneme converter in perdix.truth.to_mneme,
one test file, and removing it from
PLANNED_PLOTS in perdix.inventory.
"""

from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass
from typing import Callable

import numpy as np

from perdix.plots.spec import PlotSpec

PlotMaker = Callable[[str, np.random.Generator], "tuple[PlotSpec, dict[str, np.ndarray]]"]
FactsFn = Callable[[PlotSpec, dict], dict]


@dataclass(frozen=True)
class PlotGenerator:
    kind: str
    make: PlotMaker
    facts: FactsFn
    description: str
    data_format: str          # human description of the saved data
    file_format: str          # "csv" (equal-length columns) or "json"
    styles: tuple[str, ...]   # figure styles that can draw this kind


PLOT_GENERATORS: dict[str, PlotGenerator] = {}


def register_plot(kind: str, description: str, data_format: str, facts: FactsFn,
                  file_format: str = "csv", styles: tuple[str, ...] = ("matplotlib", "root", "paw")):
    if file_format not in ("csv", "json"):
        raise ValueError(f"file_format must be csv or json, not {file_format!r}")

    def deco(fn: PlotMaker) -> PlotMaker:
        if kind in PLOT_GENERATORS:
            raise ValueError(f"plot kind {kind!r} registered twice")
        PLOT_GENERATORS[kind] = PlotGenerator(kind, fn, facts, description, data_format,
                                              file_format, tuple(styles))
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
    """Import every module in perdix.plots.kinds; importing registers the kind."""
    from perdix.plots import kinds
    for mod in pkgutil.iter_modules(kinds.__path__):
        if mod.name.startswith("_"):
            continue
        importlib.import_module(f"perdix.plots.kinds.{mod.name}")

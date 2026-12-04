"""FigureStyle interface: turns spec + data into a vector file and a PNG."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import numpy as np

from perdix.plots.spec import PlotSpec


class FigureStyle(ABC):
    name: str = "base"

    @abstractmethod
    def render(self, spec: PlotSpec, data: dict[str, np.ndarray], rng: np.random.Generator,
               out_stem: Path, dpi: int) -> dict:
        """Write `out_stem`.pdf and `out_stem`.png.

        Returns the style's own random choices (colours, fonts, ...) so they can be
        recorded in the manifest.
        """


_REGISTRY: dict[str, type[FigureStyle]] = {}


def register(cls: type[FigureStyle]) -> type[FigureStyle]:
    _REGISTRY[cls.name] = cls
    return cls


def get_style(name: str) -> FigureStyle:
    if name not in _REGISTRY:
        raise KeyError(f"unknown figure style {name!r}; known: {sorted(_REGISTRY)}")
    return _REGISTRY[name]()

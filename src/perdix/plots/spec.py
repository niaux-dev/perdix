"""PlotSpec: what a plot shows, independent of how a style draws it."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class AxisSpec:
    quantity: dict          # Quantity.to_dict()
    label: str
    scale: str              # "linear" | "log"
    lim: list[float]


@dataclass
class SeriesSpec:
    name: str
    generator: dict         # shape + params used to create the data (informational)


@dataclass
class PlotSpec:
    id: str
    kind: str               # registered plot kind, see perdix.plots.registry
    x: AxisSpec | None = None
    y: AxisSpec | None = None
    series: list[SeriesSpec] = field(default_factory=list)
    legend_loc: str | None = None
    figsize: list[float] = field(default_factory=lambda: [5.0, 3.5])
    title: str | None = None
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

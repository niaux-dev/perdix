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
    kind: str               # "line" (milestone 1); more kinds later
    x: AxisSpec
    y: AxisSpec
    series: list[SeriesSpec]
    legend_loc: str
    figsize: list[float]
    title: str | None = None
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

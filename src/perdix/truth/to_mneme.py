"""Perdix truth as Mneme items (the Daedalus common data model, github.com/niaux-dev/mneme).

Every figure Perdix makes is also written as one Mneme plot item (``mneme/plot/1``): a
description of what is drawn (panels, axes, series and how each series is drawn) plus one
long table with a row per point, bin, cell or wedge. Its record has stage ``generated``, the
Perdix generator run (tool, version, seed, bundle and figure) as its source, and is ``open``,
since the numbers are synthetic. The bundle's own data/ and specs/ files stay as they are.

The description is independent of the figure style: the same spec and data give the same
Mneme id whatever style drew them. Choices a style makes at random (colours, markers, a
histogram drawn filled or as points) stay in the bundle's manifest.

Adding a plot kind means one more converter in CONVERTERS; the kind checks fail without it.
"""

from __future__ import annotations

import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import mneme
from mneme import Axis, Catalogue, Panel, PlotDescription, Series

from perdix import __version__
from perdix.plots.spec import AxisSpec, PlotSpec

TOOL = "perdix"
PRODUCER = {"tool": TOOL, "version": __version__}
OPEN = {"level": "open"}


# ---------------------------------------------------------------- helpers

def _f(v) -> float | None:
    """Plain float (None for missing / NaN), so numpy scalars never reach the hash."""
    if v is None:
        return None
    v = float(v)
    return None if math.isnan(v) else v


def _axis(a: AxisSpec | dict | None, **over) -> Axis:
    if a is None:
        return Axis(**over)
    if isinstance(a, dict):
        a = AxisSpec(**a)
    q = a.quantity or {}
    kw = {"label": a.label, "quantity": q.get("name"), "symbol": q.get("symbol"),
          "unit": q.get("unit"), "scale": a.scale,
          "lim": None if a.lim is None else [float(v) for v in a.lim]}
    kw.update(over)
    return Axis(**kw)


class _Table:
    """Collects the long-format rows of one plot."""

    def __init__(self):
        self.cols: dict[str, list] = {"series": []}

    def add(self, series: int, **values) -> None:
        n = len(self.cols["series"])
        for k in values:
            if k not in self.cols:
                self.cols[k] = [None] * n
        for k, col in self.cols.items():
            if k == "series":
                col.append(series)
            elif k == "label":
                col.append(values.get(k))
            else:
                col.append(_f(values.get(k)))


def _centres(edges) -> list[float]:
    return [0.5 * (float(a) + float(b)) for a, b in zip(edges[:-1], edges[1:])]


def _xy_panel(spec: PlotSpec) -> Panel:
    return Panel(x=_axis(spec.x), y=_axis(spec.y))


# ---------------------------------------------------------------- one converter per kind

def _line(spec, data):
    t = _Table()
    for i, s in enumerate(spec.series):
        for x, y in zip(data["x"], data[s.name]):
            t.add(i, x=x, y=y)
    return [_xy_panel(spec)], [Series(s.name, "line") for s in spec.series], t, {}


def _markers(spec, data):
    t = _Table()
    xerr = data.get("xerr")
    for i, s in enumerate(spec.series):
        for j, (x, y, e) in enumerate(zip(data["x"], data[s.name], data[f"{s.name}:yerr"])):
            ex = None if xerr is None else xerr[j]
            t.add(i, x=x, y=y, ex_lo=ex, ex_hi=ex, ey_lo=e, ey_hi=e)
    return [_xy_panel(spec)], [Series(s.name, "markers") for s in spec.series], t, {}


def _band(spec, data):
    t, series = _Table(), []
    label = spec.extra.get("band_label")
    for s in spec.series:
        k = len(series)
        series.append(Series(s.name, "line"))
        series.append(Series(f"{s.name} ({label})" if label else s.name, "band"))
        for x, y, lo, hi in zip(data["x"], data[s.name], data[f"{s.name}:lo"], data[f"{s.name}:hi"]):
            t.add(k, x=x, y=y)
            t.add(k + 1, x=x, y_lo=lo, y_hi=hi)
    if spec.extra.get("points_name"):
        k = len(series)
        series.append(Series(spec.extra["points_name"], "markers"))
        for x, y, e in zip(data["x"], data["points"], data["points:err"]):
            t.add(k, x=x, y=y, ey_lo=e, ey_hi=e)
    return [_xy_panel(spec)], series, t, {}


def _bar(spec, data):
    ex = spec.extra
    cats = list(data["categories"])
    scale = "log" if ex.get("log_scale") else "linear"
    panel = Panel(x=Axis(ex["category_name"].capitalize(), quantity=ex["category_name"],
                         scale="category", categories=cats),
                  y=Axis(ex["value_label"], quantity=ex["quantity"], unit=ex.get("unit"), scale=scale))
    t, series = _Table(), []
    for i, (g, vals) in enumerate(data["groups"].items()):
        series.append(Series(g, "bar"))
        for c, v in zip(cats, vals):
            t.add(i, label=c, y=v)
    # x is the category axis and y the value axis, also for horizontal bars.
    return [panel], series, t, {"mode": ex["mode"], "orientation": ex["orientation"]}


def _contour(spec, data):
    t = _Table()
    xs, ys, z = data["x"], data["y"], data["z"]
    for ix, x in enumerate(xs):
        for iy, y in enumerate(ys):
            t.add(0, x=x, y=y, z=z[ix][iy])
    bx, by = data["best_fit"]
    t.add(1, x=bx, y=by)
    series = [Series(spec.series[0].name, "contour"), Series("best fit", "markers")]
    extra = {"z": "-2 Delta lnL", "levels": [float(v) for v in data["levels"]],
             "level_names": list(data["level_names"]), "filled": bool(spec.extra.get("filled"))}
    return [_xy_panel(spec)], series, t, extra


def _binning(spec) -> dict:
    """Non-equidistant bins are flagged (x_binning / y_binning: "variable", or "log" for bins
    equal in log10); no flag means equal bins on the axis's scale."""
    return {k: spec.extra[k] for k in ("x_binning", "y_binning") if spec.extra.get(k)}


def _hist1d(spec, data):
    t = _Table()
    e = data["edges"]
    for lo, hi, n in zip(e[:-1], e[1:], data["counts"]):
        t.add(0, x_lo=lo, x_hi=hi, y=n)
    return [_xy_panel(spec)], [Series(spec.series[0].name, "hist")], t, _binning(spec)


def _hist_stacked(spec, data):
    t, series = _Table(), []
    e = data["edges"]
    for i, (name, counts) in enumerate(data["components"].items()):
        series.append(Series(name, "hist"))
        for lo, hi, n in zip(e[:-1], e[1:], counts):
            t.add(i, x_lo=lo, x_hi=hi, y=n)
    # y holds each component's own counts; the drawing stacks them in series order.
    return [_xy_panel(spec)], series, t, {"stacked": True, **_binning(spec)}


def _hist2d(spec, data):
    t = _Table()
    xe, ye, c = data["x_edges"], data["y_edges"], data["counts"]
    for ix in range(len(xe) - 1):
        for iy in range(len(ye) - 1):
            t.add(0, x_lo=xe[ix], x_hi=xe[ix + 1], y_lo=ye[iy], y_hi=ye[iy + 1], z=c[ix][iy])
    extra = {"z_label": spec.extra.get("z_label"), "z_scale": spec.extra.get("z_scale"), **_binning(spec)}
    return [_xy_panel(spec)], [Series(spec.series[0].name, "cells")], t, extra


def _matrix(spec, data):
    ex = spec.extra
    labels = list(data["labels"])
    # Cell (row i, column j) sits at x = j, y = i (row 0 drawn at the top, as in imshow).
    panel = Panel(x=Axis(ex.get("col_label") or "", scale="category", categories=labels),
                  y=Axis(ex.get("row_label") or "", scale="category", categories=labels))
    t = _Table()
    for i, row in enumerate(data["values"]):
        for j, v in enumerate(row):
            t.add(0, x_lo=j - 0.5, x_hi=j + 0.5, y_lo=i - 0.5, y_hi=i + 0.5, z=v)
    extra = {"matrix_type": ex["matrix_type"], "z_range": [float(v) for v in ex["vrange"]],
             "decimals": int(data["decimals"]), "y_origin": "top"}
    return [panel], [Series(spec.series[0].name, "cells")], t, extra


def _multipanel(spec, data):
    panels, series, t = [], [], _Table()
    for p, (pd, pspec) in enumerate(zip(data["panels"], spec.extra["panels"])):
        panels.append(Panel(x=_axis(spec.x), y=_axis(pspec["y"]), label=pd["label"]))
        for name, vals in pd["series"].items():
            k = len(series)
            series.append(Series(name, "line", panel=p))
            for x, y in zip(data["x"], vals):
                t.add(k, x=x, y=y)
    extra = {"layout": list(spec.extra["layout"]), "sharex": bool(spec.extra.get("sharex"))}
    return panels, series, t, extra


def _pie(spec, data):
    t = _Table()
    for lab, v in zip(data["labels"], data["values"]):
        t.add(0, label=lab, y=v)
    extra = {"quantity": spec.extra.get("quantity"), "unit": spec.extra.get("unit")}
    return [Panel()], [Series(spec.series[0].name, "wedge")], t, extra


def _profile(spec, data):
    t, entries = _Table(), {}
    lo, hi = data["x_lo"], data["x_hi"]
    for i, s in enumerate(spec.series):
        for a, b, m, e in zip(lo, hi, data[f"{s.name}:mean"], data[f"{s.name}:err"]):
            half = 0.5 * (float(b) - float(a))
            t.add(i, x=0.5 * (float(a) + float(b)), x_lo=a, x_hi=b, y=m,
                  ex_lo=half, ex_hi=half, ey_lo=e, ey_hi=e)
        entries[s.name] = [int(v) for v in data[f"{s.name}:entries"]]
    # Entries per bin are not drawn, but are part of the truth.
    return [_xy_panel(spec)], [Series(s.name, "markers") for s in spec.series], t, \
        {"entries": entries, **_binning(spec)}


def _ratio(spec, data):
    ex = spec.extra
    ra = ex["ratio_axis"]
    panels = [Panel(x=_axis(spec.x), y=_axis(spec.y)),
              Panel(x=_axis(spec.x), y=Axis(ra["label"], quantity="data / prediction",
                                            lim=[float(v) for v in ra["lim"]]))]
    series = [Series(ex["prediction_name"], "hist"), Series(ex["data_name"], "markers"),
              Series(f"{ex['data_name']} / {ex['prediction_name']}", "markers", panel=1)]
    t = _Table()
    e = data["edges"]
    centres = _centres(e)
    for lo, hi, p in zip(e[:-1], e[1:], data["prediction"]):
        t.add(0, x_lo=lo, x_hi=hi, y=p)
    # Only the points that are drawn: bins with data, and ratios that are defined.
    for x, d in zip(centres, data["data"]):
        if d > 0:
            t.add(1, x=x, y=d, ey_lo=math.sqrt(d), ey_hi=math.sqrt(d))
    for x, d, r, re in zip(centres, data["data"], data["ratio"], data["ratio_err"]):
        if d > 0 and _f(r) is not None:
            t.add(2, x=x, y=r, ey_lo=re, ey_hi=re)
    return panels, series, t, {"height_ratios": list(ex["height_ratios"]), **_binning(spec)}


def _scatter(spec, data):
    t = _Table()
    for i, s in enumerate(spec.series):
        for x, y in zip(data[f"{s.name}:x"], data[f"{s.name}:y"]):
            t.add(i, x=x, y=y)
    return [_xy_panel(spec)], [Series(s.name, "markers") for s in spec.series], t, {}


def _twin_y(spec, data):
    y2 = spec.extra["y2"]
    panel = Panel(x=_axis(spec.x), y=_axis(spec.y), y2=_axis(y2))
    series = [Series(spec.y.quantity["name"], "line"), Series(y2["quantity"]["name"], "line", y_axis="y2")]
    t = _Table()
    for x, a in zip(data["x"], data["left"]):
        t.add(0, x=x, y=a)
    for x, b in zip(data["x"], data["right"]):
        t.add(1, x=x, y=b)
    return [panel], series, t, {}


Converter = Callable[[PlotSpec, dict], tuple]

CONVERTERS: dict[str, Converter] = {
    "band": _band, "bar": _bar, "contour": _contour, "hist1d": _hist1d, "hist2d": _hist2d,
    "hist_stacked": _hist_stacked, "line": _line, "markers": _markers, "matrix": _matrix,
    "multipanel": _multipanel, "pie": _pie, "profile": _profile, "ratio": _ratio,
    "scatter": _scatter, "twin_y": _twin_y,
}


# ---------------------------------------------------------------- items

def plot_content(spec: PlotSpec, data: dict) -> tuple[PlotDescription, dict[str, list]]:
    """Mneme description and data columns for one Perdix figure."""
    if spec.kind not in CONVERTERS:
        raise KeyError(f"no Mneme converter for plot kind {spec.kind!r} (add one to CONVERTERS)")
    panels, series, table, extra = CONVERTERS[spec.kind](spec, data)
    extra = {k: v for k, v in extra.items() if v is not None}
    desc = PlotDescription(kind=spec.kind, panels=panels, series=series, title=spec.title,
                           extra=extra)
    return desc, table.cols


def created_at() -> str | None:
    """SOURCE_DATE_EPOCH, if set, fixes the record's creation time (reproducible files)."""
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if not epoch:
        return None
    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def plot_item(spec: PlotSpec, data: dict, *, seed: int, bundle: str, figure: str,
              number: int | None = None, rendered: list[str] = ()) -> mneme.Item:
    """A new Mneme item (stage 'generated') for one figure of one bundle."""
    desc, cols = plot_content(spec, data)
    locator = {"bundle": bundle, "figure": figure}
    if number is not None:
        locator["number"] = number
    source = {"kind": "generator", "tool": TOOL, "version": __version__, "seed": int(seed),
              "locator": locator}
    links = [{"rel": "rendered_as", "target": f"{bundle}/{r}"} for r in rendered]
    return mneme.plot_item(desc, cols, stage="generated", producer=PRODUCER, sources=[source],
                           confidentiality=OPEN, links=links, title=f"{bundle} {figure}",
                           at=created_at())


def write_item(item: mneme.Item, bundle: Path, fid: str,
               catalogue: Catalogue | None = None) -> tuple[mneme.Item, str]:
    """Write bundle/mneme/<fid>.mneme.{json,parquet}; returns (item, path relative to bundle).

    JSON up to mneme's JSON_MAX_CELLS table cells, Parquet above. If the catalogue already
    holds this item (same numbers made before), its record is kept, so a rerun of the same
    seed does not fork the item's history.
    """
    if catalogue is not None:
        known = catalogue.record(item.id)
        if known is not None:
            item = item.with_record(known)
    suffix = mneme.item.JSON_SUFFIX if item.n_cells <= mneme.item.JSON_MAX_CELLS \
        else mneme.item.PARQUET_SUFFIX
    (bundle / "mneme").mkdir(parents=True, exist_ok=True)
    rel = f"mneme/{fid}{suffix}"
    mneme.write(item, bundle / rel)
    if catalogue is not None:
        catalogue.add(item, str((bundle / rel).resolve()))
    return item, rel


def open_catalogue(catalogue: Catalogue | str | Path | None) -> tuple[Catalogue | None, bool]:
    """(catalogue, opened_here): accepts an open Catalogue, a path, or None."""
    if catalogue is None or isinstance(catalogue, Catalogue):
        return catalogue, False
    Path(catalogue).parent.mkdir(parents=True, exist_ok=True)
    return Catalogue(catalogue), True

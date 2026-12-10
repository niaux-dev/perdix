"""ROOT style: figures drawn by real ROOT through PyROOT (not a matplotlib imitation).

Every figure is a TCanvas with the genuine ROOT objects (TGraph, TGraphErrors, TH1D, THStack,
TH2D, TPie, TGaxis, ...), saved by ROOT itself as PDF, SVG and PNG, plus a .root file with
the canvas and the drawn objects. Needs PyROOT: `pip install 'perdix[root]'`.

The common part (canvas, fonts, palette, frame, legend, saving) lives here; each plot kind
has a drawer in perdix/plots/styles/root/kinds/<kind>.py, registered with `@drawer("<kind>")`
and loaded automatically.

Determinism: ROOT stamps PDF and SVG files with the time and the file name, and writes PDFs
on an A4 page. `_save` prints from the output directory with a relative name, fixes the
dates, sets the PDF page (MediaBox) to the canvas (ROOT's CropBox) and rewrites the xref
table, so the same seed gives the same bytes. .root files are written with ROOT's
`reproducible` option.
"""

from __future__ import annotations

import contextlib
import importlib
import os
import pkgutil
import re
import warnings
import zlib
from pathlib import Path
from typing import Callable

import numpy as np

try:
    with warnings.catch_warnings():     # the PyPI wheels warn that they are an alpha
        warnings.filterwarnings("ignore", message=".*alpha stage", category=UserWarning)
        import ROOT
except ImportError as exc:  # pragma: no cover - depends on the environment
    raise ImportError("the 'root' figure style needs PyROOT: pip install 'perdix[root]'") from exc

from perdix.plots.spec import AxisSpec, PlotSpec
from perdix.plots.styles.base import FigureStyle, register

ROOT.gROOT.SetBatch(True)
ROOT.gErrorIgnoreLevel = ROOT.kWarning      # no "Info in <TCanvas::Print>" lines
ROOT.TH1.AddDirectory(False)                # histograms belong to us, not to gDirectory

# Colour sets (hex, turned into ROOT colour indices per figure).
PALETTES = {
    "root": ["#0000cc", "#cc0000", "#009900", "#cc00cc", "#ff9900", "#00cccc"],   # kBlue, kRed, ...
    "petroff6": ["#5790fc", "#f89c20", "#e42536", "#964a8b", "#9c9ca1", "#7a21dd"],
    "tab10": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"],
}
FONTS = {"helvetica": 42, "times": 132}
MARKERS = [20, 21, 22, 23, 33, 34]           # filled circle, square, triangles, diamond, cross
OPEN_MARKERS = [24, 25, 26, 32, 27, 28]
LINESTYLES = [1, 2, 9, 3]                    # solid, dashed, long dash, dotted

# drawer(canvas, spec, data, rng, ctx) -> legend settings ({"entries": [(obj, label, opt)],
# "loc": ...}) or None. ctx has "colors" (ROOT colour indices), "choices" (dict the drawer
# adds its random choices to), "keep" (keeps an object alive and stores it in the .root
# file under its name) and "frame" (draws axes from AxisSpecs). A drawer registered with
# manages_pads=True splits the canvas itself (ratio pads, panels); the common code then
# only saves.
Drawer = Callable[..., "dict | None"]
DRAWERS: dict[str, Drawer] = {}
MANAGES_PADS: set[str] = set()

_SYMBOLS = {"±": "#pm", "σ": "#sigma", "Δ": "#Delta", "χ": "#chi", "η": "#eta", "μ": "#mu"}


def tlatex(text: str) -> str:
    """Plain label -> TLatex, as a ROOT user would type it: V_bias -> V_{bias}, ± -> #pm."""
    text = re.sub(r"_(\w+)", r"_{\1}", text)
    for k, v in _SYMBOLS.items():
        text = text.replace(k, v)
    return text


def drawer(kind: str, manages_pads: bool = False):
    def deco(fn: Drawer) -> Drawer:
        DRAWERS[kind] = fn
        if manages_pads:
            MANAGES_PADS.add(kind)
        return fn
    return deco


def _load_drawers() -> None:
    from perdix.plots.styles.root import kinds
    for mod in pkgutil.iter_modules(kinds.__path__):
        if not mod.name.startswith("_"):
            importlib.import_module(f"perdix.plots.styles.root.kinds.{mod.name}")


def as_doubles(values) -> np.ndarray:
    return np.ascontiguousarray(np.asarray(values, dtype="float64"))


def pad_text_size(pad, ctx: dict, scale: float = 1.0) -> float:
    """Text size (fraction of the pad) that gives ctx["font_pt"] * scale points on the page."""
    canvas = pad.GetCanvas()
    side = min(pad.GetAbsWNDC() * canvas.GetWw(), pad.GetAbsHNDC() * canvas.GetWh())
    return ctx["font_pt"] * scale * ctx["dpi"] / 72 / side


def wide_y_labels(hist, logy: bool) -> bool:
    """Five-digit y labels (ROOT writes up to five digits before it switches to x 10^n), which
    reach into a y title at the usual offset."""
    top = max(abs(hist.GetMinimum()), abs(hist.GetMaximum()))
    return not logy and 9999.5 <= top < 99999.5


WIDE_Y_OFFSET = 1.3   # y title offset factor for five-digit labels


def size_axes(hist, size: float, y_offset: float = 1.35) -> None:
    """Label and title sizes (fractions of the pad) of a frame's x and y axes."""
    for ax in (hist.GetXaxis(), hist.GetYaxis()):
        ax.SetTitleSize(size)
        ax.SetLabelSize(0.85 * size)
    if wide_y_labels(hist, bool(ROOT.gPad and ROOT.gPad.GetLogy())):
        y_offset *= WIDE_Y_OFFSET
    hist.GetYaxis().SetTitleOffset(y_offset)


def frame(pad, x: AxisSpec | None, y: AxisSpec | None, title: str | None = None,
          x_label: bool = True):
    """Draw empty axes on `pad` from the specs (scale, limits, label); returns the frame TH1F."""
    pad.cd()
    if x is not None and x.scale == "log":
        pad.SetLogx()
    if y is not None and y.scale == "log":
        pad.SetLogy()
    x0, x1 = x.lim if x is not None else (0.0, 1.0)
    y0, y1 = y.lim if y is not None else (0.0, 1.0)
    # ROOT compares a point with a log frame's edges after log10 and back, so a point exactly
    # on the upper edge can land a rounding error outside and is not drawn; a frame wider by
    # 1e-9 (far below anything read off the page) keeps it
    if x is not None and x.scale == "log":
        x1 *= 1 + 1e-9
    if y is not None and y.scale == "log":
        y1 *= 1 + 1e-9
    h = pad.DrawFrame(x0, y0, x1, y1)
    # a log axis over less than a decade has one label or none unless ROOT adds the 2..9 x 10^n
    # (over more, the extra labels crowd into each other)
    for a, ax in ((x, h.GetXaxis()), (y, h.GetYaxis())):
        if a is not None and a.scale == "log" and a.lim[1] / a.lim[0] < 10:
            ax.SetMoreLogLabels()
    if x is not None and x_label:
        h.GetXaxis().SetTitle(tlatex(x.label))
    if y is not None:
        h.GetYaxis().SetTitle(tlatex(y.label))
        if wide_y_labels(h, y.scale == "log"):
            h.GetYaxis().SetTitleOffset(h.GetYaxis().GetTitleOffset() * WIDE_Y_OFFSET)
    if title:
        h.SetTitle(tlatex(title))
    return h


def th1(name: str, edges, values, errors=None, title: str = ""):
    """A TH1D with variable bins; errors default to sqrt(N)."""
    edges = as_doubles(edges)
    h = ROOT.TH1D(name, tlatex(title), len(edges) - 1, edges)
    values = np.asarray(values, dtype=float)
    errors = np.sqrt(np.clip(values, 0, None)) if errors is None else np.asarray(errors, dtype=float)
    for i, (v, e) in enumerate(zip(values, errors)):
        h.SetBinContent(i + 1, float(v))
        h.SetBinError(i + 1, float(e))
    return h


def hex_color(index: int) -> str:
    return ROOT.gROOT.GetColor(index).AsHexString()


LEGEND_BOXES = {   # NDC boxes inside the frame, by matplotlib-style location
    "upper right": (0.60, 0.70, 0.92, 0.90), "upper left": (0.18, 0.70, 0.50, 0.90),
    "lower right": (0.60, 0.18, 0.92, 0.38), "lower left": (0.18, 0.18, 0.50, 0.38),
    "center right": (0.60, 0.42, 0.92, 0.62), "center left": (0.18, 0.42, 0.50, 0.62),
    "upper center": (0.36, 0.70, 0.68, 0.90), "lower center": (0.36, 0.18, 0.68, 0.38),
    "center": (0.36, 0.42, 0.68, 0.62),
}


def legend(pad, entries, loc: str | None, frame_on: bool, ctx: dict, text_scale: float = 1.0):
    """A TLegend with (object, label, option) entries; "best" picks upper right."""
    pad.cd()
    x0, y0, x1, y1 = LEGEND_BOXES.get(loc or "upper right", LEGEND_BOXES["upper right"])
    n = len(entries)
    canvas = pad.GetCanvas()
    size = pad_text_size(pad, ctx, 0.9 * text_scale)
    side = min(pad.GetAbsWNDC() * canvas.GetWw(), pad.GetAbsHNDC() * canvas.GetWh())
    row = 1.5 * size * side / (pad.GetAbsHNDC() * canvas.GetWh())     # one entry, in pad NDC
    h = min(y1 - y0, n * row + 0.02)
    if y0 < 0.4:            # lower boxes grow up, the others down from the top
        y1 = y0 + h
    else:
        y0 = y1 - h
    leg = ctx["keep"](ROOT.TLegend(x0, y0, x1, y1), store=False)
    leg.SetBorderSize(1 if frame_on else 0)
    leg.SetFillStyle(1001 if frame_on else 0)
    leg.SetTextFont(ctx["font"])
    leg.SetTextSize(size)
    for obj, label, opt in entries:
        leg.AddEntry(obj, tlatex(label), opt)
    leg.Draw()
    return leg


@register
class RootStyle(FigureStyle):
    name = "root"
    extra_files = {"svg": "svg", "root": "root"}

    def render(self, spec: PlotSpec, data: dict, rng: np.random.Generator,
               out_stem: Path, dpi: int) -> dict:
        _load_drawers()
        if spec.kind not in DRAWERS:
            raise NotImplementedError(f"root style: kind {spec.kind!r} not implemented yet")

        palette = str(rng.choice(list(PALETTES)))
        font_name = str(rng.choice(list(FONTS)))
        font_pt = float(rng.choice([8, 9, 10, 11]))
        grid = bool(rng.random() < 0.3)
        ticks_all_sides = bool(rng.random() < 0.6)
        choices = {"palette": palette, "font": font_name, "font_size": font_pt, "grid": grid,
                   "ticks_all_sides": ticks_all_sides}
        font = FONTS[font_name]
        w, h = (int(round(v * dpi)) for v in spec.figsize)
        # ROOT text sizes are fractions of the pad's smaller side: font_pt points on the page
        text_size = font_pt * dpi / 72 / min(w, h)
        self._style(font, text_size, grid, ticks_all_sides)

        stored: list = []
        alive: list = []

        def keep(obj, store: bool = True):
            alive.append(obj)
            if store:
                stored.append(obj)
            return obj

        colors = [ROOT.TColor.GetColor(c) for c in PALETTES[palette]]
        ctx = {"colors": colors, "choices": choices, "keep": keep, "font": font,
               "text_size": text_size, "font_pt": font_pt, "dpi": dpi}
        name = out_stem.name
        canvas = ROOT.TCanvas(f"c_{name}", "", w, h)
        canvas.SetCanvasSize(w, h)
        canvas.SetLeftMargin(0.15)
        canvas.SetBottomMargin(0.15)
        canvas.SetRightMargin(0.05)
        canvas.SetTopMargin(0.06)
        try:
            if spec.kind in MANAGES_PADS:
                DRAWERS[spec.kind](canvas, spec, data, rng, ctx)
            else:
                canvas.cd()
                if grid:
                    canvas.SetGrid()
                leg = DRAWERS[spec.kind](canvas, spec, data, rng, ctx)
                if leg is not None:
                    legend(canvas, leg["entries"], leg.get("loc"), leg.get("frame", False), ctx)
                canvas.RedrawAxis()
            canvas.Modified()
            canvas.Update()
            self._save(canvas, out_stem, spec.figsize, stored)
        finally:
            canvas.Close()
        return choices

    @staticmethod
    def _style(font: int, text_size: float, grid: bool, ticks_all_sides: bool) -> None:
        s = ROOT.gStyle
        s.SetOptStat(0)
        s.SetOptTitle(0)
        s.SetCanvasColor(0)
        s.SetPadColor(0)
        s.SetFrameFillColor(0)
        s.SetCanvasBorderMode(0)
        s.SetPadBorderMode(0)
        s.SetFrameBorderMode(0)
        s.SetLegendBorderSize(0)
        s.SetPadTickX(1 if ticks_all_sides else 0)
        s.SetPadTickY(1 if ticks_all_sides else 0)
        s.SetPadGridX(grid)
        s.SetPadGridY(grid)
        s.SetPalette(ROOT.kBird)
        s.SetNumberContours(255)
        s.SetPaintTextFormat("g")
        s.SetEndErrorSize(0)
        s.SetErrorX(0.5)
        for ax in ("X", "Y", "Z"):
            s.SetLabelFont(font, ax)
            s.SetTitleFont(font, ax)
            s.SetLabelSize(text_size * 0.85, ax)
            s.SetTitleSize(text_size, ax)
        s.SetTitleOffset(1.1, "X")
        s.SetTitleOffset(1.35, "Y")
        s.SetTextFont(font)
        s.SetTextSize(text_size)
        s.SetLegendFont(font)

    @staticmethod
    def _save(canvas, out_stem: Path, figsize, stored: list) -> None:
        out_dir, name = out_stem.parent, out_stem.name
        # the printed page has the figure's size (ROOT otherwise uses its 20 x 26 cm paper)
        ROOT.gStyle.SetPaperSize(figsize[0] * 2.54, figsize[1] * 2.54)
        with _chdir(out_dir):      # ROOT writes the given file name into the PDF and SVG
            canvas.Print(f"{name}.pdf", "pdf Portrait")
            canvas.Print(f"{name}.svg", "svg")
            canvas.Print(f"{name}.png", "png")
            f = ROOT.TFile.Open(f"{name}.root?reproducible={name}", "RECREATE")
            try:
                canvas.Write("canvas")
                for obj in stored:
                    obj.Write()
            finally:
                f.Close()
        fix_pdf(out_dir / f"{name}.pdf")
        fix_svg(out_dir / f"{name}.svg")


@contextlib.contextmanager
def _chdir(path: Path):
    old = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(old)


_FIXED_DATE = b"D:20000101000000+00'00'"


def fix_pdf(path: Path) -> None:
    """Make a ROOT PDF reproducible and give it the canvas as its page.

    Fixed CreationDate/ModDate, MediaBox = ROOT's CropBox (the canvas), and a rebuilt xref
    table (the object offsets move when the MediaBox text changes length).
    """
    pdf = path.read_bytes()
    pdf = re.sub(rb"\(D:\d{14}[^)]*\)", b"(" + _FIXED_DATE + b")", pdf)
    crop = re.search(rb"/CropBox (\[[^\]]*\])", pdf)
    if crop:
        pdf = re.sub(rb"/MediaBox \[[^\]]*\]", b"/MediaBox " + crop.group(1), pdf)
    path.write_bytes(_rebuild_xref(pdf))


def _rebuild_xref(pdf: bytes) -> bytes:
    body = pdf[:pdf.rindex(b"\nxref\n") + 1]
    trailer = pdf[pdf.index(b"trailer", len(body)):pdf.rindex(b"startxref")]
    offsets = {int(m.group(1)): m.start(1) for m in re.finditer(rb"(?m)^(\d+) 0 obj\b", body)}
    size = max(offsets) + 1
    rows = [b"0000000000 65535 f \n"]
    rows += [(b"%010d 00000 n \n" % offsets[i]) if i in offsets else b"0000000000 00000 f \n"
             for i in range(1, size)]
    trailer = re.sub(rb"/Size \d+", b"/Size %d" % size, trailer)
    return (body + b"xref\n0 %d\n" % size + b"".join(rows) + trailer
            + b"startxref\n%d\n%%%%EOF\n" % len(body))


def fix_svg(path: Path) -> None:
    svg = path.read_text()
    svg = re.sub(r"CreationDate: [^<\n]*", "CreationDate: 2000-01-01", svg)
    path.write_text(svg)


def pdf_page_size(path: Path) -> tuple[float, float]:
    """Width and height of the first page's MediaBox (used by the tests)."""
    box = re.search(rb"/MediaBox \[([^\]]*)\]", path.read_bytes()).group(1).split()
    x0, y0, x1, y1 = (float(v) for v in box)
    return x1 - x0, y1 - y0


def page_stream(path: Path) -> bytes:
    """The decompressed content stream of the first page (used by the tests)."""
    pdf = path.read_bytes()
    n = re.search(rb"/Contents (\d+) 0 R", pdf).group(1)
    m = re.search(rb"(?m)^" + n + rb" 0 obj\b[\s\S]*?stream\r?\n", pdf)
    raw = pdf[m.end():pdf.index(b"endstream", m.end())]
    return zlib.decompress(raw.rstrip(b"\r\n"))

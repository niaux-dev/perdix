"""PAW style: figures drawn by real PAW (CERNLIB's Physics Analysis Workstation).

Each figure is a KUMAC macro, written the way a PAW user would type it (HISTOGRAM/CREATE,
HISTOGRAM/PLOT, NULL + GRAPH, HPLOT/ERRORS, ATITLE, ...), run by PAW in batch mode
(see `runner`). PAW writes Encapsulated PostScript through HIGZ (metafile type -113);
Ghostscript turns it into the PDF and PNG. The macro (with the data inline) is kept next to
the figure, like the .root file of the `root` style, so the figure can be re-made in PAW.

What makes PAW figures look like PAW, and what the style varies:
- text in HIGZ software fonts, drawn as stroked lines (no glyphs in the PostScript), or
  in PostScript fonts (SET *FON negative);
- units in round brackets (HIGZ's software font has no square brackets: '[' switches to
  Greek), subscripts with '?...!';
- mostly black and white, hatched fills, the statistics box, a picture box, a date stamp.

Common part here; one drawer per kind in perdix/plots/styles/paw/kinds/<kind>.py,
registered with `@drawer("<kind>")`. PAW stores vectors and histograms in single
precision, so drawn numbers are the truth rounded to float32.
"""

from __future__ import annotations

import importlib
import pkgutil
import re
import shutil
import tempfile
import unicodedata
from pathlib import Path
from typing import Callable

import numpy as np

from perdix.plots.spec import AxisSpec, PlotSpec
from perdix.plots.styles.base import FigureStyle, register
from perdix.plots.styles.paw.runner import runner, work_root

CM_PER_INCH = 2.54
# HIGZ colour indices: 1 black, 2 red, 3 green, 4 blue, 5 yellow, 6 magenta, 7 cyan
COLOURS = [2, 4, 3, 6, 7]
COLOUR_HEX = {1: "#000000", 2: "#ff0000", 3: "#00ff00", 4: "#0000ff", 6: "#ff00ff", 7: "#00ffff"}
LINE_TYPES = [1, 2, 3, 4]               # solid, dashed, dotted, dash-dotted
MARKERS = [20, 21, 22, 23, 29]          # filled circle, square, triangle up, down, star
OPEN_MARKERS = [24, 25, 26, 27, 30]
HATCHES = [245, 354, 144, 305]          # HTYP codes: spacing + angles
MARKER_UNIT_CM = 0.09                   # marker size at IGSET MSCF 1
# text fonts: 0 = HIGZ software font (stroked); negative = PostScript fonts (font*10)
FONTS = {"software": 0, "helvetica": -40, "times": -130, "helvetica-bold": -60}

# drawer(m, spec, data, rng, ctx) -> legend entries [(sample, label)] or None.
# A sample is {"line": {"ci", "lt", "lw"}} | {"marker": {"ci", "mt"}} | {"fill": {...}},
# combined as needed. ctx: "choices", "colour" (bool), "frame" (cm box), "font_cm".
Drawer = Callable[..., "list | None"]
DRAWERS: dict[str, Drawer] = {}


def drawer(kind: str):
    def deco(fn: Drawer) -> Drawer:
        DRAWERS[kind] = fn
        return fn
    return deco


def _load_drawers() -> None:
    from perdix.plots.styles.paw import kinds
    for mod in pkgutil.iter_modules(kinds.__path__):
        if not mod.name.startswith("_"):
            importlib.import_module(f"perdix.plots.styles.paw.kinds.{mod.name}")


# --- text --------------------------------------------------------------------------------

_GREEK = {"α": "a", "β": "b", "γ": "g", "δ": "d", "ε": "e", "η": "h", "θ": "q", "λ": "l",
          "μ": "m", "ν": "n", "π": "p", "ρ": "r", "σ": "s", "τ": "t", "φ": "f", "χ": "c",
          "ψ": "y", "ω": "w", "Δ": "D", "Σ": "S", "Φ": "F", "Ω": "W"}


def paw_text(text: str, software: bool) -> str:
    """A plain label as a PAW user would type it for HIGZ.

    '[GeV]' -> '(GeV)' ('[' and ']' switch HIGZ to Greek and special characters),
    'V_bias' -> 'V?bias!' (subscript), '<x>' -> 'mean x', '%' -> 'percent' in the software
    font (which has no '%'), Greek letters -> '[s!' etc., '±' -> '+-'.
    """
    t = text.strip()
    m = re.fullmatch(r"<(.*)>", t)
    if m:
        t = "mean " + m.group(1)
    t = t.replace("[", "(").replace("]", ")").replace("<", "").replace(">", "")
    t = t.replace("±", "+-")
    t = re.sub(r"_(\w+)", r"?\1!", t)
    if software:
        t = t.replace("%", "percent")
    for g, latin in _GREEK.items():
        t = t.replace(g, f"[{latin}!")
    t = "".join(c for c in unicodedata.normalize("NFKD", t) if c.isascii())
    # characters HIGZ treats as control characters or does not have
    t = re.sub(r"[#\"&~\\{}|$@;:]", "", t) if software else re.sub(r"[#\"&\\~]", "", t)
    return t.replace("'", "''")


def fmt(v: float) -> str:
    """A number for KUMAC: shortest repr of the float32 value PAW will store."""
    v = float(np.float32(v))
    if v == 0:
        return "0"
    s = np.format_float_positional(np.float32(v), unique=True, trim="-") if 1e-4 <= abs(v) < 1e7 \
        else np.format_float_scientific(np.float32(v), unique=True, trim="-").replace("e+", "e")
    return s


class Macro:
    """A KUMAC macro under construction."""

    def __init__(self) -> None:
        self.lines: list[str] = []
        self._n = 0

    def __call__(self, *lines: str) -> None:
        self.lines.extend(lines)

    def vector(self, values, prefix: str = "v") -> str:
        """Create a vector with `values` (inline, 8 per line); returns its name."""
        self._n += 1
        name = f"{prefix}{self._n}"
        vals = [fmt(v) for v in np.asarray(values, dtype=float).ravel()]
        self(f"vector/create {name}({len(vals)}) r")
        for i in range(0, len(vals), 8):
            chunk = vals[i:i + 8]
            self(f"vector/input {name}({i + 1}:{i + len(chunk)}) {' '.join(chunk)}")
        return name

    def text(self, name: str = "figure") -> str:
        return "\n".join([f"macro {name}", *(" " + ln for ln in self.lines), "return", ""])


def label_chars(axis: AxisSpec | None) -> int:
    """Rough length of the longest tick label PAW writes on this axis."""
    if axis is None:
        return 3
    if axis.scale == "log":
        return 4
    lo, hi = axis.lim
    big = max(abs(lo), abs(hi))
    n = len(str(int(round(big)))) if big >= 1 else 1
    span = abs(hi - lo)
    if span < 50:                                 # decimals: 2.5, 0.25, 0.001 ...
        n += 2 + (max(0, int(-np.floor(np.log10(span)))) if span > 0 else 0)
    return n + (1 if lo < 0 else 0)


def set_scales(m: Macro, x: AxisSpec | None, y: AxisSpec | None) -> None:
    m(f"opt {'logx' if x is not None and x.scale == 'log' else 'linx'}",
      f"opt {'logy' if y is not None and y.scale == 'log' else 'liny'}")


def null_frame(m: Macro, x: AxisSpec, y: AxisSpec) -> None:
    """Empty axes from the specs (HPLOT/NULL), as for GRAPH and HPLOT/ERRORS."""
    set_scales(m, x, y)
    m(f"null {fmt(x.lim[0])} {fmt(x.lim[1])} {fmt(y.lim[0])} {fmt(y.lim[1])}")


def axis_titles(m: Macro, ctx: dict, x: str | None, y: str | None) -> None:
    sw = ctx["software"]
    xt = paw_text(x, sw) if x else " "
    yt = paw_text(y, sw) if y else " "
    ctx["choices"]["labels_drawn"] = {"x": xt.replace("''", "'"), "y": yt.replace("''", "'")}
    m(f"atitle '{xt}' '{yt}'")


def colour_or_black(ctx: dict, i: int) -> int:
    return COLOURS[i % len(COLOURS)] if ctx["colour"] else 1


# --- legend ------------------------------------------------------------------------------

def legend(m: Macro, entries: list, loc: str | None, ctx: dict, framed: bool) -> None:
    """Hand-drawn key in picture coordinates (SELNT 1, cm), as PAW users made them:
    a sample (line, marker or filled box) and ITX text per entry."""
    x0, y0, x1, y1 = ctx["frame"]
    h = ctx["font_cm"]
    row = 1.6 * h
    sample_w = 2.2 * h
    longest = max(len(paw_text(lbl, ctx["software"])) for _, lbl in entries)
    width = sample_w + 0.6 * h + ctx["char_w"] / ctx["font_cm"] * h * longest + 0.5 * h
    height = row * len(entries) + 0.4 * h
    loc = loc or "upper right"
    if loc == "best":
        loc = "upper right"
    pad = 0.4
    left = x0 + pad if "left" in loc else (x1 - pad - width if "right" in loc else (x0 + x1 - width) / 2)
    top = y1 - pad if "upper" in loc else (y0 + pad + height if "lower" in loc else (y0 + y1 + height) / 2)
    m("selnt 1", f"igset chhe {fmt(h)}", "igset txal 13", "igset txci 1")
    if framed:
        m("igset plci 1", "igset ltyp 1", "igset lwid 1",
          f"box {fmt(left)} {fmt(left + width)} {fmt(top - height)} {fmt(top)}")
    for i, (sample, label) in enumerate(entries):
        yc = top - 0.2 * h - row * (i + 0.5)
        xs0, xs1 = left + 0.3 * h, left + 0.3 * h + sample_w
        if "fill" in sample:
            f = sample["fill"]
            bx = m.vector([xs0, xs1, xs1, xs0, xs0], "k")
            by = m.vector([yc - 0.35 * h, yc - 0.35 * h, yc + 0.35 * h, yc + 0.35 * h, yc - 0.35 * h], "k")
            m(f"igset faci {f.get('ci', 1)}", f"igset fais {f['fais']}", f"igset fasi {f.get('fasi', 0)}",
              f"fa 5 {bx} {by}", "igset fais 0", "igset plci 1", f"pl 5 {bx} {by}")
        if "line" in sample:
            ln = sample["line"]
            m(f"igset plci {ln.get('ci', 1)}", f"igset ltyp {ln.get('lt', 1)}",
              f"igset lwid {ln.get('lw', 1)}",
              f"dline {fmt(xs0)} {fmt(xs1)} {fmt(yc)} {fmt(yc)}", "igset ltyp 1", "igset lwid 1")
        if "marker" in sample:
            mk = sample["marker"]
            px = m.vector([(xs0 + xs1) / 2], "k")
            py = m.vector([yc], "k")
            m(f"igset pmci {mk.get('ci', 1)}", f"igset mtyp {mk['mt']}",
              f"igset mscf {fmt(mk.get('size_cm', 0.2) / MARKER_UNIT_CM)}", f"pm 1 {px} {py}")
        m(f"itx {fmt(xs1 + 0.6 * h)} {fmt(yc)} '{paw_text(label, ctx['software'])}'")


# --- the style ---------------------------------------------------------------------------

@register
class PawStyle(FigureStyle):
    name = "paw"
    extra_files = {"eps": "eps", "kumac": "kumac"}

    def render(self, spec: PlotSpec, data: dict, rng: np.random.Generator,
               out_stem: Path, dpi: int) -> dict:
        _load_drawers()
        if spec.kind not in DRAWERS:
            raise NotImplementedError(f"paw style: kind {spec.kind!r} not implemented yet")

        font_name = "software" if rng.random() < 0.75 else str(rng.choice(list(FONTS)[1:]))
        font_pt = float(rng.choice([8, 9, 10, 11]))
        colour = bool(rng.random() < 0.4)
        grid = bool(rng.random() < 0.2)
        picture_box = bool(rng.random() < 0.25)
        date_stamp = bool(rng.random() < 0.15)
        legend_frame = bool(rng.random() < 0.5)
        choices = {"font": font_name, "font_size": font_pt, "colour": colour, "grid": grid,
                   "picture_box": picture_box, "date_stamp": date_stamp}

        w_cm, h_cm = (v * CM_PER_INCH for v in spec.figsize)
        font_cm = font_pt * CM_PER_INCH / 72
        software = font_name == "software"
        char_w = (0.8 if software else 0.6) * font_cm          # average character width
        vsiz, asiz = 0.85 * font_cm, font_cm
        # distances in PAW's terms: XVAL / XLAB = y axis to its values / its title,
        # YVAL / YLAB = x axis to its values / its title
        xval, yval = 0.25 + 0.3 * vsiz, 0.25 + 0.3 * vsiz
        xlab = xval + label_chars(spec.y) * 0.85 * char_w + 0.25 + 0.6 * asiz
        ylab = yval + vsiz + 0.3 + 0.8 * asiz
        left = xlab + 0.6 * asiz + 0.3
        bottom = ylab + 0.6 * asiz + 0.35
        right, top = 0.5, (1.6 if spec.title else 0.55) * font_cm / 0.32
        ctx = {"choices": choices, "colour": colour, "software": software, "char_w": char_w,
               "font_cm": font_cm, "frame": (left, bottom, w_cm - right, h_cm - top),
               "ylab": ylab, "asiz": asiz}

        m = Macro()
        m("fortran/file 66 figure.eps", "graphics/metafile 66 -113",
          f"set xsiz {fmt(w_cm)}", f"set ysiz {fmt(h_cm)}",
          f"set xmgl {fmt(left)}", f"set xmgr {fmt(right)}",
          f"set ymgl {fmt(bottom)}", f"set ymgu {fmt(top)}",
          f"set *fon {FONTS[font_name]}", f"igset txfp {FONTS[font_name] or 2}",
          f"set vsiz {fmt(vsiz)}", f"set asiz {fmt(asiz)}", f"set gsiz {fmt(1.1 * font_cm)}",
          f"set xval {fmt(xval)}", f"set yval {fmt(yval)}",
          f"set xlab {fmt(xlab)}", f"set ylab {fmt(ylab)}",
          # fewer primary divisions where long labels would run into each other
          f"set ndvx {505 if label_chars(spec.x) * char_w * 11 > w_cm - left - right else 510}",
          "opt box" if picture_box else "opt nbox", "opt grid" if grid else "opt ngri",
          "opt nsta", "opt utit")
        if spec.title:
            m(f"title_gl '{paw_text(spec.title, ctx['software'])}'")
        entries = DRAWERS[spec.kind](m, spec, data, rng, ctx)
        if entries:
            legend(m, entries, ctx.get("legend_loc", spec.legend_loc), ctx, legend_frame)
            choices["legend_frame"] = legend_frame
        if date_stamp:
            # PAW's OPT DATE writes today's date; a fixed, seed-chosen date keeps output reproducible
            y, mo, d = int(rng.integers(1989, 2006)), int(rng.integers(1, 13)), int(rng.integers(1, 29))
            hh, mm = int(rng.integers(8, 20)), int(rng.integers(0, 60))
            stamp = f"{y}/{mo:02d}/{d:02d}   {hh:02d}.{mm:02d}"
            choices["date"] = stamp
            m("selnt 1", f"igset chhe {fmt(0.8 * font_cm)}", "igset txal 31", "igset txci 1",
              f"itx {fmt(w_cm - 0.3)} {fmt(h_cm - 0.25 - 0.8 * font_cm)} '{stamp}'")
        m("close 66")
        self._run(m, out_stem, dpi, spec.kind)
        return choices

    @staticmethod
    def _run(m: Macro, out_stem: Path, dpi: int, kind: str) -> None:
        run = runner()
        with tempfile.TemporaryDirectory(dir=work_root(), prefix="fig-") as tmp:
            tmp = Path(tmp)
            macro = m.text(f"perdix_{kind}")
            (tmp / "figure.kumac").write_text(macro)
            run.run_macro(tmp / "figure.kumac")
            eps = tmp / "figure.eps"
            if not eps.exists() or eps.stat().st_size == 0:
                raise RuntimeError("PAW wrote no PostScript")
            fix_eps(eps, out_stem.name)
            run.ghostscript(["-sDEVICE=pdfwrite", "-dEPSCrop", "-dOmitInfoDate", "-dOmitXMP",
                             "-dOmitID", "-o", "figure.pdf", "figure.eps"], tmp)
            run.ghostscript(["-sDEVICE=png16m", f"-r{dpi}", "-dEPSCrop", "-dTextAlphaBits=4",
                             "-dGraphicsAlphaBits=4", "-o", "figure.png", "figure.eps"], tmp)
            for ext in ("eps", "pdf", "png"):
                shutil.copyfile(tmp / f"figure.{ext}", out_stem.with_suffix(f".{ext}"))
            out_stem.with_suffix(".kumac").write_text(
                macro.replace("figure.eps", f"{out_stem.name}.eps"))


def fix_eps(path: Path, name: str) -> None:
    """Fixed creation date and title (HIGZ writes the time and the file name)."""
    s = path.read_bytes()
    s = re.sub(rb"%%CreationDate:[^\n]*", b"%%CreationDate: 2000/01/01   00.00", s)
    s = re.sub(rb"%%Title:[^\n]*", b"%%Title: " + name.encode() + b".eps", s)
    path.write_bytes(s)


def pdf_page_size(path: Path) -> tuple[float, float]:
    """Width and height of the first page's MediaBox (used by the tests)."""
    box = re.search(rb"/MediaBox\s*\[([^\]]*)\]", path.read_bytes()).group(1).split()
    x0, y0, x1, y1 = (float(v) for v in box)
    return x1 - x0, y1 - y0

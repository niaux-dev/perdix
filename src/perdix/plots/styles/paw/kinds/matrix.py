"""PAW drawer for `matrix`: a NULL frame 0..n on both axes with the names as alphanumeric
axis labels (LABELS + SET NDVX/NDVY n.k), one filled BOX per cell coloured from a palette
defined with COLOR_TABLE (greys in black and white), and the value printed in every cell
(ITX, white on dark cells). Row 0 is at the top, as the matrix is printed. Cells are square:
the frame is narrowed to a square. Names too long for a cell are written turned by 90
degrees (ITX with TANG) under the x axis instead of as axis labels.
"""

from __future__ import annotations

import numpy as np

from perdix.plots.styles.paw import axis_titles, drawer, fmt, paw_text

STEPS = 10
# light -> full colour for each colour map of the spec (one hue, like a PAW user's ramp)
HUES = {"Blues": (0.1, 0.3, 0.75), "Greens": (0.1, 0.5, 0.15), "viridis": (0.25, 0.1, 0.45),
        "YlGnBu": (0.1, 0.2, 0.55)}


def _margins(spec, data, software, rng):
    return {"y_chars": max(len(paw_text(lab, software)) for lab in data["labels"])}


def _ramp(cmap: str, colour: bool, diverging: bool, f: float) -> tuple[float, float, float]:
    """Colour at f in [0, 1] (0 = vrange low)."""
    if not colour:
        g = 1 - 0.75 * (abs(2 * f - 1) if diverging else f)
        return g, g, g
    if diverging:                       # blue - white - red
        t = 2 * f - 1
        return (1.0, 1 - t, 1 - t) if t >= 0 else (1 + t, 1 + t, 1.0)
    r, g, b = HUES.get(cmap, (0.1, 0.3, 0.75))
    return 1 - f * (1 - r), 1 - f * (1 - g), 1 - f * (1 - b)


@drawer("matrix", margins=_margins)
def draw_matrix(m, spec, data, rng, ctx):
    vals = np.asarray(data["values"], dtype=float)
    labels, dec = list(data["labels"]), int(data["decimals"])
    n = len(labels)
    lo, hi = spec.extra["vrange"]
    diverging = spec.extra["matrix_type"] == "correlation"
    colour, sw = ctx["colour"], ctx["software"]
    ch = ctx["choices"]
    ch.update({"palette": ("blue-white-red" if diverging else spec.extra["cmap"]) if colour else "greys",
               "colorbar": False, "drawn_as": "fill areas"})
    names = [paw_text(lab, sw) for lab in labels]
    longest = max(len(t) for t in names) * ctx["char_w"] * 0.85
    left, right, bottom, top = ctx["margins"]
    w_cm, h_cm = ctx["page"]
    side = min(w_cm - left - right, h_cm - bottom - top)
    rotate = longest > 0.9 * side / n
    if rotate:                          # room for the turned names under the frame
        bottom += longest + 0.3 - ctx["vsiz"]
        side = min(w_cm - left - right, h_cm - bottom - top)
    ch["rotate_xlabels"] = rotate
    # square cells: narrow the frame
    right = w_cm - left - side
    top = h_cm - bottom - side
    m(f"set xmgr {fmt(right)}", f"set ymgu {fmt(top)}", f"set ymgl {fmt(bottom)}")
    x0, y0 = left, bottom
    ctx["frame"] = (x0, y0, x0 + side, y0 + side)
    cell = side / n
    xnames = ["' '"] * n if rotate else [f"'{t}'" for t in names]
    m(f"labels 1 {n} " + " ".join(xnames), f"labels 2 {n} " + " ".join(f"'{t}'" for t in names[::-1]),
      f"set ndvx {n}.1", f"set ndvy {n}.2", "opt linx", "opt liny", f"null 0 {n} 0 {n}")
    # palette: STEPS colours, value -> nearest step
    for k in range(STEPS):
        r, g, b = _ramp(spec.extra["cmap"], colour, diverging, k / (STEPS - 1))
        m(f"color_table {60 + k} {fmt(r)} {fmt(g)} {fmt(b)}")
    m("igset fais 1")
    dark = np.zeros((n, n), dtype=bool)
    for i in range(n):
        for j in range(n):
            f = (min(max(vals[i, j], lo), hi) - lo) / (hi - lo)
            k = int(round(f * (STEPS - 1)))
            r, g, b = _ramp(spec.extra["cmap"], colour, diverging, k / (STEPS - 1))
            dark[i, j] = 0.299 * r + 0.587 * g + 0.114 * b < 0.5
            m(f"igset faci {60 + k}", f"box {j} {j + 1} {n - i - 1} {n - i}")
    m("igset fais 0", "igset plci 1", f"box 0 {n} 0 {n}")
    # values, in cm on the picture
    h = min(0.9 * ctx["font_cm"], 0.3 * cell)
    m("selnt 1", f"igset chhe {fmt(h)}", "igset txal 23")
    for i in range(n):
        for j in range(n):
            m(f"igset txci {0 if dark[i, j] else 1}",
              f"itx {fmt(x0 + (j + 0.5) * cell)} {fmt(y0 + side - (i + 0.5) * cell)} '{vals[i, j]:.{dec}f}'")
    m("igset txci 1")
    if rotate:
        m(f"igset chhe {fmt(ctx['vsiz'])}", "igset tang 90", "igset txal 32")
        for j, t in enumerate(names):
            m(f"itx {fmt(x0 + (j + 0.5) * cell)} {fmt(y0 - 0.25)} '{t}'")
        m("igset tang 0")
    m("set ndvx 510", "set ndvy 510")
    # the x title goes below the turned names
    if rotate:
        m(f"set ylab {fmt(longest + 0.5 + 0.3 * ctx['asiz'])}")
    row, col = spec.extra["row_label"], spec.extra["col_label"]
    axis_titles(m, ctx, col, row)
    return None

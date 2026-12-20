"""PAW drawer for `contour`: -2 Delta lnL contours as a fit program (MINUIT's MNCONT) hands
them to PAW: as point lists drawn into a NULL frame, lines with PL (line types in black and
white) or nested filled regions with FA (outermost first; hatched, grey or shades of one
colour), plus the best-fit point (PM). The lines are found on the grid by contourpy, linear
between grid points in the drawn coordinates (log10 on a log axis), like the other styles.
PAW's own CONTOUR command draws histograms only and ignores the level list in places, so it
is not used.
"""

from __future__ import annotations

import contourpy
import numpy as np

from perdix.plots.styles.paw import (COLOUR_HEX, HATCHES, LINE_TYPES, MARKER_UNIT_CM, axis_titles, drawer, fmt,
                                     null_frame, world)

BEST_FIT_MARKERS = [29, 20, 5, 2]        # star, filled circle, x, plus
SHADES = {2: (1.0, 0.0, 0.0), 4: (0.0, 0.0, 1.0), 3: (0.0, 0.6, 0.0)}


def _closed(poly: np.ndarray) -> np.ndarray:
    return poly if np.allclose(poly[0], poly[-1]) else np.vstack([poly, poly[:1]])


@drawer("contour")
def draw_contour(m, spec, data, rng, ctx):
    filled = bool(spec.extra["filled"])
    colour = ctx["colour"]
    ci = int(rng.choice([2, 4, 3])) if colour else 1
    marker = int(rng.choice(BEST_FIT_MARKERS))
    lw = int(rng.choice([1, 2]))
    fill_kind = "shades" if colour else ("hatch" if rng.random() < 0.5 else "grey")
    ch = ctx["choices"]
    ch.update({"color": COLOUR_HEX[ci], "best_fit_marker": marker, "filled": filled, "line_width": lw,
               "drawn_as": "fill areas" if filled else "polylines"})
    if filled:
        ch["fills"] = fill_kind
    levels, names = list(data["levels"]), list(data["level_names"])
    wx, wy = world(data["x"], spec.x), world(data["y"], spec.y)
    z = np.asarray(data["z"], dtype=float)                     # z[ix][iy]
    gen = contourpy.contour_generator(wx, wy, z.T, name="serial", line_type="Separate",
                                      fill_type="OuterOffset")
    null_frame(m, spec.x, spec.y)
    nlev = len(levels)
    entries = []
    if filled:
        for k in range(nlev - 1, -1, -1):                     # outermost (largest level) first
            depth = nlev - 1 - k                               # 0 outermost
            if fill_kind == "shades":
                r, g, b = SHADES[ci]
                t = 0.25 + 0.5 * depth / max(1, nlev - 1)      # inner regions more saturated
                fci = 50 + depth
                m(f"color_table {fci} {fmt(1 - t * (1 - r))} {fmt(1 - t * (1 - g))} {fmt(1 - t * (1 - b))}")
                style = ("igset fais 1", f"igset faci {fci}")
                sample = {"fill": {"ci": fci, "fais": 1}}
            elif fill_kind == "grey":
                gv = 0.85 - 0.5 * depth / max(1, nlev - 1)
                fci = 50 + depth
                m(f"color_table {fci} {fmt(gv)} {fmt(gv)} {fmt(gv)}")
                style = ("igset fais 1", f"igset faci {fci}")
                sample = {"fill": {"ci": fci, "fais": 1}}
            else:
                h = HATCHES[depth % len(HATCHES)]
                style = ("igset fais 3", f"igset fasi {h}", "igset faci 1")
                sample = {"fill": {"ci": 1, "fais": 3, "fasi": h}}
            polys, offsets = gen.filled(-1.0, levels[k])
            for poly, off in zip(polys, offsets):
                p = _closed(poly[off[0]:off[1]])          # the outer ring (no holes in -2 Delta lnL)
                px, py = m.vector(p[:, 0], "cx"), m.vector(p[:, 1], "cy")
                if fill_kind == "hatch":           # hatching is not opaque: clear the inside first
                    m("igset fais 1", "igset faci 0", f"fa {len(p)} {px} {py}")
                m(*style, f"fa {len(p)} {px} {py}")
                m(f"igset plci {ci}", f"igset lwid {lw}", "igset ltyp 1", f"pline {len(p)} {px} {py}")
            entries.append((dict(sample, line={"ci": ci, "lw": lw}), names[k]))
        entries = entries[::-1]
        m("igset fais 0")
    else:
        for k in range(nlev):
            lt = LINE_TYPES[k % len(LINE_TYPES)]
            m(f"igset plci {ci}", f"igset lwid {lw}", f"igset ltyp {lt}")
            for line in gen.lines(levels[k]):
                px, py = m.vector(line[:, 0], "cx"), m.vector(line[:, 1], "cy")
                m(f"pline {len(line)} {px} {py}")
            entries.append(({"line": {"ci": ci, "lt": lt, "lw": lw}}, names[k]))
        ch["line_types"] = [LINE_TYPES[k % len(LINE_TYPES)] for k in range(nlev)]
    m("igset ltyp 1", "igset lwid 1", "igset plci 1")
    bx, by = data["best_fit"]
    px, py = m.vector(world([bx], spec.x), "bf"), m.vector(world([by], spec.y), "bf")
    size = 0.3
    m("igset pmci 1", f"igset mtyp {marker}", f"igset mscf {fmt(size / MARKER_UNIT_CM)}", f"pm 1 {px} {py}")
    entries.append(({"marker": {"ci": 1, "mt": marker, "size_cm": size}}, "best fit"))
    # the key goes into the corner away from the best fit (the contours are around it)
    ux = (world([bx], spec.x)[0] - wx[0]) / (wx[-1] - wx[0])
    uy = (world([by], spec.y)[0] - wy[0]) / (wy[-1] - wy[0])
    ctx["legend_loc"] = f"{'lower' if uy > 0.5 else 'upper'} {'left' if ux > 0.5 else 'right'}"
    ch["legend_loc"] = ctx["legend_loc"]
    axis_titles(m, ctx, spec.x.label, spec.y.label)
    return entries

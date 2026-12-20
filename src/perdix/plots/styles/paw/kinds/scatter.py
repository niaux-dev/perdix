"""PAW drawer for `scatter`: NULL frame, then GRAPH n x y 'P' per group."""

from __future__ import annotations

from perdix.plots.styles.paw import (COLOUR_HEX, MARKER_UNIT_CM, MARKERS, OPEN_MARKERS, axis_titles,
                                     colour_or_black, drawer, fmt, null_frame)

# small markers for big clouds, as PAW users drew them: dot, plus, star, x, open circle
SMALL = [1, 2, 3, 5, 24]


@drawer("scatter")
def draw_scatter(m, spec, data, rng, ctx):
    big = max(len(data[f"{s.name}:x"]) for s in spec.series) > 400
    style = "small" if big or rng.random() < 0.3 else ("open" if rng.random() < 0.4 else "filled")
    size = float(rng.choice([0.12, 0.16])) if style == "small" else float(rng.choice([0.16, 0.2, 0.25]))
    show_legend = len(spec.series) > 1 or bool(rng.random() < 0.6)
    ch = ctx["choices"]
    ch.update({"markers": style, "marker_size_cm": size, "legend": show_legend, "series": []})
    null_frame(m, spec.x, spec.y)
    entries = []
    for i, s in enumerate(spec.series):
        ci = colour_or_black(ctx, i)
        mt = {"small": SMALL, "open": OPEN_MARKERS, "filled": MARKERS}[style][i % 5]
        x = m.vector(data[f"{s.name}:x"], "x")
        y = m.vector(data[f"{s.name}:y"], "y")
        n = len(data[f"{s.name}:x"])
        m(f"igset pmci {ci}", f"igset mtyp {mt}", f"igset mscf {fmt(size / MARKER_UNIT_CM)}",
          f"graph {n} {x} {y} 'P'")
        entries.append(({"marker": {"ci": ci, "mt": mt, "size_cm": max(size, 0.2)}}, s.name))
        ch["series"].append({"name": s.name, "color": COLOUR_HEX[ci], "marker": mt})
    m("igset pmci 1")
    axis_titles(m, ctx, spec.x.label, spec.y.label)
    return entries if show_legend else None

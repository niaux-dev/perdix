"""PAW drawer for `line`: NULL frame, then GRAPH n x y 'L' (or 'LP') per series."""

from __future__ import annotations

from perdix.plots.styles.paw import (COLOUR_HEX, LINE_TYPES, MARKER_UNIT_CM, MARKERS, axis_titles, colour_or_black,
                                     drawer, fmt, null_frame)


@drawer("line")
def draw_line(m, spec, data, rng, ctx):
    with_markers = bool(rng.random() < 0.4)
    lw = int(rng.choice([1, 2, 3]))
    # black and white figures tell series apart by line type
    vary_linetype = (not ctx["colour"]) or bool(rng.random() < 0.3)
    show_legend = bool(rng.random() < 0.8) or len(spec.series) > 1
    ch = ctx["choices"]
    ch.update({"markers": with_markers, "line_width": lw, "vary_linetype": vary_linetype,
               "legend": show_legend, "series": []})
    null_frame(m, spec.x, spec.y)
    x = m.vector(data["x"], "x")
    entries = []
    for i, s in enumerate(spec.series):
        ci = colour_or_black(ctx, i)
        lt = LINE_TYPES[i % len(LINE_TYPES)] if vary_linetype else 1
        mt = MARKERS[i % len(MARKERS)]
        y = m.vector(data[s.name], "y")
        m(f"igset plci {ci}", f"igset ltyp {lt}", f"igset lwid {lw}")
        if with_markers:
            m(f"igset pmci {ci}", f"igset mtyp {mt}", f"igset mscf {fmt(0.2 / MARKER_UNIT_CM)}")
        m(f"graph {len(data['x'])} {x} {y} '{'LP' if with_markers else 'L'}'")
        sample = {"line": {"ci": ci, "lt": lt, "lw": lw}}
        if with_markers:
            sample["marker"] = {"ci": ci, "mt": mt, "size_cm": 0.2}
        entries.append((sample, s.name))
        ch["series"].append({"name": s.name, "color": COLOUR_HEX[ci], "line_type": lt,
                             **({"marker": mt} if with_markers else {})})
    m("igset ltyp 1", "igset lwid 1", "igset plci 1")
    axis_titles(m, ctx, spec.x.label, spec.y.label)
    return entries if show_legend else None

"""PAW drawer for `hist_stacked`: the components are booked, added up with HISTOGRAM/OPERATIONS/ADD
into cumulative histograms, and plotted tallest first, each lower one superimposed ('S').
Hatching is not opaque, so a hatched area is first filled white, as PAW users did."""

from __future__ import annotations

from perdix.plots.styles.paw import (axis_titles, book, drawer, fill_record, fill_sample, fill_styles,
                                     fmt, hist_fill, paw_text, set_scales)


@drawer("hist_stacked")
def draw_hist_stacked(m, spec, data, rng, ctx):
    reverse_legend = bool(rng.random() < 0.5)
    lw = int(rng.choice([1, 2]))
    ch = ctx["choices"]
    ch.update({"reverse_legend": reverse_legend, "line_width": lw, "components": []})
    comps = list(data["components"].items())
    styles = fill_styles(m, ctx, rng, len(comps))
    sw = ctx["software"]
    for i, (name, counts) in enumerate(comps):
        book(m, 101 + i, data["edges"], counts, paw_text(name, sw))
    m("histogram/copy 101 201")
    for i in range(1, len(comps)):
        m(f"histogram/operations/add {200 + i} {101 + i} {201 + i}")
    for k in range(len(comps)):     # every one: a superimposed ('S') histogram is drawn on its own scale
        m(f"histogram/set/minimum {201 + k} {fmt(spec.y.lim[0])}",
          f"histogram/set/maximum {201 + k} {fmt(spec.y.lim[1])}")
    set_scales(m, spec.x, spec.y)
    m(f"set hwid {lw}")
    for k in range(len(comps) - 1, -1, -1):
        hid, opt = 201 + k, "" if k == len(comps) - 1 else " S"
        if styles[k]["kind"] == "hatch" and opt:
            m("set htyp 0", "set hcol 1000", f"histogram/plot {hid}{opt}")
        hist_fill(m, styles[k])
        m(f"histogram/plot {hid}{opt}")
    m("set htyp 0", "set hcol 1", "set hwid 1")
    axis_titles(m, ctx, spec.x.label, spec.y.label)
    entries = []
    for (name, _), st in zip(comps, styles):
        entries.append((fill_sample(st), name))
        ch["components"].append({"name": name, **fill_record(st)})
    return entries[::-1] if reverse_legend else entries

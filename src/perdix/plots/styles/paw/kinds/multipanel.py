"""PAW drawer for `multipanel`: ZONE cols rows divides the picture, each panel a NULL frame
with its own y range and one GRAPH 'L' per series (same colour or line type per series in
every panel). With a shared x axis only the bottom row carries the x title. The panel
letters are ITX text in picture coordinates (SELNT 1, cm), in the corner of each zone's
frame: PAW puts the margins (SET XMGL ...) inside every zone, so the frames are known.
"""

from __future__ import annotations

from perdix.plots.spec import AxisSpec
from perdix.plots.styles.paw import (COLOUR_HEX, LINE_TYPES, MARKER_UNIT_CM, MARKERS, axis_titles,
                                     colour_or_black, drawer, fmt, label_chars, null_frame)


def _panel_axis(p: dict) -> AxisSpec:
    y = p["y"]
    return AxisSpec(y["quantity"], y["label"], y["scale"], list(y["lim"]))


def _margins(spec, data, software, rng):
    # right: half the last x label sticks out of a frame, and the next panel's y title follows
    return {"y_chars": max(label_chars(_panel_axis(p)) for p in spec.extra["panels"]),
            "right_chars": label_chars(spec.x) / 2 + 0.5, "right_extra": 0.0}


@drawer("multipanel", margins=_margins)
def draw_multipanel(m, spec, data, rng, ctx):
    rows, cols = spec.extra["layout"]
    sharex = bool(spec.extra["sharex"])
    with_markers = bool(rng.random() < 0.3)
    lw = int(rng.choice([1, 2]))
    vary_linetype = (not ctx["colour"]) or bool(rng.random() < 0.3)
    show_legend = bool(rng.random() < 0.8) or len(spec.series) > 1
    ch = ctx["choices"]
    ch.update({"markers": with_markers, "line_width": lw, "vary_linetype": vary_linetype,
               "legend": show_legend, "series": [], "zone": [cols, rows]})
    left, right, bottom, top = ctx["margins"]
    w_cm, h_cm = ctx["page"]
    zw, zh = w_cm / cols, h_cm / rows
    m(f"zone {cols} {rows}")
    x = m.vector(data["x"], "x")
    n = len(data["x"])
    frames, drawn = [], []
    styles = []
    for i, s in enumerate(spec.series):
        styles.append((colour_or_black(ctx, i), LINE_TYPES[i % len(LINE_TYPES)] if vary_linetype else 1,
                       MARKERS[i % len(MARKERS)]))
    for k, (pspec, pdata) in enumerate(zip(spec.extra["panels"], data["panels"])):
        r, c = divmod(k, cols)
        frames.append((c * zw + left, h_cm - (r + 1) * zh + bottom, (c + 1) * zw - right, h_cm - r * zh - top))
        yax = _panel_axis(pspec)
        null_frame(m, spec.x, yax)
        for s, (ci, lt, mt) in zip(spec.series, styles):
            y = m.vector(pdata["series"][s.name], "y")
            m(f"igset plci {ci}", f"igset ltyp {lt}", f"igset lwid {lw}")
            if with_markers:
                m(f"igset pmci {ci}", f"igset mtyp {mt}", f"igset mscf {fmt(0.15 / MARKER_UNIT_CM)}")
            m(f"graph {n} {x} {y} '{'LP' if with_markers else 'L'}'")
        m("igset ltyp 1", "igset lwid 1", "igset plci 1")
        bottom_row = r == rows - 1 or k + cols >= len(spec.extra["panels"])
        axis_titles(m, ctx, spec.x.label if (bottom_row or not sharex) else None, yax.label)
        drawn.append(ch.pop("labels_drawn"))
    ch["labels_drawn"] = drawn                 # per panel
    ch["panels"] = [p["label"] for p in spec.extra["panels"]]
    h = ctx["font_cm"]
    m("selnt 1", f"igset chhe {fmt(h)}", "igset txal 13", "igset txci 1")
    for (x0, y0, x1, y1), p in zip(frames, spec.extra["panels"]):
        m(f"itx {fmt(x0 + 0.25)} {fmt(y1 - 0.25)} '{p['label']}'")
    entries = []
    for s, (ci, lt, mt) in zip(spec.series, styles):
        sample = {"line": {"ci": ci, "lt": lt, "lw": lw}}
        if with_markers:
            sample["marker"] = {"ci": ci, "mt": mt, "size_cm": 0.15}
        entries.append((sample, s.name))
        ch["series"].append({"name": s.name, "color": COLOUR_HEX[ci], "line_type": lt,
                             **({"marker": mt} if with_markers else {})})
    # the key in the first panel, right side (the panel letter is on the left)
    ctx["frame"] = frames[0]
    ctx["legend_loc"] = "upper right" if spec.legend_loc in ("best", "upper right") else spec.legend_loc
    return entries if show_legend else None

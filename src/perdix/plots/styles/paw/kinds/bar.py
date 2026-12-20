"""PAW drawer for `bar`. Vertical: one histogram per group with a bin per category, drawn with
option 'B'; SET BARW / BARO place grouped bars side by side. Horizontal (HPLOT has no
horizontal bar option): a NULL frame and one fill area (FA) per bar, as PAW users drew them.
The category names are alphanumeric axis labels (LABELS + SET NDVX/NDVY n.1). Stacked bars
draw the cumulative sums tallest first, each over the previous one; hatching is not opaque,
so a hatched bar is first filled white."""

from __future__ import annotations

import numpy as np

from perdix.plots.styles.paw import (area_fill, axis_titles, drawer, fill_record, fill_sample, fill_styles,
                                     fmt, hist_fill, paw_text)


def _margins(spec, data, software, rng):
    if spec.extra.get("orientation") == "horizontal":      # category names on the y axis
        return {"y_chars": max(len(paw_text(str(c), software)) for c in data["categories"])}
    return {}


@drawer("bar", margins=_margins)
def draw_bar(m, spec, data, rng, ctx):
    value_labels = bool(rng.random() < 0.3)
    outline = bool(rng.random() < 0.5)
    ch = ctx["choices"]
    ch.update({"value_labels": value_labels, "groups": []})
    ex = spec.extra
    cats, groups = data["categories"], data["groups"]
    n, ng = len(cats), len(groups)
    horiz = ex["orientation"] == "horizontal"
    stacked = ex["mode"] == "stacked"
    vals = {g: np.asarray(v, dtype=float) for g, v in groups.items()}
    heights, base = {}, np.zeros(n)
    for g, v in vals.items():
        base = base + v if stacked else v
        heights[g] = base
    top = max(float(np.max(v)) for v in heights.values())
    log = bool(ex["log_scale"])
    lo, hi = (0.5 * min(float(np.min(v[v > 0])) for v in vals.values()), top * 3) if log else (0.0, top * 1.15)
    styles = fill_styles(m, ctx, rng, ng)
    sw = ctx["software"]
    m(f"labels 1 {n} " + " ".join(f"'{paw_text(str(c), sw)}'" for c in cats))
    width = 0.8 / ng if ex["mode"] == "grouped" else 0.7
    names = list(groups)
    order = list(range(ng - 1, -1, -1)) if stacked else list(range(ng))

    def offset(i: int) -> float:
        return 0.1 + i * width if ex["mode"] == "grouped" else 0.15

    if horiz:
        ch["drawn_as"] = "fill areas"
        m(f"set ndvy {n}.1", f"opt {'logx' if log else 'linx'}", "opt liny",
          f"null {fmt(lo)} {fmt(hi)} 0 {n}")
        v0 = np.log10(lo) if log else 0.0
        for k, i in enumerate(order):
            st = styles[i]
            for c in range(n):
                v1 = heights[names[i]][c]
                v1 = np.log10(v1) if log else v1
                y0, y1 = c + offset(i), c + offset(i) + width
                bx = m.vector([v0, v1, v1, v0, v0], "bx")
                by = m.vector([y0, y0, y1, y1, y0], "by")
                if st["kind"] == "hatch" and stacked and k > 0:
                    m("igset fais 1", "igset faci 0", f"fa 5 {bx} {by}")
                area_fill(m, st)
                m(f"fa 5 {bx} {by}")
                if outline or st["kind"] == "hatch":
                    m("igset plci 1", f"pline 5 {bx} {by}")
        m("igset fais 0")
    else:
        ch["drawn_as"] = "histogram B"
        m(f"set ndvx {n}.1", "opt linx", f"opt {'logy' if log else 'liny'}")
        for k, i in enumerate(order):
            hid = 10 + i
            m(f"histogram/create/1dhisto {hid} '{paw_text(names[i], sw)}' {n} 0 {n}")
            c = m.vector(heights[names[i]], "c")
            m(f"histogram/put_vect/contents {hid} {c}",
              f"histogram/set/minimum {hid} {fmt(lo)}", f"histogram/set/maximum {hid} {fmt(hi)}",
              f"set barw {fmt(width)}", f"set baro {fmt(offset(i))}")
            if styles[i]["kind"] == "hatch" and stacked and k > 0:
                m("set htyp 0", "set hcol 1000", f"histogram/plot {hid} B S")
            hist_fill(m, styles[i])
            m(f"histogram/plot {hid} B{'' if k == 0 else ' S'}")
        m("set htyp 0", "set hcol 1", "set barw 1", "set baro 0")
    ch["outline"] = outline
    if value_labels and not stacked:
        h = 0.7 * ctx["font_cm"]
        m(f"igset chhe {fmt(h)}", "igset txci 1", f"igset txal {12 if horiz else 21}")
        for i, g in enumerate(names):
            for k in range(n):
                v = vals[g][k]
                centre = k + offset(i) + width / 2
                pos = np.log10(v) if log else v
                xy = (pos, centre) if horiz else (centre, pos)
                m(f"itx {fmt(xy[0])} {fmt(xy[1])} '{v:g}'")
    cat_title = ex["category_name"].capitalize()
    if horiz:
        axis_titles(m, ctx, ex["value_label"], cat_title)
    else:
        axis_titles(m, ctx, cat_title, ex["value_label"])
    m("set ndvx 510", "set ndvy 510")
    entries = []
    for g, st in zip(names, styles):
        entries.append((fill_sample(st), g))
        ch["groups"].append({"name": g, **fill_record(st)})
    return entries if ng > 1 else None

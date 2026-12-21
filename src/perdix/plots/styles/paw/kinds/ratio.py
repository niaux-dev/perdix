"""PAW drawer for `ratio`: two frames on one picture. The top frame (prediction filled, data
superimposed with 'E S') is drawn with large bottom margins; then the margins are changed and
ZONE 1 1 1 S starts the ratio frame below without a new picture: NULL, a line at 1 and the
ratio points with HPLOT/ERRORS."""

from __future__ import annotations

import numpy as np

from perdix.plots.styles.paw import (MARKERS, axis_titles, book, drawer, fill_record, fill_sample,
                                     fill_styles, fmt, hist_fill, paw_text, set_scales)


@drawer("ratio")
def draw_ratio(m, spec, data, rng, ctx):
    mt = int(rng.choice(MARKERS[:2] + [24]))
    ksiz = float(rng.choice([0.14, 0.18, 0.22]))
    ch = ctx["choices"]
    ch.update({"data_marker": mt, "marker_size_cm": ksiz})
    ex = spec.extra
    sw = ctx["software"]
    (st,) = fill_styles(m, ctx, rng, 1)
    ch["prediction"] = fill_record(st)
    edges = np.asarray(data["edges"], dtype=float)
    left, bottom, right, top = ctx["frame"]
    hr = ex["height_ratios"]
    total = top - bottom
    gap = ctx["ylab"] + 0.2                         # room for the top frame's x labels
    bot_h = (total - gap) * hr[1] / (hr[0] + hr[1])
    top_lo = bottom + bot_h + gap
    h_cm = ctx["page"][1]

    # top frame
    m(f"set ymgl {fmt(top_lo)}")
    book(m, 10, edges, data["prediction"], paw_text(ex["prediction_name"], sw))
    dat = np.asarray(data["data"], dtype=float)
    book(m, 20, edges, dat, paw_text(ex["data_name"], sw), np.sqrt(dat))
    for hid in (10, 20):            # both: a superimposed ('S') histogram is drawn on its own scale
        m(f"histogram/set/minimum {hid} {fmt(spec.y.lim[0])}", f"histogram/set/maximum {hid} {fmt(spec.y.lim[1])}")
    set_scales(m, spec.x, spec.y)
    hist_fill(m, st)
    m("histogram/plot 10", "set htyp 0", "set hcol 1",
      f"set mtyp {mt}", f"set ksiz {fmt(ksiz)}", "set pmci 1", "histogram/plot 20 E S")
    axis_titles(m, ctx, None, spec.y.label, (left, top_lo, right, top))
    drawn_top = ch["labels_drawn"]

    # ratio frame
    rlo, rhi = ex["ratio_axis"]["lim"]
    m(f"set ymgl {fmt(bottom)}", f"set ymgu {fmt(h_cm - bottom - bot_h)}", "zone 1 1 1 s",
      f"opt {'logx' if spec.x.scale == 'log' else 'linx'}", "opt liny", f"set ndvy {504 if bot_h > 2.2 else 502}",
      f"null {fmt(edges[0])} {fmt(edges[-1])} {fmt(rlo)} {fmt(rhi)}")
    lx = m.vector([edges[0], edges[-1]], "lx")
    ly = m.vector([1.0, 1.0], "ly")
    m("igset ltyp 2", f"graph 2 {lx} {ly} 'L'", "igset ltyp 1")
    ratio = np.array([np.nan if v is None else v for v in data["ratio"]], dtype=float)
    rerr = np.array([np.nan if v is None else v for v in data["ratio_err"]], dtype=float)
    ok = np.isfinite(ratio) & (dat > 0)
    centres = 0.5 * (edges[1:] + edges[:-1])
    k = int(ok.sum())
    rx = m.vector(centres[ok], "rx")
    ry = m.vector(ratio[ok], "ry")
    rex = m.vector(np.zeros(k), "rex")
    rey = m.vector(rerr[ok], "rey")
    m("set hcol 1", "igset pmci 1", f"hplot/errors {rx} {ry} {rex} {rey} {k} {mt} {fmt(ksiz)}", "set ndvy 510")
    axis_titles(m, ctx, spec.x.label, ex["ratio_axis"]["label"], (left, bottom, right, bottom + bot_h))
    ch["labels_drawn"] = {"x": ch["labels_drawn"]["x"], "y": drawn_top["y"],
                          "ratio_y": ch["labels_drawn"]["y"]}
    ctx["frame"] = (left, top_lo, right, top)       # the key goes in the top frame
    return [({"marker": {"ci": 1, "mt": mt, "size_cm": ksiz}, "line": {"ci": 1}}, ex["data_name"]),
            (fill_sample(st), ex["prediction_name"])]

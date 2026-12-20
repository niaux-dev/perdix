"""PAW drawer for `pie`: GRAPHICS/PRIMITIVES/PIE in picture coordinates (SELNT 1, cm, so the
pie is round), sectors counter-clockwise from 0 degrees (3 o'clock), as PAW draws them.
Colour figures give each sector a colour (option 'C' with a colour vector and solid fill);
black and white ones greys (COLOR_TABLE) or hatching (option 'S' with a vector of hatch
styles). The sector edges are drawn as polylines; the names go next to the sectors (ITX at
the middle angle, with the share in percent or the value) or into a key on the left.
"""

from __future__ import annotations

import numpy as np

from perdix.plots.styles.paw import (COLOUR_HEX, EXTRA_COLOURS, GREYS, HATCHES, COLOURS, drawer, fmt, paw_text)


@drawer("pie")
def draw_pie(m, spec, data, rng, ctx):
    vals = np.asarray(data["values"], dtype=float)
    labels = [str(v) for v in data["labels"]]
    n = len(vals)
    colour, sw = ctx["colour"], ctx["software"]
    with_key = bool(rng.random() < 0.4)
    annot = str(rng.choice(["percent", "value", "none"], p=[0.5, 0.2, 0.3]))
    fills = "colour" if colour else ("hatch" if rng.random() < 0.5 else "grey")
    ch = ctx["choices"]
    ch.update({"start_angle": 0.0, "direction": "counterclockwise", "legend": with_key,
               "annotation": annot, "fills": fills, "sectors": []})
    w_cm, h_cm = ctx["page"]
    top = ctx["margins"][3]
    h = ctx["font_cm"]
    cw = ctx["char_w"] / ctx["font_cm"] * h * 0.85
    unit = spec.extra.get("unit", "")
    share = vals / vals.sum() * 100

    def raw(k: int) -> str:
        if annot == "percent":
            return f"{labels[k]} ({share[k]:.1f}%)"
        if annot == "value":
            return f"{labels[k]} ({vals[k]:g}{' ' + unit if unit else ''})"
        return labels[k]

    raws = [raw(k) for k in range(n)]
    texts = [paw_text(t, sw) for t in raws]
    m("null 0 1 0 1 'AB'", "selnt 1")
    longest = max(len(t) for t in texts)
    r_labels = min((h_cm - top) / 2 - 1.6 * h, w_cm / 2 - longest * cw - 0.6)
    if not with_key and (share.min() < 7 or r_labels < 0.22 * min(w_cm, h_cm - top)):
        with_key = True                 # names next to small or crowded sectors would overlap
        ch["legend"] = True
        ch["legend_reason"] = "names do not fit next to the sectors"
    if with_key:                        # key on the left (its text shrinks to fit), pie on the right
        key_w = min((2.2 + 0.6 + 0.5) * h + longest * ctx["char_w"] + 0.8, 0.55 * w_cm)
        r = 0.42 * min(w_cm - key_w, h_cm - top)
        cx = key_w + (w_cm - key_w) / 2
        cy = (h_cm - top) / 2
    else:
        r = r_labels
        cx, cy = w_cm / 2, (h_cm - top) / 2
    # sector fills
    cis = []
    if fills == "colour":
        for k in range(n):
            if k < len(COLOURS):
                cis.append(COLOURS[k])
            else:
                ci = 30 + k
                rr, gg, bb = EXTRA_COLOURS[(k - len(COLOURS)) % len(EXTRA_COLOURS)]
                m(f"color_table {ci} {rr} {gg} {bb}")
                COLOUR_HEX.setdefault(ci, "#%02x%02x%02x" % (int(rr * 255), int(gg * 255), int(bb * 255)))
                cis.append(ci)
    elif fills == "grey":
        for k in range(n):
            g = GREYS[k % len(GREYS)] if k < len(GREYS) else 0.15 + 0.1 * (k - len(GREYS))
            m(f"color_table {20 + k} {fmt(g)} {fmt(g)} {fmt(g)}")
            cis.append(20 + k)
    hatches = (list(HATCHES) + [254, 145, 336, 163])[:n]
    pv = m.vector(vals, "pv")
    iao = m.vector(np.zeros(n), "ao")
    if fills == "hatch":
        ias = m.vector(hatches, "as")
        iac = m.vector(np.ones(n), "ac")
        m("igset fais 3", f"pie {fmt(cx)} {fmt(cy)} {fmt(r)} {n} {pv} 'SC' {iao} {ias} {iac}")
    else:
        iac = m.vector(cis, "ac")
        m("igset fais 1", f"pie {fmt(cx)} {fmt(cy)} {fmt(r)} {n} {pv} 'C' {iao} ! {iac}")
    m("igset fais 0")
    # edges: the circle and the radii between sectors
    ang = np.concatenate([[0.0], np.cumsum(vals) / vals.sum() * 2 * np.pi])
    t = np.linspace(0, 2 * np.pi, 121)
    px, py = m.vector(cx + r * np.cos(t), "ex"), m.vector(cy + r * np.sin(t), "ey")
    m("igset plci 1", "igset ltyp 1", "igset lwid 1", f"pline 121 {px} {py}")
    for a in ang[:-1]:
        m(f"dline {fmt(cx)} {fmt(cx + r * np.cos(a))} {fmt(cy)} {fmt(cy + r * np.sin(a))}")
    for k in range(n):
        rec = {"name": labels[k]}
        if fills == "hatch":
            rec["hatch"] = hatches[k]
        elif fills == "grey":
            g = GREYS[k % len(GREYS)] if k < len(GREYS) else 0.15 + 0.1 * (k - len(GREYS))
            rec["grey"] = round(float(np.float32(g)), 4)
        else:
            rec["color"] = COLOUR_HEX[cis[k]]
        ch["sectors"].append(rec)
    if with_key:
        ctx["frame"] = (0.0, 0.0, key_w, h_cm - top)
        ctx["legend_loc"] = "center left"
        entries = []
        for k in range(n):
            if fills == "hatch":
                sample = {"fill": {"ci": 1, "fais": 3, "fasi": hatches[k]}}
            else:
                sample = {"fill": {"ci": cis[k], "fais": 1}}
            entries.append((sample, raws[k]))
        return entries
    m(f"igset chhe {fmt(h)}", "igset txci 1")
    for k in range(n):
        a = (ang[k] + ang[k + 1]) / 2
        c, s = np.cos(a), np.sin(a)
        al = (1 if c > 0.2 else (3 if c < -0.2 else 2)) * 10 + (5 if s > 0.5 else (1 if s < -0.5 else 3))
        m(f"igset txal {al}", f"itx {fmt(cx + 1.08 * r * c)} {fmt(cy + 1.08 * r * s)} '{texts[k]}'")
    return None

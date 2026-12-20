"""`bar`: bar chart over named categories (vertical or horizontal; single, grouped or stacked)."""

from __future__ import annotations

import numpy as np

from perdix.data.series import round_sig
from perdix.plots.facts import fmt, join_names, unit
from perdix.plots.registry import register_plot
from perdix.plots.spec import PlotSpec, SeriesSpec

CATEGORY_SETS = [
    ("layer", ["L0", "L1", "L2", "L3", "L4", "L5", "L6", "L7"]),
    ("subdetector", ["pixel", "strip", "ECAL", "HCAL", "muon", "timing", "luminosity"]),
    ("disk", ["D1", "D2", "D3", "D4", "D5", "D6"]),
    ("sector", ["A", "B", "C", "D", "E", "F", "G", "H"]),
]
QUANTITIES = [
    ("number of readout channels", "channels [millions]", "M", 0.5, 120.0),
    ("hit rate", "rate [MHz/cm2]", "MHz/cm2", 0.1, 30.0),
    ("dead channel fraction", "dead channels [%]", "%", 0.05, 3.0),
    ("power consumption", "power [kW]", "kW", 0.5, 40.0),
    ("data volume", "data volume [Gb/s]", "Gb/s", 5.0, 900.0),
    ("number of modules", "modules", "", 20.0, 4000.0),
]
GROUPS = ["2025", "2026", "Run 3", "HL-LHC", "baseline", "upgrade", "simulation", "measured"]


def bar_facts(spec: PlotSpec, data: dict) -> dict:
    cats, groups = data["categories"], data["groups"]
    q, u = spec.extra["quantity"], spec.extra["unit"]
    statements, quoted, per_group = [], [], []
    for g, vals in groups.items():
        vals = np.asarray(vals, dtype=float)
        i, j = int(np.argmax(vals)), int(np.argmin(vals))
        hi, lo = fmt(vals[i]), fmt(vals[j])
        per_group.append({"name": g, "max": {"category": cats[i], "value": hi},
                          "min": {"category": cats[j], "value": lo}})
        prefix = f"For {g}, the" if len(groups) > 1 else "The"
        statements.append(f"{prefix} {q} is highest for {cats[i]} ({hi}{unit(u)}) and lowest for"
                          f" {cats[j]} ({lo}{unit(u)}).")
        quoted += [hi, lo]
    if spec.extra["mode"] == "stacked":
        tot = np.sum([np.asarray(v, dtype=float) for v in groups.values()], axis=0)
        k = int(np.argmax(tot))
        statements.append(f"Summed over all contributions, {cats[k]} has the largest total, {fmt(tot[k])}{unit(u)}.")
        quoted.append(fmt(tot[k]))
    gnames = list(groups)
    return {
        "id": spec.id, "kind": spec.kind, "quantity": q, "unit": u, "categories": cats,
        "mode": spec.extra["mode"], "groups": per_group,
        "subject": f"the {q} per {spec.extra['category_name']}" + (f" for {join_names(gnames)}" if len(gnames) > 1 else ""),
        "statements": statements,
        "abstract": f"The {q} is largest for {per_group[0]['max']['category']}.",
        "caption": f"{q.capitalize()} per {spec.extra['category_name']}"
                   + (f" for {join_names(gnames)}." if len(gnames) > 1 else "."),
        "quoted": quoted,
    }


@register_plot(
    "bar",
    description="bar chart over 3-8 named categories (layers, subdetectors, ...); vertical or horizontal; "
                "single, grouped (2-3 groups) or stacked; optional value labels on the bars",
    data_format="JSON: categories (n), groups {name: values (n)}; quantity, unit and mode in the spec's extra",
    facts=bar_facts,
    file_format="json",
    styles=("matplotlib", "root", "paw"),
)
def make_bar(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict]:
    cname, pool = CATEGORY_SETS[int(rng.integers(len(CATEGORY_SETS)))]
    n = int(rng.integers(3, len(pool) + 1))
    cats = pool[:n] if rng.random() < 0.7 else [str(c) for c in rng.choice(pool, size=n, replace=False)]
    q, label, u, lo, hi = QUANTITIES[int(rng.integers(len(QUANTITIES)))]
    mode = str(rng.choice(["single", "grouped", "stacked"]))
    ngroups = 1 if mode == "single" else int(rng.integers(2, 4))
    gnames = [str(g) for g in rng.choice(GROUPS, size=ngroups, replace=False)]
    base = np.exp(rng.uniform(np.log(lo), np.log(hi), n))        # per category
    spread = float(rng.uniform(0.1, 0.5))                         # how much the groups differ
    groups = {}
    for g in gnames:
        v = base * np.exp(rng.normal(0.0, spread, n))
        groups[g] = np.maximum(np.round(v), 1) if u == "" else round_sig(v, 3)
    orientation = "horizontal" if rng.random() < 0.3 else "vertical"
    spec = PlotSpec(
        id=fig_id, kind="bar",
        series=[SeriesSpec(name=g, generator={"distribution": "log-uniform per category x log-normal per group",
                                              "range": [lo, hi], "spread": spread}) for g in gnames],
        legend_loc=str(rng.choice(["best", "upper right", "upper left"])),
        figsize=[float(rng.choice([4.0, 4.5, 5.0, 6.0])), float(rng.choice([3.0, 3.5, 4.0]))],
        extra={"category_name": cname, "quantity": q, "unit": u, "value_label": label, "mode": mode,
               "orientation": orientation, "log_scale": bool(hi / lo > 100 and mode != "stacked" and rng.random() < 0.4)},
    )
    return spec, {"categories": list(cats), "groups": {g: (v.astype(int) if u == "" else v) for g, v in groups.items()}}

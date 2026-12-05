"""`profile`: profile histogram, the mean of y in each x bin with its uncertainty."""

from __future__ import annotations

import numpy as np

from perdix.data.quantities import X_QUANTITIES, Y_QUANTITIES
from perdix.data.series import SHAPES, _params, _shape, round_sig
from perdix.plots.facts import fmt, join_names, unit
from perdix.plots.kinds.line import LEGEND_LOCS, SERIES_NAMES
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec


def profile_facts(spec: PlotSpec, data: dict) -> dict:
    xq, yq = spec.x.quantity, spec.y.quantity
    lo, hi = data["x_lo"], data["x_hi"]
    yu, xu = unit(yq["unit"]), unit(xq["unit"])
    statements, quoted, series = [], [], []
    for s in spec.series:
        m, e = data[f"{s.name}:mean"], data[f"{s.name}:err"]
        f = {"name": s.name, "first_bin": [fmt(lo[0]), fmt(hi[0])], "mean_first": fmt(m[0]), "err_first": fmt(e[0], 2),
             "last_bin": [fmt(lo[-1]), fmt(hi[-1])], "mean_last": fmt(m[-1]), "err_last": fmt(e[-1], 2),
             "entries": str(int(np.sum(data[f"{s.name}:entries"])))}
        series.append(f)
        statements.append(f"For {s.name} ({f['entries']} entries), the mean {yq['name']} is {f['mean_first']} ±"
                          f" {f['err_first']}{yu} in the first bin and {f['mean_last']} ± {f['err_last']}{yu} in the last bin.")
        quoted += [f["entries"], f["mean_first"], f["err_first"], f["mean_last"], f["err_last"]]
    who = join_names([s.name for s in spec.series])
    return {
        "id": spec.id, "kind": spec.kind,
        "x": {"name": xq["name"], "unit": xq["unit"]}, "y": {"name": yq["name"], "unit": yq["unit"]},
        "n_bins": len(lo), "series": series,
        "subject": f"the mean {yq['name']} in bins of {xq['name']} for {who}",
        "statements": statements,
        "abstract": f"The mean {yq['name']} for {series[0]['name']} is {series[0]['mean_last']}{yu} in the highest {xq['name']} bin.",
        "caption": f"Profile of the {yq['name']} versus {xq['name']} for {who}. Points show the mean in each bin,"
                   f" vertical bars its uncertainty, horizontal bars the bin width.",
        "quoted": quoted,
    }


@register_plot(
    "profile",
    description="profile histogram: mean of y in 6-30 x bins with the uncertainty of the mean and the bin "
                "width as x error; 1-3 samples; bins may be unequal",
    data_format="CSV: x_lo, x_hi, per sample '<name>:mean', '<name>:err', '<name>:entries'",
    facts=profile_facts,
)
def make_profile(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict[str, np.ndarray]]:
    qx = X_QUANTITIES[rng.integers(len(X_QUANTITIES))]
    qy = Y_QUANTITIES[rng.integers(len(Y_QUANTITIES))]
    nb = int(rng.integers(6, 31))
    if rng.random() < 0.3:   # unequal bins
        inner = np.sort(rng.uniform(qx.lo, qx.hi, nb - 1))
        edges = np.concatenate([[qx.lo], inner, [qx.hi]])
    else:
        edges = np.linspace(qx.lo, qx.hi, nb + 1)
    edges = round_sig(edges, 4)
    edges = np.unique(edges)
    lo, hi = edges[:-1], edges[1:]
    cols: dict[str, np.ndarray] = {"x_lo": lo, "x_hi": hi}
    names = [str(v) for v in rng.choice(SERIES_NAMES, size=int(rng.integers(1, 4)), replace=False)]
    series = []
    u_mid = (0.5 * (lo + hi) - qx.lo) / (qx.hi - qx.lo)
    for name in names:
        shape = str(rng.choice(SHAPES))
        p = _params(shape, rng)
        mean_true = qy.lo + (qy.hi - qy.lo) * _shape(shape, u_mid, p)
        spread = float(rng.uniform(0.05, 0.2)) * (qy.hi - qy.lo)
        entries = rng.poisson(rng.uniform(30, 3000), len(lo)) + 2
        means = mean_true + rng.normal(0, 1, len(lo)) * spread / np.sqrt(entries)
        cols[f"{name}:mean"] = round_sig(means, 5)
        cols[f"{name}:err"] = round_sig(spread / np.sqrt(entries), 4)
        cols[f"{name}:entries"] = entries.astype(float)
        series.append(SeriesSpec(name=name, generator={"shape": shape, "params": p, "spread": spread}))
    allv = np.concatenate([np.concatenate([cols[f"{s.name}:mean"] - cols[f"{s.name}:err"],
                                           cols[f"{s.name}:mean"] + cols[f"{s.name}:err"]]) for s in series])
    pad = 0.1 * (allv.max() - allv.min() or 1)
    spec = PlotSpec(
        id=fig_id, kind="profile",
        x=AxisSpec(qx.to_dict(), qx.label(), "linear", [float(edges[0]), float(edges[-1])]),
        y=AxisSpec(qy.to_dict(), f"<{qy.label()}>" if rng.random() < 0.5 else f"mean {qy.label()}", "linear",
                   [float(allv.min() - pad), float(allv.max() + pad)]),
        series=series,
        legend_loc=str(rng.choice(LEGEND_LOCS)),
        figsize=[float(rng.choice([4.0, 4.5, 5.0, 6.0])), float(rng.choice([3.0, 3.5, 4.0]))],
    )
    return spec, cols

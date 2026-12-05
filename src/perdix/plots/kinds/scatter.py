"""`scatter`: x/y point clouds (correlations between two quantities)."""

from __future__ import annotations

import numpy as np

from perdix.data.quantities import X_QUANTITIES, Y_QUANTITIES
from perdix.data.series import round_sig
from perdix.plots.facts import fmt, join_names, unit
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec

CLASS_NAMES = ["signal", "background", "pions", "kaons", "protons", "electrons", "muons",
               "barrel hits", "endcap hits", "noise"]
LEGEND_LOCS = ["best", "upper right", "upper left", "lower right", "lower left"]


def scatter_facts(spec: PlotSpec, data: dict) -> dict:
    xq, yq = spec.x.quantity, spec.y.quantity
    groups, statements, quoted = [], [], []
    for s in spec.series:
        x, y = data[f"{s.name}:x"], data[f"{s.name}:y"]
        f = {"name": s.name, "n": str(len(x)), "x_mean": fmt(np.mean(x)), "y_mean": fmt(np.mean(y)),
             "corr": f"{np.corrcoef(x, y)[0, 1]:.2f}"}
        groups.append(f)
        statements.append(f"The {f['n']} points of {s.name} are centred at {f['x_mean']}{unit(xq['unit'])}"
                          f" and {f['y_mean']}{unit(yq['unit'])}, with a correlation coefficient of {f['corr']}.")
        quoted += [f["n"], f["x_mean"], f["y_mean"], f["corr"]]
    who = join_names([s.name for s in spec.series])
    g0 = groups[0]
    return {
        "id": spec.id, "kind": spec.kind,
        "x": {"name": xq["name"], "unit": xq["unit"]},
        "y": {"name": yq["name"], "unit": yq["unit"]},
        "groups": groups,
        "subject": f"the {yq['name']} against the {xq['name']} for {who}",
        "statements": statements,
        "abstract": f"The {yq['name']} and the {xq['name']} show a correlation of {g0['corr']} for {g0['name']}.",
        "caption": f"Scatter plot of {yq['name']} against {xq['name']} for {who}.",
        "quoted": quoted,
    }


@register_plot(
    "scatter",
    description="1-3 groups of x/y points (20 to 3000 per group) drawn from correlated "
                "Gaussians; linear axes",
    data_format="JSON, per group arrays '<group>:x' and '<group>:y' (groups differ in size)",
    facts=scatter_facts,
    file_format="json",
)
def make_scatter_plot(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict[str, np.ndarray]]:
    qx = X_QUANTITIES[rng.integers(len(X_QUANTITIES))]
    qy = Y_QUANTITIES[rng.integers(len(Y_QUANTITIES))]
    ngroups = int(rng.integers(1, 4))
    names = [str(v) for v in rng.choice(CLASS_NAMES, size=ngroups, replace=False)]
    data: dict[str, np.ndarray] = {}
    series = []
    for name in names:
        n = int(np.exp(rng.uniform(np.log(20), np.log(3000))))
        mx = rng.uniform(qx.lo + 0.2 * (qx.hi - qx.lo), qx.hi - 0.2 * (qx.hi - qx.lo))
        my = rng.uniform(qy.lo + 0.2 * (qy.hi - qy.lo), qy.hi - 0.2 * (qy.hi - qy.lo))
        sx = rng.uniform(0.04, 0.15) * (qx.hi - qx.lo)
        sy = rng.uniform(0.04, 0.15) * (qy.hi - qy.lo)
        rho = rng.uniform(-0.9, 0.9)
        cov = [[sx * sx, rho * sx * sy], [rho * sx * sy, sy * sy]]
        pts = rng.multivariate_normal([mx, my], cov, size=n)
        data[f"{name}:x"] = round_sig(pts[:, 0])
        data[f"{name}:y"] = round_sig(pts[:, 1])
        series.append(SeriesSpec(name=name, generator={
            "n": n, "mean": [float(mx), float(my)], "sigma": [float(sx), float(sy)], "rho": float(rho)}))
    allx = np.concatenate([data[f"{s.name}:x"] for s in series])
    ally = np.concatenate([data[f"{s.name}:y"] for s in series])
    px, py = 0.05 * (allx.max() - allx.min()), 0.05 * (ally.max() - ally.min())
    spec = PlotSpec(
        id=fig_id, kind="scatter",
        x=AxisSpec(qx.to_dict(), qx.label(), "linear", [float(allx.min() - px), float(allx.max() + px)]),
        y=AxisSpec(qy.to_dict(), qy.label(), "linear", [float(ally.min() - py), float(ally.max() + py)]),
        series=series,
        legend_loc=str(rng.choice(LEGEND_LOCS)),
        figsize=[float(rng.choice([4.0, 4.5, 5.0])), float(rng.choice([3.5, 4.0, 4.5]))],
    )
    return spec, data

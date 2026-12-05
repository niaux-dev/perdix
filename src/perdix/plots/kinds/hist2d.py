"""`hist2d`: 2D histogram drawn as a colour map with a colour bar."""

from __future__ import annotations

import numpy as np

from perdix.data.quantities import HIST_QUANTITIES, X_QUANTITIES
from perdix.plots.facts import fmt, unit
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec

POSITION_QUANTITIES = X_QUANTITIES[:2] + HIST_QUANTITIES  # pT, eta + histogram quantities


def hist2d_facts(spec: PlotSpec, data: dict) -> dict:
    xe, ye = np.asarray(data["x_edges"]), np.asarray(data["y_edges"])
    counts = np.asarray(data["counts"])
    xq, yq = spec.x.quantity, spec.y.quantity
    ix, iy = np.unravel_index(int(np.argmax(counts)), counts.shape)
    cx, cy = fmt(0.5 * (xe[ix] + xe[ix + 1])), fmt(0.5 * (ye[iy] + ye[iy + 1]))
    total, peak = str(int(counts.sum())), str(int(counts[ix, iy]))
    nbins = f"{counts.shape[0]} x {counts.shape[1]}"
    return {
        "id": spec.id, "kind": spec.kind,
        "x": {"name": xq["name"], "unit": xq["unit"]},
        "y": {"name": yq["name"], "unit": yq["unit"]},
        "bins": nbins, "entries": total, "max_bin": {"x": cx, "y": cy, "count": peak},
        "subject": f"the {yq['name']} against the {xq['name']} as a two-dimensional histogram",
        "statements": [
            f"The histogram has {nbins} bins and contains {total} entries.",
            f"The most populated bin, with {peak} entries, is at {cx}{unit(xq['unit'])}"
            f" and {cy}{unit(yq['unit'])}.",
        ],
        "abstract": f"The joint distribution of the {xq['name']} and the {yq['name']} is studied with {total} entries.",
        "caption": f"Two-dimensional distribution of the {yq['name']} against the {xq['name']};"
                   f" the colour shows the number of entries per bin.",
        "quoted": [nbins, total, peak, cx, cy],
    }


@register_plot(
    "hist2d",
    description="2D histogram (8-60 bins per axis) of a correlated Gaussian, optionally on a flat "
                "background; colour map with colour bar, linear or log colour scale",
    data_format="JSON: x_edges (nx+1), y_edges (ny+1), counts[ix][iy] (nx x ny, integers)",
    facts=hist2d_facts,
    file_format="json",
)
def make_hist2d(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict]:
    i, j = rng.choice(len(POSITION_QUANTITIES), size=2, replace=False)
    qx, qy = POSITION_QUANTITIES[i], POSITION_QUANTITIES[j]
    nx, ny = int(rng.integers(8, 61)), int(rng.integers(8, 61))
    xe = np.round(np.linspace(qx.lo, qx.hi, nx + 1), 10)
    ye = np.round(np.linspace(qy.lo, qy.hi, ny + 1), 10)
    n = int(np.exp(rng.uniform(np.log(2_000), np.log(500_000))))
    mu = rng.uniform(0.3, 0.7, 2)
    sig = rng.uniform(0.05, 0.2, 2)
    rho = float(rng.uniform(-0.8, 0.8))
    cov = [[sig[0] ** 2, rho * sig[0] * sig[1]], [rho * sig[0] * sig[1], sig[1] ** 2]]
    bkg = float(rng.choice([0.0, 0.0, 0.1, 0.3]))
    nb = rng.binomial(n, bkg)
    pts = np.concatenate([rng.multivariate_normal(mu, cov, n - nb), rng.uniform(0, 1, (nb, 2))])
    x = qx.lo + pts[:, 0] * (qx.hi - qx.lo)
    y = qy.lo + pts[:, 1] * (qy.hi - qy.lo)
    counts, _, _ = np.histogram2d(x, y, bins=[xe, ye])
    spec = PlotSpec(
        id=fig_id, kind="hist2d",
        x=AxisSpec(qx.to_dict(), qx.label(), "linear", [float(xe[0]), float(xe[-1])]),
        y=AxisSpec(qy.to_dict(), qy.label(), "linear", [float(ye[0]), float(ye[-1])]),
        series=[SeriesSpec(name="entries", generator={
            "n_generated": n, "mean": mu.tolist(), "sigma": sig.tolist(), "rho": rho, "background_frac": bkg})],
        figsize=[float(rng.choice([4.5, 5.0, 5.5])), float(rng.choice([3.5, 4.0, 4.5]))],
        extra={"z_label": "Entries", "z_scale": "log" if rng.random() < 0.3 else "linear"},
    )
    return spec, {"x_edges": xe, "y_edges": ye, "counts": counts.astype(int)}

"""`contour`: confidence-region contours of -2 Delta lnL in a 2D parameter plane."""

from __future__ import annotations

import numpy as np

from perdix.data.quantities import TABLE_QUANTITIES
from perdix.plots.facts import fmt, unit
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec

LEVELS_2D = {"68% CL": 2.30, "95% CL": 5.99, "99% CL": 9.21}


def contour_facts(spec: PlotSpec, data: dict) -> dict:
    xq, yq = spec.x.quantity, spec.y.quantity
    x, y, z = np.asarray(data["x"]), np.asarray(data["y"]), np.asarray(data["z"])
    bx, by = fmt(data["best_fit"][0]), fmt(data["best_fit"][1])
    inside = z <= data["levels"][0]
    xs = x[np.any(inside, axis=1)]
    ys = y[np.any(inside, axis=0)]
    x_lo, x_hi, y_lo, y_hi = fmt(xs.min()), fmt(xs.max()), fmt(ys.min()), fmt(ys.max())
    first = data["level_names"][0]
    xu, yu = unit(xq["unit"]), unit(yq["unit"])
    return {
        "id": spec.id, "kind": spec.kind,
        "x": {"name": xq["name"], "unit": xq["unit"]}, "y": {"name": yq["name"], "unit": yq["unit"]},
        "best_fit": [bx, by], "levels": data["level_names"],
        "first_region_extent": {"x": [x_lo, x_hi], "y": [y_lo, y_hi]},
        "subject": f"the allowed regions in the plane of {xq['name']} and {yq['name']}",
        "statements": [
            f"The best fit is at {bx}{xu} and {by}{yu}.",
            f"The {first} region spans {x_lo} to {x_hi}{xu} in {xq['name']} and {y_lo} to {y_hi}{yu} in {yq['name']}.",
        ],
        "abstract": f"The optimum is found at {xq['name']} {bx}{xu} and {yq['name']} {by}{yu}.",
        "caption": f"{' and '.join(data['level_names'])} contours in the plane of {yq['name']} versus"
                   f" {xq['name']}. The marker shows the best fit.",
        "quoted": [bx, by, x_lo, x_hi, y_lo, y_hi],
    }


@register_plot(
    "contour",
    description="confidence-region contours (68/95/99% CL of -2 Delta lnL) of a correlated, optionally "
                "skewed 2D likelihood on a 40-80 point grid; contour lines or filled; best-fit marker",
    data_format="JSON: x (nx grid points), y (ny), z[ix][iy] (-2 Delta lnL), levels, level_names, best_fit [x, y]",
    facts=contour_facts,
    file_format="json",
)
def make_contour(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict]:
    i, j = rng.choice(len(TABLE_QUANTITIES), size=2, replace=False)
    qx, qy = TABLE_QUANTITIES[i], TABLE_QUANTITIES[j]
    nx, ny = int(rng.integers(40, 81)), int(rng.integers(40, 81))
    x = np.round(np.linspace(qx.lo, qx.hi, nx), 8)
    y = np.round(np.linspace(qy.lo, qy.hi, ny), 8)
    mu = rng.uniform(0.35, 0.65, 2)
    sig = rng.uniform(0.06, 0.14, 2)
    rho = float(rng.uniform(-0.8, 0.8))
    skew = float(rng.choice([0.0, rng.uniform(-1.5, 1.5)]))
    U, V = np.meshgrid((x - qx.lo) / (qx.hi - qx.lo), (y - qy.lo) / (qy.hi - qy.lo), indexing="ij")
    a = (U - mu[0]) / sig[0]
    b = (V - mu[1]) / sig[1] - skew * a ** 2 * sig[0]          # banana-shaped for skew != 0
    z = (a ** 2 - 2 * rho * a * b + b ** 2) / (1 - rho ** 2)
    z = np.round(z - z.min(), 6)
    ix, iy = np.unravel_index(int(np.argmin(z)), z.shape)
    nlev = int(rng.integers(2, 4))
    names = list(LEVELS_2D)[:nlev]
    spec = PlotSpec(
        id=fig_id, kind="contour",
        x=AxisSpec(qx.to_dict(), qx.label(), "linear", [float(x[0]), float(x[-1])]),
        y=AxisSpec(qy.to_dict(), qy.label(), "linear", [float(y[0]), float(y[-1])]),
        series=[SeriesSpec(name="likelihood", generator={"mean": mu.tolist(), "sigma": sig.tolist(),
                                                          "rho": rho, "skew": skew})],
        legend_loc=str(rng.choice(["upper right", "upper left", "lower right", "lower left"])),
        figsize=[float(rng.choice([4.0, 4.5, 5.0])), float(rng.choice([3.5, 4.0, 4.5]))],
        extra={"filled": bool(rng.random() < 0.5)},
    )
    return spec, {"x": x, "y": y, "z": z, "levels": [LEVELS_2D[n] for n in names], "level_names": names,
                  "best_fit": [float(x[ix]), float(y[iy])]}

"""`ratio`: data vs prediction histogram with a data/prediction ratio panel underneath."""

from __future__ import annotations

import numpy as np

from perdix.data.distributions import sample_1d
from perdix.data.quantities import HIST_QUANTITIES
from perdix.plots.facts import fmt
from perdix.plots.axes import axis_rng, entries_label, hist_binning
from perdix.plots.registry import register_plot
from perdix.plots.spec import AxisSpec, PlotSpec, SeriesSpec

PREDICTIONS = ["simulation", "MC prediction", "Geant4", "fast simulation", "nominal model"]
DATA_NAMES = ["data", "test beam", "cosmic data", "Run 3 data"]


def ratio_facts(spec: PlotSpec, data: dict) -> dict:
    xq = spec.x.quantity
    d, p = np.asarray(data["data"]), np.asarray(data["prediction"])
    r = np.asarray(data["ratio"], dtype=float)
    ok = np.isfinite(r)
    dn, pn = spec.extra["data_name"], spec.extra["prediction_name"]
    total_d, total_p = str(int(d.sum())), fmt(p.sum())
    norm = fmt(d.sum() / p.sum())
    rmin, rmax = fmt(np.min(r[ok]), 2), fmt(np.max(r[ok]), 2)
    return {
        "id": spec.id, "kind": spec.kind,
        "x": {"name": xq["name"], "unit": xq["unit"]},
        "data_entries": total_d, "prediction_entries": total_p, "data_over_prediction": norm,
        "ratio_range": [rmin, rmax],
        "subject": f"the {xq['name']} distribution in {dn} compared with the {pn}, with their ratio in the lower panel",
        "statements": [
            f"The {dn} contain {total_d} entries and the {pn} predicts {total_p}, a ratio of {norm}.",
            f"Bin by bin, the ratio varies between {rmin} and {rmax}.",
        ],
        "abstract": f"The {pn} describes the {dn} with an overall ratio of {norm}.",
        "caption": f"Distribution of the {xq['name']} in {dn} and {pn}. The lower panel shows the ratio of {dn} to {pn}.",
        "quoted": [total_d, total_p, norm, rmin, rmax],
    }


@register_plot(
    "ratio",
    description="data points over a filled prediction histogram (10-80 equal bins, variable bins, or "
                "a log x axis), with a data/prediction ratio panel below sharing the x axis",
    data_format="JSON: edges (n+1), data (n, integers), prediction (n), ratio (n, data/prediction, null if "
                "undefined), ratio_err (n, sqrt(data)/prediction)",
    facts=ratio_facts,
    file_format="json",
    styles=("matplotlib", "root", "paw"),
)
def make_ratio(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict]:
    q = HIST_QUANTITIES[rng.integers(len(HIST_QUANTITIES))]
    b = hist_binning(rng, axis_rng(rng), q)
    q, edges = b["q"], b["edges"]
    n = int(np.exp(rng.uniform(np.log(2_000), np.log(200_000))))
    u, gen = sample_1d(rng, 400_000)
    template, _ = np.histogram(b["to_x"](u), bins=edges)
    shape = template / template.sum()
    # prediction: the template, slightly mis-modelled (tilt + normalisation) and rounded
    tilt = float(rng.uniform(-0.15, 0.15))
    centres = 0.5 * (edges[1:] + edges[:-1])
    distortion = 1 + tilt * (centres - centres.mean()) / (q.hi - q.lo)
    norm = float(rng.uniform(0.9, 1.1))
    prediction = np.round(n * shape * distortion * norm, 2)
    counts = rng.poisson(n * shape)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(prediction > 0, counts / prediction, np.nan)
        rerr = np.where(prediction > 0, np.sqrt(counts) / prediction, np.nan)
    ratio, rerr = np.round(ratio, 6), np.round(rerr, 6)
    ok = np.isfinite(ratio) & (counts > 0)
    rlo = float(min(0.5, np.floor(np.min((ratio - rerr)[ok]) * 10) / 10))
    rhi = float(max(1.5, np.ceil(np.max((ratio + rerr)[ok]) * 10) / 10))
    top = max(counts.max(), prediction.max())
    ylog = bool(rng.random() < 0.3)
    spec = PlotSpec(
        id=fig_id, kind="ratio",
        x=AxisSpec(q.to_dict(), q.label(), b["scale"], [float(edges[0]), float(edges[-1])]),
        y=AxisSpec({"name": "entries", "symbol": "N", "unit": "", "lo": 0.0, "hi": float(top), "log": ylog},
                   entries_label(edges, q, b["binning"]), "log" if ylog else "linear",
                   [0.5, float(top * 5)] if ylog else [0.0, float(top * 1.3)]),
        series=[SeriesSpec(name="prediction", generator=dict(gen, tilt=tilt, norm=norm, n_expected=n))],
        legend_loc=str(rng.choice(["upper right", "upper left", "best"])),
        figsize=[float(rng.choice([4.5, 5.0, 6.0])), float(rng.choice([4.0, 4.5, 5.0]))],
        extra={"data_name": str(rng.choice(DATA_NAMES)), "prediction_name": str(rng.choice(PREDICTIONS)),
               "ratio_axis": {"label": "Data / Pred.", "lim": [rlo, rhi]},
               "height_ratios": [3, 1],
               **({} if b["binning"] == "equal" else {"x_binning": b["binning"]})},
    )
    ratio_json = [None if not np.isfinite(v) else float(v) for v in ratio]
    rerr_json = [None if not np.isfinite(v) else float(v) for v in rerr]
    return spec, {"edges": edges, "data": counts.astype(int), "prediction": prediction,
                  "ratio": ratio_json, "ratio_err": rerr_json}

"""`matrix`: annotated matrix (correlation, confusion or migration), numbers printed in the cells."""

from __future__ import annotations

import numpy as np

from perdix.plots.registry import register_plot
from perdix.plots.spec import PlotSpec, SeriesSpec

PARAMETERS = ["d0", "z0", "phi", "theta", "q/p", "t", "x", "y", "pT", "eta"]
CLASSES = ["electron", "muon", "pion", "kaon", "proton", "photon", "neutron", "deuteron"]
BINS = ["bin 1", "bin 2", "bin 3", "bin 4", "bin 5", "bin 6", "bin 7", "bin 8", "bin 9", "bin 10"]


def _fmt(v: float, decimals: int) -> str:
    return f"{v:.{decimals}f}"


def matrix_facts(spec: PlotSpec, data: dict) -> dict:
    labels, m = data["labels"], np.asarray(data["values"], dtype=float)
    dec, kind = data["decimals"], spec.extra["matrix_type"]
    n = len(labels)
    off = np.abs(m - np.diag(np.diag(m)))
    i, j = np.unravel_index(int(np.argmax(off)), m.shape)
    big = _fmt(m[i, j], dec)
    if kind == "correlation":
        st = [f"The {n} x {n} correlation matrix has its largest off-diagonal element, {big},"
              f" between {labels[i]} and {labels[j]}."]
        quoted, abstract = [big], f"The strongest correlation, {big}, is between {labels[i]} and {labels[j]}."
        subject = f"the correlation matrix of the {n} track parameters"
    else:
        diag = [_fmt(v, dec) for v in np.diag(m)]
        k = int(np.argmin(np.diag(m)))
        what = "true class" if kind == "confusion" else "true bin"
        st = [f"The diagonal ranges from {diag[k]} for {labels[k]} to {_fmt(np.max(np.diag(m)), dec)}.",
              f"The largest off-diagonal entry, {big}, is for {what} {labels[i]} reconstructed as {labels[j]}."]
        quoted = [diag[k], _fmt(np.max(np.diag(m)), dec), big]
        abstract = f"The lowest {'identification efficiency' if kind == 'confusion' else 'bin purity'} is {diag[k]} for {labels[k]}."
        subject = ("the particle identification confusion matrix" if kind == "confusion"
                   else f"the migration matrix between {n} true and reconstructed bins")
    return {
        "id": spec.id, "kind": spec.kind, "matrix_type": kind, "labels": labels, "size": n,
        "largest_off_diagonal": {"row": labels[i], "column": labels[j], "value": big},
        "subject": subject, "statements": st, "abstract": abstract,
        "caption": {"correlation": "Correlation matrix of the fitted track parameters.",
                    "confusion": "Confusion matrix of the particle identification; rows are the true class,"
                                 " columns the reconstructed class, each row normalised to one.",
                    "migration": "Migration matrix between true (rows) and reconstructed (columns) bins,"
                                 " each row normalised to one."}[kind],
        "quoted": quoted,
    }


@register_plot(
    "matrix",
    description="annotated 3-10 x 3-10 matrix: correlation (diverging colours, -1..1) or row-normalised "
                "confusion / migration matrix; values printed in the cells with 2 decimals",
    data_format="JSON: labels (n), values[row][col] (n x n, rounded to the printed decimals), decimals",
    facts=matrix_facts,
    file_format="json",
)
def make_matrix(fig_id: str, rng: np.random.Generator) -> tuple[PlotSpec, dict]:
    kind = str(rng.choice(["correlation", "confusion", "migration"]))
    if kind == "correlation":
        n = int(rng.integers(3, 8))
        labels = [str(v) for v in rng.choice(PARAMETERS, size=n, replace=False)]
        a = rng.normal(size=(n, n + 2))
        cov = a @ a.T
        d = np.sqrt(np.diag(cov))
        m = cov / np.outer(d, d)
    elif kind == "confusion":
        n = int(rng.integers(3, 7))
        labels = [str(v) for v in rng.choice(CLASSES, size=n, replace=False)]
        m = rng.uniform(0, 1, (n, n)) ** 3 * 0.3 + np.eye(n) * rng.uniform(0.6, 0.98, n)[:, None]
        m = m / m.sum(axis=1, keepdims=True)
    else:
        n = int(rng.integers(4, 11))
        labels = BINS[:n]
        w = float(rng.uniform(0.3, 1.2))
        k = np.arange(n)
        m = np.exp(-0.5 * ((k[:, None] - k[None, :]) / w) ** 2)
        m = m / m.sum(axis=1, keepdims=True)
    decimals = 2
    m = np.round(m, decimals)
    if kind == "correlation":
        np.fill_diagonal(m, 1.0)
        m = np.round((m + m.T) / 2, decimals)
    size = 3.0 + 0.35 * n
    spec = PlotSpec(
        id=fig_id, kind="matrix",
        series=[SeriesSpec(name=kind, generator={"n": n})],
        figsize=[float(size + 1.0), float(size)],
        extra={"matrix_type": kind,
               "cmap": "RdBu_r" if kind == "correlation" else str(rng.choice(["Blues", "viridis", "YlGnBu", "Greens"])),
               "vrange": [-1.0, 1.0] if kind == "correlation" else [0.0, 1.0],
               "row_label": None if kind == "correlation" else ("true class" if kind == "confusion" else "true bin"),
               "col_label": None if kind == "correlation" else ("reconstructed class" if kind == "confusion" else "reconstructed bin")},
    )
    return spec, {"labels": labels, "values": m, "decimals": decimals}

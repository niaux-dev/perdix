"""Axis options shared by the plot kinds: log axes and non-equidistant (variable) bins.

Options are drawn from `axis_rng(rng)`, a child stream spawned from the kind's data stream.
Spawning does not advance the parent stream, so figures that do not take an option keep
exactly the numbers they had before the option existed.
"""

from __future__ import annotations

import numpy as np

from perdix.data.quantities import Quantity
from perdix.data.series import round_sig

# Bin widths used for variable binnings (times a power of ten).
NICE_STEPS = (1.0, 2.0, 2.5, 5.0)


def axis_rng(rng: np.random.Generator) -> np.random.Generator:
    """Child stream for axis options (does not change the draws of `rng`)."""
    return rng.spawn(1)[0]


def can_log(q: Quantity, min_ratio: float = 10.0) -> bool:
    """A quantity can go on a log axis if its range is positive and spans `min_ratio`."""
    return q.lo > 0 and q.hi / q.lo >= min_ratio


def log_lim(lo: float, hi: float, min_ratio: float = 5.0) -> list[float]:
    """Log axis limits around [lo, hi], widened about their geometric middle to span at least
    `min_ratio`: over less, a log axis has two or three ticks and cannot be told from a
    linear one."""
    r = hi / lo
    if r < min_ratio:
        f = np.sqrt(min_ratio / r)
        lo, hi = lo / f, hi * f
    return [float(lo), float(hi)]


def log_edges(lo: float, hi: float, nbins: int) -> np.ndarray:
    """`nbins` bins of equal width in log10 from lo to hi (6 significant digits)."""
    return round_sig(np.geomspace(lo, hi, nbins + 1), 6)


def _nice(w: float) -> float:
    e = 10.0 ** np.floor(np.log10(w))
    return float(min((s * e for s in NICE_STEPS + (10.0,)), key=lambda c: abs(np.log(c / w))))


def variable_edges(rng: np.random.Generator, lo: float, hi: float, core: float | None = None) -> np.ndarray:
    """Non-equidistant bin edges from lo to hi, as analyses bin them: fine bins in a core
    region (around `core`, a value in [lo, hi], or a random one), wider bins towards the
    edges of the range, every width a round number. 6 to about 40 bins."""
    span = hi - lo
    c = float(core) if core is not None else lo + span * float(rng.uniform(0.25, 0.75))
    fine = _nice(span / float(rng.choice([20, 25, 30, 40])))
    half = span * float(rng.uniform(0.08, 0.2))
    a = lo + np.floor((max(c - half, lo) - lo) / fine) * fine
    b = lo + np.ceil((min(c + half, hi) - lo) / fine) * fine
    edges = list(np.arange(a, b + fine / 2, fine))

    def grow(start: float, stop: float, sign: int) -> list[float]:
        out, x, w = [], start, fine
        while sign * (stop - x) > 1e-9 * span:
            w = _nice(w * float(rng.choice([1.5, 2.0, 2.5])))
            x = x + sign * w
            if sign * (x - stop) > -0.3 * w:  # last bin: run to the end of the range
                x = stop
            out.append(x)
        return out

    edges = sorted(set(grow(a, lo, -1) + edges + grow(b, hi, +1)))
    edges = np.clip(np.asarray(edges, dtype=float), lo, hi)
    return np.unique(round_sig(edges, 6))


def log_variable_edges(rng: np.random.Generator, lo: float, hi: float) -> np.ndarray:
    """Variable bins on a log axis: round edges (1, 2, 5 x 10^n, ...) between lo and hi, as
    used for momentum or energy spectra."""
    steps = [(1.0, 2.0, 5.0), (1.0, 1.5, 2.0, 3.0, 5.0, 7.0), (1.0, 2.0, 3.0, 4.0, 6.0, 8.0)][int(rng.integers(3))]
    out = []
    for e in range(int(np.floor(np.log10(lo))), int(np.ceil(np.log10(hi))) + 1):
        out += [s * 10.0 ** e for s in steps]
    out = [v for v in out if lo * (1 - 1e-9) <= v <= hi * (1 + 1e-9)]
    return np.unique(round_sig(np.asarray([lo] + out + [hi], dtype=float), 6))


def hist_binning(rng: np.random.Generator, arng: np.random.Generator, q: Quantity,
                 p_variable: float = 0.25, p_log: float = 0.15, u: np.ndarray | None = None) -> dict:
    """Binning of a 1D histogram: equal bins (as before: drawn from `rng`), variable bins, or a
    log x axis (a positive quantity over decades, equal or variable bins in log10).

    Returns {"q", "edges", "scale", "binning", "to_x"}: to_x maps u in [0, 1] (the sampled
    shape) onto the axis, linearly or in log10. Variable bins are finest around the median
    of the sample `u`, if given.
    """
    from perdix.data.distributions import nice_edges
    from perdix.data.quantities import HIST_LOG_QUANTITIES

    r = float(arng.random())
    if r < p_log:
        q = HIST_LOG_QUANTITIES[int(arng.integers(len(HIST_LOG_QUANTITIES)))]
        if arng.random() < 0.5:
            edges, binning = log_edges(q.lo, q.hi, int(arng.choice([15, 20, 25, 30, 40]))), "log"
        else:
            edges, binning = log_variable_edges(arng, q.lo, q.hi), "variable"
        lo, hi = q.lo, q.hi
        return {"q": q, "edges": edges, "scale": "log", "binning": binning,
                "to_x": lambda u: lo * (hi / lo) ** u}
    lo, hi = q.lo, q.hi
    if r < p_log + p_variable:
        core = None
        if u is not None:
            inside = u[(u >= 0) & (u <= 1)]
            core = lo + (hi - lo) * float(np.median(inside)) if len(inside) else None
        edges, binning = variable_edges(arng, lo, hi, core), "variable"
    else:
        edges, binning = nice_edges(rng, lo, hi), "equal"
    return {"q": q, "edges": edges, "scale": "linear", "binning": binning,
            "to_x": lambda u: lo + u * (hi - lo)}


def entries_label(edges: np.ndarray, q: Quantity, binning: str) -> str:
    """y axis title of a histogram of counts: the bin width for equal bins, else per bin."""
    from perdix.plots.facts import fmt
    if binning == "equal":
        w = fmt(edges[1] - edges[0])
        return f"Entries / {w} {q.unit}" if q.unit else f"Entries / {w}"
    return "Entries / bin"

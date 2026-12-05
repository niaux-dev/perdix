"""Random 1D/2D distributions for histograms. Values are generated in u in [0, 1]."""

from __future__ import annotations

import numpy as np

SHAPES_1D = ["gauss", "gauss_on_exp", "exp", "landau", "double_gauss", "flat_with_peak"]


def sample_1d(rng: np.random.Generator, n: int, shape: str | None = None) -> tuple[np.ndarray, dict]:
    """Draw n values in u (mostly inside [0, 1]) from a named shape; returns (u, generator info)."""
    shape = shape or str(rng.choice(SHAPES_1D))
    p: dict = {"shape": shape}
    if shape == "gauss":
        p.update(mu=float(rng.uniform(0.3, 0.7)), sigma=float(rng.uniform(0.04, 0.15)))
        u = rng.normal(p["mu"], p["sigma"], n)
    elif shape == "gauss_on_exp":
        p.update(mu=float(rng.uniform(0.35, 0.65)), sigma=float(rng.uniform(0.02, 0.06)),
                 frac=float(rng.uniform(0.1, 0.5)), tau=float(rng.uniform(0.2, 0.6)))
        ns = rng.binomial(n, p["frac"])
        u = np.concatenate([rng.normal(p["mu"], p["sigma"], ns), rng.exponential(p["tau"], n - ns)])
    elif shape == "exp":
        p.update(tau=float(rng.uniform(0.1, 0.4)))
        u = rng.exponential(p["tau"], n)
    elif shape == "landau":  # Moyal approximation of a Landau distribution
        p.update(mpv=float(rng.uniform(0.15, 0.4)), width=float(rng.uniform(0.02, 0.06)))
        g = rng.gamma(0.5, 2.0, n)
        u = p["mpv"] - p["width"] * np.log(g)
    elif shape == "double_gauss":
        p.update(mu1=float(rng.uniform(0.2, 0.45)), mu2=float(rng.uniform(0.55, 0.8)),
                 sigma=float(rng.uniform(0.03, 0.08)), frac=float(rng.uniform(0.3, 0.7)))
        n1 = rng.binomial(n, p["frac"])
        u = np.concatenate([rng.normal(p["mu1"], p["sigma"], n1), rng.normal(p["mu2"], p["sigma"], n - n1)])
    elif shape == "flat_with_peak":
        p.update(mu=float(rng.uniform(0.3, 0.7)), sigma=float(rng.uniform(0.01, 0.04)),
                 frac=float(rng.uniform(0.05, 0.3)))
        ns = rng.binomial(n, p["frac"])
        u = np.concatenate([rng.normal(p["mu"], p["sigma"], ns), rng.uniform(0, 1, n - ns)])
    else:
        raise ValueError(shape)
    return u, p


def nice_edges(rng: np.random.Generator, lo: float, hi: float) -> np.ndarray:
    nbins = int(rng.choice([10, 20, 25, 40, 50, 60, 80]))
    return np.round(np.linspace(lo, hi, nbins + 1), 10)

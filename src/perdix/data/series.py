"""Random line-series data. Shapes are defined on u in [0, 1] and mapped to the y range."""

from __future__ import annotations

import numpy as np

SHAPES = ["linear", "quadratic", "exp_decay", "sigmoid", "inverse_sqrt", "saturating"]


def _shape(name: str, u: np.ndarray, p: dict) -> np.ndarray:
    if name == "linear":
        return p["a"] + p["b"] * u
    if name == "quadratic":
        return p["a"] + p["b"] * (u - p["c"]) ** 2
    if name == "exp_decay":
        return p["a"] + p["b"] * np.exp(-u / p["tau"])
    if name == "sigmoid":
        return p["a"] + p["b"] / (1.0 + np.exp(-(u - p["c"]) / p["w"]))
    if name == "inverse_sqrt":
        return np.sqrt(p["a"] ** 2 + (p["b"] / np.sqrt(u + 0.05)) ** 2)
    if name == "saturating":
        return p["a"] + p["b"] * (1.0 - np.exp(-u / p["tau"]))
    raise ValueError(name)


def _params(name: str, rng: np.random.Generator) -> dict:
    r = lambda lo, hi: float(np.round(rng.uniform(lo, hi), 4))  # noqa: E731
    if name == "linear":
        return {"a": r(0.1, 0.5), "b": r(-0.4, 0.4)}
    if name == "quadratic":
        return {"a": r(0.1, 0.4), "b": r(0.2, 0.8), "c": r(0.2, 0.8)}
    if name == "exp_decay":
        return {"a": r(0.05, 0.3), "b": r(0.4, 0.8), "tau": r(0.1, 0.5)}
    if name == "sigmoid":
        return {"a": r(0.05, 0.3), "b": r(0.4, 0.7), "c": r(0.3, 0.7), "w": r(0.04, 0.15)}
    if name == "inverse_sqrt":
        return {"a": r(0.05, 0.2), "b": r(0.05, 0.2)}
    if name == "saturating":
        return {"a": r(0.05, 0.3), "b": r(0.4, 0.7), "tau": r(0.1, 0.4)}
    raise ValueError(name)


def round_sig(x: np.ndarray, sig: int = 6) -> np.ndarray:
    """Round to `sig` significant digits, so the saved CSV is the exact plotted data."""
    x = np.asarray(x, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        mag = np.where(x == 0, 0, np.floor(np.log10(np.abs(x))))
    factor = 10.0 ** (sig - 1 - mag)
    return np.round(x * factor) / factor


def draw_series(rng: np.random.Generator, x: np.ndarray, u: np.ndarray, ylo: float, yhi: float,
                noise: float, log: bool = False) -> tuple[np.ndarray, dict]:
    """A random curve over u in [0, 1] mapped to [ylo, yhi]; with log=True the shape is mapped
    in log10(y) (for a log y axis: values stay positive and the shape spans the decades) and
    the noise is relative."""
    shape = str(rng.choice(SHAPES))
    params = _params(shape, rng)
    s = _shape(shape, u, params)
    if log:
        y = ylo * (yhi / ylo) ** s
        if noise > 0:
            y = y * np.exp(rng.normal(0.0, noise * np.log(yhi / ylo), size=y.shape))
        return round_sig(y), {"shape": shape, "params": params, "noise_frac": noise, "log": True}
    y = ylo + (yhi - ylo) * s
    if noise > 0:
        y = y + rng.normal(0.0, noise * (yhi - ylo), size=y.shape)
    y = np.clip(y, ylo * 0.5 if ylo > 0 else ylo, None)
    return round_sig(y), {"shape": shape, "params": params, "noise_frac": noise}

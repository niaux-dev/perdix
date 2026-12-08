"""Physical quantities used for axes and table columns."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Quantity:
    name: str          # human name, used in text
    symbol: str        # short symbol, used in axis labels / table headers
    unit: str          # unit string ("" if dimensionless)
    lo: float          # typical range
    hi: float
    log: bool = False  # natural to show on a log axis

    def label(self) -> str:
        return f"{self.symbol} [{self.unit}]" if self.unit else self.symbol

    def to_dict(self) -> dict:
        return asdict(self)


X_QUANTITIES = [
    Quantity("transverse momentum", "pT", "GeV", 0.5, 100.0, log=True),
    Quantity("pseudorapidity", "eta", "", 0.0, 4.0),
    Quantity("beam energy", "E", "GeV", 1.0, 200.0, log=True),
    Quantity("bias voltage", "V_bias", "V", 0.0, 600.0),
    Quantity("radius", "r", "mm", 20.0, 1000.0),
    Quantity("fluence", "Phi", "1e15 neq/cm2", 0.1, 10.0, log=True),
]

Y_QUANTITIES = [
    Quantity("transverse impact parameter resolution", "sigma(d0)", "um", 2.0, 200.0, log=True),
    Quantity("relative momentum resolution", "sigma(pT)/pT", "%", 0.1, 10.0),
    Quantity("hit efficiency", "efficiency", "%", 80.0, 100.0),
    Quantity("relative energy resolution", "sigma(E)/E", "%", 1.0, 30.0),
    Quantity("time resolution", "sigma(t)", "ps", 20.0, 200.0),
    Quantity("material budget", "x/X0", "%", 0.5, 10.0),
]

TABLE_QUANTITIES = [
    Quantity("layer radius", "r", "mm", 20.0, 1000.0),
    Quantity("half length", "z_max", "mm", 100.0, 3000.0),
    Quantity("pixel pitch", "pitch", "um", 10.0, 100.0),
    Quantity("sensor thickness", "d", "um", 50.0, 300.0),
    Quantity("material budget", "x/X0", "%", 0.1, 3.0),
    Quantity("hit efficiency", "eff", "%", 95.0, 99.9),
    Quantity("time resolution", "sigma(t)", "ps", 20.0, 200.0),
    Quantity("power density", "P", "mW/cm2", 10.0, 500.0),
    Quantity("number of modules", "N_mod", "", 10.0, 5000.0),
]

# Quantities that are typically histogrammed
HIST_QUANTITIES = [
    Quantity("invariant mass", "m", "GeV", 60.0, 140.0),
    Quantity("cluster energy", "E", "GeV", 0.0, 100.0),
    Quantity("hit residual", "residual", "um", -60.0, 60.0),
    Quantity("hit time", "t", "ns", -5.0, 25.0),
    Quantity("track chi2/ndf", "chi2/ndf", "", 0.0, 5.0),
    Quantity("deposited charge", "Q", "ke", 0.0, 60.0),
]

# Histogrammed quantities with a positive range over decades (log x histograms)
HIST_LOG_QUANTITIES = [
    Quantity("track transverse momentum", "pT", "GeV", 0.5, 100.0, log=True),
    Quantity("cluster energy", "E", "GeV", 0.1, 100.0, log=True),
    Quantity("time over threshold", "ToT", "ns", 1.0, 1000.0, log=True),
    Quantity("deposited charge", "Q", "ke", 1.0, 300.0, log=True),
    Quantity("dijet invariant mass", "m_jj", "GeV", 100.0, 5000.0, log=True),
]

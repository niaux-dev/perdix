"""Topic vocabulary (HEP / detector flavoured) and topic drawing."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

SUBSYSTEMS = [
    "pixel tracker", "silicon strip tracker", "inner tracker", "endcap tracker",
    "electromagnetic calorimeter", "hadronic calorimeter", "muon spectrometer",
    "timing layer", "vertex detector", "forward calorimeter",
]
TECHNOLOGIES = [
    "monolithic active pixel sensors", "hybrid pixel sensors", "LGAD sensors",
    "3D silicon sensors", "scintillating fibres", "silicon photomultipliers",
    "resistive plate chambers", "micromegas", "lead tungstate crystals",
    "liquid argon cells",
]
FACILITIES = [
    "a future circular electron-positron collider", "a high-luminosity hadron collider",
    "a muon collider", "a fixed-target experiment", "an electron-ion collider",
]
STUDIES = [
    "Performance study", "Design optimisation", "Test-beam characterisation",
    "Simulation study", "Material budget optimisation", "Layout comparison",
]


@dataclass
class Topic:
    study: str
    subsystem: str
    technology: str
    facility: str
    title: str
    keywords: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def draw_topic(rng: np.random.Generator) -> Topic:
    study = str(rng.choice(STUDIES))
    subsystem = str(rng.choice(SUBSYSTEMS))
    technology = str(rng.choice(TECHNOLOGIES))
    facility = str(rng.choice(FACILITIES))
    title = f"{study} of a {subsystem} based on {technology} for {facility}"
    keywords = [subsystem, technology, study.lower()]
    return Topic(study, subsystem, technology, facility, title, keywords)

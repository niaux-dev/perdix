"""Offline template grammar. Deterministic; used for tests and CI."""

from __future__ import annotations

import numpy as np

from perdix.text.blocks import TextBlock
from perdix.text.providers.base import TextProvider

INTRO = [
    "Future collider experiments place stringent requirements on the {subsystem}.",
    "The {subsystem} is a key element of the detector concept for {facility}.",
    "Recent progress in {technology} opens new options for the {subsystem}.",
    "The physics programme at {facility} requires excellent performance of the {subsystem}.",
]
INTRO2 = [
    "In this note we evaluate a layout based on {technology} and quantify its expected performance.",
    "We describe the layout, the simulation set-up and the main performance figures.",
    "This study compares several configurations and identifies the main trade-offs.",
]
CONCL = [
    "The {subsystem} based on {technology} meets the main requirements for {facility}.",
    "The results show that {technology} are a viable option for the {subsystem}.",
    "Further optimisation of the layout is foreseen in the next design iteration.",
    "The study will be extended with a full simulation of the {subsystem}.",
]


def _unit(u: str) -> str:
    return f" {u}" if u else ""


class TemplateProvider(TextProvider):
    name = "template"

    def write(self, brief: dict, rng: np.random.Generator) -> list[TextBlock]:
        t = brief["topic"]
        pick = lambda xs: str(rng.choice(xs)).format(**t)  # noqa: E731
        blocks = [TextBlock("title", t["title"])]

        abstract = (f"We present a {t['study'].lower()} of a {t['subsystem']} based on "
                    f"{t['technology']}, designed for {t['facility']}.")
        if brief["figures"]:
            f = brief["figures"][0]
            s = f["series"][0]
            abstract += (f" For {s['name']}, the {f['y']['name']} changes from {s['y_first']}"
                         f"{_unit(f['y']['unit'])} to {s['y_last']}{_unit(f['y']['unit'])} over the studied"
                         f" range of {f['x']['name']}.")
        blocks.append(TextBlock("abstract", abstract))

        blocks.append(TextBlock("section", "Introduction"))
        blocks.append(TextBlock("paragraph", f"{pick(INTRO)} {pick(INTRO2)}"))

        if brief["tables"]:
            blocks.append(TextBlock("section", "Detector layout"))
        for tab in brief["tables"]:
            cols = ", ".join(tab["columns"][:-1]) + (" and " if len(tab["columns"]) > 1 else "") + tab["columns"][-1]
            blocks.append(TextBlock("paragraph",
                f"Table {{ref:{tab['id']}}} summarises the {cols} for the {tab['n_rows']} entries of the layout,"
                f" from {tab['first_row'][0]} to {tab['last_row'][0]}."))
            blocks.append(TextBlock("caption",
                f"Main parameters of the {t['subsystem']} layout, listed per {tab['row_label'].lower()}.",
                target=tab["id"]))

        if brief["figures"]:
            blocks.append(TextBlock("section", "Results"))
        for f in brief["figures"]:
            names = [s["name"] for s in f["series"]]
            who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
            text = (f"Figure {{ref:{f['id']}}} shows the {f['y']['name']} as a function of the"
                    f" {f['x']['name']} for {who}.")
            for s in f["series"]:
                text += (f" For {s['name']}, it changes from {s['y_first']}{_unit(f['y']['unit'])} at"
                         f" {s['x_first']}{_unit(f['x']['unit'])} to {s['y_last']}{_unit(f['y']['unit'])}"
                         f" at {s['x_last']}{_unit(f['x']['unit'])}.")
            blocks.append(TextBlock("paragraph", text))
            blocks.append(TextBlock("caption",
                f"{f['y']['name'].capitalize()} versus {f['x']['name']} for {who}.", target=f["id"]))

        blocks.append(TextBlock("section", "Conclusions"))
        c1, c2 = rng.choice(len(CONCL), size=2, replace=False)
        blocks.append(TextBlock("paragraph", f"{CONCL[c1].format(**t)} {CONCL[c2].format(**t)}"))
        return blocks

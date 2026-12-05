"""Checks every plot kind must pass. Each tests/test_plot_<kind>.py calls check_plot_kind."""

from __future__ import annotations

import csv
import json
import os
import shutil
from pathlib import Path

import numpy as np

from perdix.config import Config
from perdix.generate import generate
from perdix.items import generate_plot
from perdix.plots.registry import get_plot_generator
from perdix.rng import Streams
from perdix.truth.manifest import to_jsonable

FACT_KEYS = {"id", "kind", "subject", "statements", "abstract", "caption", "quoted"}

# CI sets PERDIX_GALLERY_DIR; the first GALLERY_EXAMPLES bundles each kind's test checked are
# copied there, and the Pages workflow builds the gallery site from them (tools/build_gallery.py).
GALLERY_EXAMPLES = 5


def export_to_gallery(category: str, kind: str, bundles: list[Path], test: str) -> None:
    root = os.environ.get("PERDIX_GALLERY_DIR")
    if not root:
        return
    dest = Path(root) / category / kind
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    for b in bundles[:GALLERY_EXAMPLES]:
        shutil.copytree(b, dest / b.name)
    (dest / "source.json").write_text(json.dumps(
        {"test": test, "examples": [b.name for b in bundles[:GALLERY_EXAMPLES]]}, indent=2) + "\n")


def load_data(path: Path) -> dict:
    if path.suffix == ".csv":
        with path.open() as fh:
            rows = list(csv.reader(fh))
        return {name: np.array([float(r[i]) for r in rows[1:]]) for i, name in enumerate(rows[0])}
    return json.loads(path.read_text())


def check_plot_kind(kind: str, tmp_path: Path, seeds=range(8)) -> list[tuple]:
    """Generic checks; returns [(spec, data, facts)] for kind-specific checks."""
    gen = get_plot_generator(kind)
    out, bundles = [], []
    for seed in seeds:
        bundle = generate_plot(seed, kind, tmp_path / f"s{seed}")
        bundles.append(bundle)
        fig = json.loads((bundle / "truth.json").read_text())["figure"]
        assert fig["kind"] == kind
        assert fig["data"].endswith("." + gen.file_format)
        assert (bundle / fig["files"]["vector"]).read_bytes()[:5] == b"%PDF-"
        assert (bundle / fig["files"]["raster"]).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

        # the saved data is exactly what the generator produced
        spec, data = gen.make("fig01", Streams(seed).get("fig01/data"))
        saved = load_data(bundle / fig["data"])
        if gen.file_format == "csv":
            saved = {k: v.tolist() for k, v in saved.items()}
        assert saved == json.loads(json.dumps(to_jsonable(data)))
        assert json.loads((bundle / fig["spec"]).read_text()) == json.loads(json.dumps(spec.to_dict()))

        facts = gen.facts(spec, data)
        assert FACT_KEYS <= set(facts)
        text = " ".join(facts["statements"])
        for q in facts["quoted"]:
            assert q in text, f"{q} not quoted in {text!r}"
        assert facts["caption"] and facts["abstract"] and facts["subject"]
        out.append((spec, data, facts))

    # same seed -> identical bytes
    a = generate_plot(3, kind, tmp_path / "det_a")
    b = generate_plot(3, kind, tmp_path / "det_b")
    for rel in ("specs/fig01.json", f"data/fig01.{gen.file_format}", "figures/fig01.png"):
        assert (a / rel).read_bytes() == (b / rel).read_bytes(), rel

    # works inside a paper, and the text quotes its numbers
    paper = generate(5, Config(figures={kind: 1}, tables=0, build_pdf=False), tmp_path / "paper")
    text = (paper / "text" / "paper.txt").read_text()
    spec, data = gen.make("fig01", Streams(5).get("fig01/data"))
    for q in gen.facts(spec, data)["quoted"]:
        assert q in text
    assert "Figure 1" in text

    # every check above passed: these bundles are the kind's gallery examples
    export_to_gallery("plots", kind, bundles, f"tests/test_plot_{kind}.py")
    return out

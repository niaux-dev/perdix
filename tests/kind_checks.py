"""Checks every plot kind must pass. Each tests/test_plot_<kind>.py calls check_plot_kind."""

from __future__ import annotations

import csv
import json
import os
import shutil
from pathlib import Path

import mneme
import numpy as np

from perdix.config import Config
from perdix.generate import generate
from perdix.items import generate_plot, generate_table
from perdix.plots.registry import get_plot_generator
from perdix.rng import Streams
from perdix.tables.registry import get_table_generator
from perdix.truth.manifest import to_jsonable
from perdix.truth.to_mneme import plot_content

FACT_KEYS = {"id", "kind", "subject", "statements", "abstract", "caption", "quoted"}

# CI sets PERDIX_GALLERY_DIR; the first GALLERY_EXAMPLES bundles each kind's test checked are
# copied there, and the Pages workflow builds the gallery site from them (tools/build_gallery.py).
# Matplotlib (the default style) goes to <dir>/<category>/<kind>/, every other figure style to
# <dir>/styles/<style>/<category>/<kind>/ (the root and paw CI jobs upload their own folders).
GALLERY_EXAMPLES = 5
DEFAULT_STYLE = "matplotlib"


def export_to_gallery(category: str, kind: str, bundles: list[Path], test: str,
                      style: str = DEFAULT_STYLE) -> None:
    root = os.environ.get("PERDIX_GALLERY_DIR")
    if not root:
        return
    base = Path(root) if style == DEFAULT_STYLE else Path(root) / "styles" / style
    dest = base / category / kind
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    for b in bundles[:GALLERY_EXAMPLES]:
        shutil.copytree(b, dest / b.name)
    (dest / "source.json").write_text(json.dumps(
        {"test": test, "style": style, "examples": [b.name for b in bundles[:GALLERY_EXAMPLES]]},
        indent=2) + "\n")


def load_data(path: Path) -> dict:
    if path.suffix == ".csv":
        with path.open() as fh:
            rows = list(csv.reader(fh))
        return {name: np.array([float(r[i]) for r in rows[1:]]) for i, name in enumerate(rows[0])}
    return json.loads(path.read_text())


def check_mneme_item(bundle: Path, fig: dict, spec, data, seed: int) -> mneme.Item:
    """The figure's Mneme item verifies, holds exactly the converted truth, and says where it came from."""
    item = mneme.read(bundle / fig["mneme"]["file"])          # verifies id, plot rules and record
    assert item.id == fig["mneme"]["id"]
    desc, cols = plot_content(spec, data)
    assert item.description == desc.to_dict()
    assert item.data == mneme.plot.normalise_data(cols)
    used = set(item.data["series"])
    assert used == set(range(len(item.description["series"]))), "every Mneme series has rows"
    core = item.record["core"]
    assert core["stage"] == "generated" and core["producer"]["tool"] == "perdix"
    src = core["sources"][0]
    assert src["kind"] == "generator" and src["seed"] == seed
    assert src["locator"] == {"bundle": bundle.name, "figure": fig["id"], "number": fig["number"]}
    assert item.record["labels"]["confidentiality"] == {"level": "open", "groups": []}
    rendered = {link["target"] for link in item.record["labels"]["links"] if link["rel"] == "rendered_as"}
    assert rendered == {f"{bundle.name}/{f}" for f in fig["files"].values()}
    big = item.n_cells > mneme.item.JSON_MAX_CELLS
    assert fig["mneme"]["file"].endswith(".mneme.parquet" if big else ".mneme.json")
    return item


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

        check_mneme_item(bundle, fig, spec, data, seed)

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


def check_table_kind(kind: str, tmp_path: Path, seeds=range(8)) -> list:
    """Generic checks for a table kind; returns [TableSpec] for kind-specific checks.

    Builds the cropped PDF + PNG when latexmk and pdftoppm are there (CI's latex job), and
    only then exports the bundles to the gallery (it shows the PNGs)."""
    gen = get_table_generator(kind)
    build = bool(shutil.which("latexmk") and shutil.which("pdftoppm"))
    out, bundles = [], []
    for seed in seeds:
        bundle = generate_table(seed, tmp_path / f"s{seed}", kind=kind, build=build)
        bundles.append(bundle)
        truth = json.loads((bundle / "truth.json").read_text())
        tab_entry = truth["table"]
        assert truth["schema"] == "perdix/table/1" and tab_entry["kind"] == kind

        # the saved truth is exactly what the generator produced
        tab = gen.make("tab01", Streams(seed).get("tab01/data"))
        with (bundle / tab_entry["data"]).open() as fh:
            rows = list(csv.reader(fh))
        assert rows[0] == [c.header for c in tab.columns]
        assert rows[1:] == tab.cells
        assert json.loads((bundle / tab_entry["spec"]).read_text()) == json.loads(json.dumps(tab.to_dict()))
        latex = (bundle / tab_entry["latex"]).read_text()
        for row in tab.cells:
            assert row[0] in latex
        if build:
            files = tab_entry["files"]
            assert (bundle / files["vector"]).read_bytes()[:5] == b"%PDF-"
            assert (bundle / files["raster"]).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
        out.append(tab)

    # same seed -> identical truth
    a = generate_table(3, tmp_path / "det_a", kind=kind, build=False)
    b = generate_table(3, tmp_path / "det_b", kind=kind, build=False)
    for rel in ("data/tab01.csv", "specs/tab01.json", "latex/tables/tab01.tex"):
        assert (a / rel).read_bytes() == (b / rel).read_bytes(), rel

    if build:
        export_to_gallery("tables", kind, bundles, f"tests/test_table_{kind}.py")
    return out


def check_binning(spec, edges, axis: str = "x") -> str:
    """Histogram bins agree with the binning flag (extra.<axis>_binning, absent = equal) and the
    axis scale; returns the binning."""
    edges = np.asarray(edges, dtype=float)
    a = getattr(spec, axis) if axis in ("x", "y") else None
    binning = spec.extra.get(f"{axis}_binning", "equal")
    assert np.all(np.diff(edges) > 0)
    if a is not None:
        assert a.lim == [float(edges[0]), float(edges[-1])] or a.lim[0] <= edges[0] and edges[-1] <= a.lim[1]
    if binning == "equal":
        w = np.log10(edges) if a is not None and a.scale == "log" else edges
        assert np.allclose(np.diff(w), w[1] - w[0], rtol=1e-2)  # edges are rounded
    elif binning == "log":
        assert a is None or a.scale == "log"
        assert np.allclose(np.diff(np.log10(edges)), np.log10(edges[1] / edges[0]), rtol=1e-3)
    else:
        assert binning == "variable"
        w = np.log10(edges) if a is not None and a.scale == "log" else edges
        assert not np.allclose(np.diff(w), w[1] - w[0], rtol=1e-3), "variable bins are not all equal"
    if a is not None and a.scale == "log":
        assert edges[0] > 0
    return binning


def options_seen(kind: str, option, seeds=range(60)) -> set:
    """The values `option(spec)` takes over many seeds (data only, nothing drawn): checks that
    every axis option of a kind is actually generated."""
    gen = get_plot_generator(kind)
    return {option(gen.make("fig01", Streams(seed).get("fig01/data"))[0]) for seed in seeds}

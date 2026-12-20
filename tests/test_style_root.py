"""The `root` figure style: every plot kind drawn by real ROOT (PyROOT).

Skipped where PyROOT is not installed; CI's `root` job installs it (perdix[root]) and sets
PERDIX_REQUIRE_ROOT=1, so there a missing ROOT fails instead of skipping.
"""

from __future__ import annotations

import json
import os

import numpy as np
import pytest

if os.environ.get("PERDIX_REQUIRE_ROOT"):
    import ROOT
else:
    ROOT = pytest.importorskip("ROOT")

from kind_checks import GALLERY_EXAMPLES, check_mneme_item, export_to_gallery, load_data  # noqa: E402

from perdix.config import Config  # noqa: E402
from perdix.generate import generate  # noqa: E402
from perdix.items import generate_plot  # noqa: E402
from perdix.plots.registry import all_plot_generators, get_plot_generator  # noqa: E402
from perdix.plots.styles.root import page_stream, pdf_page_size, tlatex  # noqa: E402
from perdix.rng import Streams  # noqa: E402

KINDS = [g.kind for g in all_plot_generators() if "root" in g.styles]
FILES = {"vector": b"%PDF-", "raster": b"\x89PNG\r\n\x1a\n", "svg": b"<?xml", "root": b"root"}


def _figure(bundle):
    return json.loads((bundle / "truth.json").read_text())["figure"]


def test_every_plot_kind_can_be_drawn_by_root():
    assert KINDS == [g.kind for g in all_plot_generators()]


@pytest.mark.parametrize("kind", KINDS)
def test_root_style_files_truth_and_page(kind, tmp_path):
    gen = get_plot_generator(kind)
    bundles = []
    for seed in range(GALLERY_EXAMPLES):
        bundle = generate_plot(seed, kind, tmp_path / f"s{seed}", style="root")
        bundles.append(bundle)
        fig = _figure(bundle)
        assert fig["style"] == "root"
        assert set(fig["files"]) == set(FILES)
        for key, magic in FILES.items():
            assert (bundle / fig["files"][key]).read_bytes()[:len(magic)] == magic, key
        # the page is the figure (not ROOT's A4 sheet), and the PDF really comes from ROOT
        pdf = bundle / fig["files"]["vector"]
        spec, data = gen.make("fig01", Streams(seed).get("fig01/data"))
        w, h = pdf_page_size(pdf)
        assert abs(w - spec.figsize[0] * 72) < 2 and abs(h - spec.figsize[1] * 72) < 2, (w, h)
        assert b"/Creator (ROOT Version" in pdf.read_bytes()
        assert page_stream(pdf)
        # truth is style independent: same data, same Mneme item, the extra files linked
        assert load_data(bundle / fig["data"]) is not None
        check_mneme_item(bundle, fig, spec, data, seed)
    mpl = _figure(generate_plot(0, kind, tmp_path / "mpl"))
    assert mpl["mneme"]["id"] == _figure(tmp_path / "s0" / f"plot_{kind}_000000")["mneme"]["id"]
    # every check above passed: these bundles are the kind's root examples in the gallery
    export_to_gallery("plots", kind, bundles, "tests/test_style_root.py", style="root")


@pytest.mark.parametrize("kind", KINDS)
def test_root_style_is_deterministic(kind, tmp_path):
    a = generate_plot(3, kind, tmp_path / "a", style="root")
    b = generate_plot(3, kind, tmp_path / "b", style="root")
    for rel in _figure(a)["files"].values():
        assert (a / rel).read_bytes() == (b / rel).read_bytes(), rel


def _root_objects(bundle) -> dict:
    f = ROOT.TFile.Open(str(bundle / _figure(bundle)["files"]["root"]))
    objs = {k.GetName(): k.ReadObj() for k in f.GetListOfKeys()}
    f.Close()
    return objs


def _graph_xy(g):
    n = g.GetN()
    return np.array([g.GetPointX(i) for i in range(n)]), np.array([g.GetPointY(i) for i in range(n)])


def test_root_file_holds_the_drawn_numbers(tmp_path):
    """The objects in the .root file carry exactly the generated numbers."""
    b = generate_plot(4, "hist1d", tmp_path, style="root")
    _, data = get_plot_generator("hist1d").make("fig01", Streams(4).get("fig01/data"))
    objs = _root_objects(b)
    assert "canvas" in objs
    h = objs["hist"]
    assert [h.GetBinContent(i + 1) for i in range(h.GetNbinsX())] == list(map(float, data["counts"]))
    assert [h.GetXaxis().GetBinLowEdge(i + 1) for i in range(h.GetNbinsX() + 1)] == list(map(float, data["edges"]))

    b = generate_plot(4, "markers", tmp_path, style="root")
    spec, data = get_plot_generator("markers").make("fig01", Streams(4).get("fig01/data"))
    objs = _root_objects(b)
    for i, s in enumerate(spec.series):
        g = objs[f"series_{i}"]
        x, y = _graph_xy(g)
        assert np.array_equal(x, data["x"]) and np.array_equal(y, data[s.name])
        assert [g.GetErrorY(k) for k in range(g.GetN())] == list(map(float, data[f"{s.name}:yerr"]))

    b = generate_plot(4, "hist_stacked", tmp_path, style="root")
    _, data = get_plot_generator("hist_stacked").make("fig01", Streams(4).get("fig01/data"))
    objs = _root_objects(b)
    for i, counts in enumerate(data["components"].values()):
        h = objs[f"component_{i}"]
        assert [h.GetBinContent(k + 1) for k in range(h.GetNbinsX())] == list(map(float, counts))


@pytest.mark.parametrize("kind", ["ratio", "multipanel"])
def test_root_pads_share_the_log_x_axis(kind, tmp_path):
    """Kinds that split the canvas set the log x axis on every pad."""
    gen = get_plot_generator(kind)
    seed = next(s for s in range(100)
                if gen.make("fig01", Streams(s).get("fig01/data"))[0].x.scale == "log")
    canvas = _root_objects(generate_plot(seed, kind, tmp_path, style="root"))["canvas"]
    pads = [p for p in canvas.GetListOfPrimitives() if p.InheritsFrom("TPad")]
    assert len(pads) >= 2
    assert all(p.GetLogx() == 1 for p in pads)


def test_paper_with_root_figures(tmp_path):
    cfg = Config(figures={"hist1d": 1, "line": 1}, figure_style="root", build_pdf=False)
    paper = generate(5, cfg, tmp_path)
    manifest = json.loads((paper / "manifest.json").read_text())
    figs = manifest["figures"]
    assert [f["style"] for f in figs] == ["root", "root"]
    for f in figs:
        assert (paper / f["files"]["root"]).exists()


def test_tlatex_labels():
    assert tlatex("V_bias [V]") == "V_{bias} [V]"
    assert tlatex("fit (±1σ uncertainty)") == "fit (#pm1#sigma uncertainty)"
    assert tlatex("sigma(pT)/pT [%]") == "sigma(pT)/pT [%]"

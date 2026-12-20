"""The `paw` figure style: figures drawn by real PAW (CERNLIB).

PAW comes from `pawX11` on PATH or from Docker/Podman with the jeffersonlab/cernlib image
(see perdix.plots.styles.paw.runner). Pulling that image takes a while, so these tests run
only where `pawX11` is on PATH, or with PERDIX_PAW_TESTS=1. CI's `paw` job sets
PERDIX_REQUIRE_PAW=1, so there a missing PAW fails instead of skipping. The label tests
at the end need no PAW.
"""

from __future__ import annotations

import json
import os
import re
import shutil

import numpy as np
import pytest

from kind_checks import GALLERY_EXAMPLES, check_mneme_item, export_to_gallery, load_data

from perdix.config import Config
from perdix.generate import generate
from perdix.items import generate_plot
from perdix.plots.registry import all_plot_generators, get_plot_generator
from perdix.plots.styles.paw import fmt, paw_text, pdf_page_size
from perdix.plots.styles.paw.runner import available
from perdix.rng import Streams

REQUIRE = bool(os.environ.get("PERDIX_REQUIRE_PAW"))
RUN = REQUIRE or bool(os.environ.get("PERDIX_PAW_TESTS")) or bool(shutil.which("pawX11"))
needs_paw = pytest.mark.skipif(not RUN, reason="PAW tests: set PERDIX_PAW_TESTS=1 (Docker) or put pawX11 on PATH")

KINDS = [g.kind for g in all_plot_generators() if "paw" in g.styles]
FILES = {"vector": b"%PDF-", "raster": b"\x89PNG\r\n\x1a\n", "eps": b"%!PS-Adobe", "kumac": b"macro "}


def _figure(bundle):
    return json.loads((bundle / "truth.json").read_text())["figure"]


def test_paw_is_available_where_required():
    if REQUIRE:
        assert available(), "PERDIX_REQUIRE_PAW is set but neither pawX11 nor Docker/Podman is here"


def test_paw_draws_every_kind():
    from perdix.plots.styles.paw import DRAWERS, _load_drawers
    _load_drawers()
    every = {g.kind for g in all_plot_generators()}
    assert set(KINDS) == every
    assert set(DRAWERS) == every


def test_paw_error_messages_are_caught():
    """PAW carries on after a bad command (an ambiguous abbreviation such as PL, an unknown
    IGSET option), leaving a figure without that part: the style treats those as errors."""
    from perdix.plots.styles.paw import _PAW_ERROR
    for line in [" *** Ambiguous command pl. Possible commands are :",
                 " ***** ERROR in IGSET : Unavailable option", " *** Unknown command: hplo"]:
        assert _PAW_ERROR.search(line), line
    assert not _PAW_ERROR.search(' *** No default PAWLOGON file "/root/.pawlogon.kumac" found')


@needs_paw
@pytest.mark.parametrize("kind", KINDS)
def test_paw_style_files_truth_and_page(kind, tmp_path):
    gen = get_plot_generator(kind)
    bundles = []
    for seed in range(GALLERY_EXAMPLES):
        bundle = generate_plot(seed, kind, tmp_path / f"s{seed}", style="paw")
        bundles.append(bundle)
        fig = _figure(bundle)
        assert fig["style"] == "paw"
        assert set(fig["files"]) == set(FILES)
        for key, magic in FILES.items():
            assert (bundle / fig["files"][key]).read_bytes()[:len(magic)] == magic, key
        # the PostScript really comes from PAW (HIGZ) and the page is the figure
        eps = (bundle / fig["files"]["eps"]).read_bytes()
        assert b"%%Creator: HIGZ" in eps
        spec, data = gen.make("fig01", Streams(seed).get("fig01/data"))
        w, h = pdf_page_size(bundle / fig["files"]["vector"])
        assert abs(w - spec.figsize[0] * 72) < 2 and abs(h - spec.figsize[1] * 72) < 2, (w, h)
        assert load_data(bundle / fig["data"]) is not None
        check_mneme_item(bundle, fig, spec, data, seed)
    mpl = _figure(generate_plot(0, kind, tmp_path / "mpl"))
    assert mpl["mneme"]["id"] == _figure(tmp_path / "s0" / f"plot_{kind}_000000")["mneme"]["id"]
    # every check above passed: these bundles are the kind's paw examples in the gallery
    export_to_gallery("plots", kind, bundles, "tests/test_style_paw.py", style="paw")


@needs_paw
@pytest.mark.parametrize("kind", KINDS)
def test_paw_style_is_deterministic(kind, tmp_path):
    a = generate_plot(3, kind, tmp_path / "a", style="paw")
    b = generate_plot(3, kind, tmp_path / "b", style="paw")
    for rel in _figure(a)["files"].values():
        assert (a / rel).read_bytes() == (b / rel).read_bytes(), rel


def _vectors(kumac: str) -> dict[str, list[float]]:
    """Vectors the macro fills with VECTOR/INPUT, by name."""
    out: dict[str, list[float]] = {}
    for name, vals in re.findall(r"vector/input (\w+)\(\d+:\d+\) ([^\n]*)", kumac):
        out.setdefault(name, []).extend(float(v) for v in vals.split())
    return out


@needs_paw
def test_macro_holds_the_drawn_numbers(tmp_path):
    """The KUMAC macro next to the figure carries the generated numbers (in PAW's float32)."""
    b = generate_plot(4, "hist1d", tmp_path, style="paw")
    _, data = get_plot_generator("hist1d").make("fig01", Streams(4).get("fig01/data"))
    vecs = _vectors((b / _figure(b)["files"]["kumac"]).read_text())
    counts = next(v for k, v in vecs.items() if k.startswith("c"))
    assert counts == list(map(float, np.float32(data["counts"])))

    b = generate_plot(4, "markers", tmp_path, style="paw")
    spec, data = get_plot_generator("markers").make("fig01", Streams(4).get("fig01/data"))
    vecs = _vectors((b / _figure(b)["files"]["kumac"]).read_text())
    ys = [v for k, v in vecs.items() if re.fullmatch(r"y\d+", k)]
    for s, y in zip(spec.series, ys):
        assert np.array_equal(np.float32(y), np.float32(data[s.name]))


@needs_paw
def test_hist2d_macro_holds_the_counts(tmp_path):
    """hist2d with equal bins: a 2D histogram filled from one vector, x running fastest."""
    gen = get_plot_generator("hist2d")
    for seed in range(12):
        b = generate_plot(seed, "hist2d", tmp_path / f"s{seed}", style="paw")
        if _figure(b)["style_choices"]["drawn_as"] != "histogram":
            continue
        _, data = gen.make("fig01", Streams(seed).get("fig01/data"))
        vecs = _vectors((b / _figure(b)["files"]["kumac"]).read_text())
        counts = next(v for k, v in vecs.items() if k.startswith("c"))
        assert counts == list(map(float, np.asarray(data["counts"]).T.ravel()))
        return
    pytest.fail("seeds 0-11 gave no hist2d drawn as a histogram")


@needs_paw
@pytest.mark.parametrize("kind", ["hist_stacked", "profile", "ratio", "bar"])
def test_superimposed_histograms_share_the_scale(kind, tmp_path):
    """A histogram drawn with option 'S' gets its own scale in PAW unless its minimum and
    maximum are set: every plotted histogram has both, with the same values."""
    for seed in range(4):
        b = generate_plot(seed, kind, tmp_path / f"s{seed}", style="paw")
        kumac = (b / _figure(b)["files"]["kumac"]).read_text()
        plotted = set(re.findall(r"histogram/plot (\d+)", kumac))
        mins = dict(re.findall(r"histogram/set/minimum (\d+) (\S+)", kumac))
        maxs = dict(re.findall(r"histogram/set/maximum (\d+) (\S+)", kumac))
        assert plotted <= set(mins) and plotted <= set(maxs), (seed, plotted, mins)
        if kind != "ratio" and plotted:    # (horizontal bars are fill areas, no histograms)
            assert len({mins[h] for h in plotted}) == 1 and len({maxs[h] for h in plotted}) == 1


@needs_paw
def test_stacked_macro_adds_the_components(tmp_path):
    """hist_stacked: components booked as they are and summed by PAW (HISTOGRAM/OPERATIONS/ADD)."""
    b = generate_plot(2, "hist_stacked", tmp_path, style="paw")
    _, data = get_plot_generator("hist_stacked").make("fig01", Streams(2).get("fig01/data"))
    kumac = (b / _figure(b)["files"]["kumac"]).read_text()
    vecs = _vectors(kumac)
    counts = [v for k, v in vecs.items() if k.startswith("c")]
    assert counts == [list(map(float, c)) for c in data["components"].values()]
    assert kumac.count("histogram/operations/add") == len(data["components"]) - 1


@needs_paw
def test_software_font_is_stroked_and_postscript_font_is_text(tmp_path):
    """HIGZ software fonts draw text as lines (no fonts in the PDF); PostScript fonts don't."""
    seen = set()
    for seed in range(40):
        b = generate_plot(seed, "line", tmp_path / f"s{seed}", style="paw")
        fig = _figure(b)
        software = fig["style_choices"]["font"] == "software"
        if software in seen:
            continue
        seen.add(software)
        pdf = (b / fig["files"]["vector"]).read_bytes()
        assert (b"/Font" in pdf) is (not software), fig["style_choices"]["font"]
        if len(seen) == 2:
            return
    pytest.fail("seeds 0-39 did not give both font kinds")


@needs_paw
def test_paper_with_paw_figures(tmp_path):
    cfg = Config(figures={"hist1d": 1, "line": 1}, figure_style="paw", build_pdf=False)
    paper = generate(5, cfg, tmp_path)
    figs = json.loads((paper / "manifest.json").read_text())["figures"]
    assert [f["style"] for f in figs] == ["paw", "paw"]
    for f in figs:
        assert (paper / f["files"]["kumac"]).exists()


def test_paw_labels():
    assert paw_text("Q [ke]", software=True) == "Q (ke)"
    assert paw_text("V_bias [V]", software=True) == "V?bias! (V)"
    assert paw_text("sigma(pT)/pT [%]", software=True) == "sigma(pT)/pT (percent)"
    assert paw_text("sigma(pT)/pT [%]", software=False) == "sigma(pT)/pT (%)"
    assert paw_text("<sigma(E)/E [%]>", software=True) == "mean sigma(E)/E (percent)"
    assert paw_text("fit (±1σ)", software=True) == "fit (+-1[s!)"
    assert paw_text("it's", software=True) == "it''s"


def test_kumac_numbers_are_float32():
    assert fmt(0.1) == "0.1"
    assert fmt(200000) == "200000"
    assert fmt(1e-7) == "1e-07"
    assert np.float32(fmt(1 / 3)) == np.float32(1 / 3)

"""The gallery site builder (tools/build_gallery.py) works on what the kind checks export."""

import importlib.util
import json
from pathlib import Path

import mneme
import pytest

from kind_checks import GALLERY_EXAMPLES, export_to_gallery
from perdix.items import generate_plot
from perdix.plots.registry import all_plot_generators
from perdix.tables.registry import TABLE_GENERATORS

ROOT = Path(__file__).resolve().parent.parent


def _builder():
    spec = importlib.util.spec_from_file_location("build_gallery", ROOT / "tools" / "build_gallery.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_gallery_site(tmp_path, monkeypatch):
    gallery = tmp_path / "gallery"
    monkeypatch.setenv("PERDIX_GALLERY_DIR", str(gallery))
    bundles = [generate_plot(s, "line", tmp_path / "b") for s in range(GALLERY_EXAMPLES + 2)]
    export_to_gallery("plots", "line", bundles, "tests/test_plot_line.py")
    src = json.loads((gallery / "plots" / "line" / "source.json").read_text())
    assert len(src["examples"]) == GALLERY_EXAMPLES

    index = _builder().build(gallery, tmp_path / "site", commit="0123456789abcdef")
    page = index.read_text()
    for g in all_plot_generators():  # every registered kind is listed, with or without examples
        assert f'id="plots-{g.kind}"' in page
    # each plot example is a Polyidus flip card with its Mneme record on the back
    assert page.count('<article class="pcard"') == GALLERY_EXAMPLES
    assert page.count('class="pcard-flip"') == 2 * GALLERY_EXAMPLES
    assert page.count('<symbol id="polyidus-icon"') == 1 and page.count("is-flipped") >= 1
    for b in bundles[:GALLERY_EXAMPLES]:
        assert f'data-id="{mneme.read(next((b / "mneme").glob("fig01.mneme.*"))).id}"' in page
    assert 'href="examples/plots/line/plot_line_000000/figures/fig01.png"' in page  # rendered_as link
    assert 'href="examples/plots/line/plot_line_000000/mneme/fig01.mneme.' in page
    assert "tests/test_plot_line.py" in page and "0123456" in page
    assert page.count('<div class="logo ') == 2 and page.count("<svg ") >= 2  # logo inlined
    site = index.parent
    assert (site / "assets" / "perdix-icon.svg").exists()
    png = site / "examples/plots/line/plot_line_000000/figures/fig01.png"
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_no_export_without_env(tmp_path, monkeypatch):
    monkeypatch.delenv("PERDIX_GALLERY_DIR", raising=False)
    export_to_gallery("plots", "line", [generate_plot(0, "line", tmp_path)], "x")
    assert not (tmp_path / "plots").exists()


def test_strict_build_needs_every_kind(tmp_path, monkeypatch):
    gallery = tmp_path / "gallery"
    monkeypatch.setenv("PERDIX_GALLERY_DIR", str(gallery))
    bundles = [generate_plot(s, "line", tmp_path / "b") for s in range(GALLERY_EXAMPLES)]
    export_to_gallery("plots", "line", bundles, "tests/test_plot_line.py")
    with pytest.raises(SystemExit, match="plots/scatter"):
        _builder().build(gallery, tmp_path / "site", strict=True)


def test_every_generator_has_a_gallery_test():
    """Each registered kind has its own test file that runs the generic check (and so exports)."""
    builder = _builder()
    assert builder.EXAMPLES == GALLERY_EXAMPLES
    expected = [(f"test_plot_{g.kind}.py", f'check_plot_kind("{g.kind}"') for g in all_plot_generators()]
    expected += [(f"test_table_{k}.py", f'check_table_kind("{k}"') for k in TABLE_GENERATORS]
    for name, call in expected:
        path = ROOT / "tests" / name
        assert path.exists(), f"missing {name}"
        assert call in path.read_text(), f"{name} does not call {call})"

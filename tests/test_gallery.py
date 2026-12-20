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


def _fake_style_export(bundles, gallery, style, kind="line"):
    """Export matplotlib bundles as if a style test had written them (no ROOT/PAW needed)."""
    export_to_gallery("plots", kind, bundles, f"tests/test_style_{style}.py", style=style)
    src = gallery / "styles" / style / "plots" / kind / "source.json"
    assert json.loads(src.read_text())["style"] == style


def test_gallery_style_panels(tmp_path, monkeypatch):
    """Kinds with examples in several styles get one panel per style, switched by the chips and
    by the page-wide switch; styles without examples are shown but not switchable."""
    gallery = tmp_path / "gallery"
    monkeypatch.setenv("PERDIX_GALLERY_DIR", str(gallery))
    bundles = [generate_plot(s, "line", tmp_path / "b") for s in range(GALLERY_EXAMPLES)]
    export_to_gallery("plots", "line", bundles, "tests/test_plot_line.py")
    _fake_style_export(bundles, gallery, "root")
    _fake_style_export(bundles, gallery, "paw")

    builder = _builder()
    index = builder.build(gallery, tmp_path / "site")
    page = index.read_text()
    line = page[page.index('id="plots-line"'):page.index('id="plots-markers"')]
    for style in ("matplotlib", "root", "paw"):
        assert f'<div class="panel" data-style="{style}"' in line
        assert f'class="chip style" data-style="{style}"' in line
    assert line.count(" hidden>") == 2  # matplotlib shown first
    assert line.index('data-style="matplotlib"') < line.index('data-style="root"') < line.index('data-style="paw"')
    assert "tests/test_style_root.py" in line and "tests/test_style_paw.py" in line
    assert page.count('<article class="pcard"') == 3 * GALLERY_EXAMPLES
    for style in ("root", "paw"):
        assert f'href="examples/{style}/plots/line/plot_line_000000/figures/fig01.png"' in page
        assert (index.parent / f"examples/{style}/plots/line/plot_line_000000/figures/fig01.png").exists()
    # page-wide switch with the number of kinds per style, and the script that drives it
    sw = page[page.index('<div class="switch"'):]
    for style, title in (("matplotlib", "matplotlib"), ("root", "ROOT"), ("paw", "PAW")):
        assert f'data-style="{style}" aria-pressed="{str(style == "matplotlib").lower()}">{title} <span>1</span>' in sw
    assert "URLSearchParams" in page
    # a kind with only matplotlib examples: its root chip is shown, without a panel or a button
    hist = page[page.index('id="plots-hist1d"'):]
    hist = hist[:hist.index("</article>")]
    assert 'class="chip style"' not in hist and 'class="chip nodata"' in hist

    # strict: required styles must cover every kind that declares them
    with pytest.raises(SystemExit, match=r"plots/hist1d \[root\]"):
        builder.build(gallery, tmp_path / "site2", strict=True, styles=["root"])


def test_gallery_without_other_styles_has_no_switch(tmp_path, monkeypatch):
    gallery = tmp_path / "gallery"
    monkeypatch.setenv("PERDIX_GALLERY_DIR", str(gallery))
    bundles = [generate_plot(s, "line", tmp_path / "b") for s in range(GALLERY_EXAMPLES)]
    export_to_gallery("plots", "line", bundles, "tests/test_plot_line.py")
    page = _builder().build(gallery, tmp_path / "site").read_text()
    assert '<div class="switch"' not in page and 'class="chip style"' not in page

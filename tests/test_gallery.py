"""The gallery site builder (tools/build_gallery.py) works on what the kind checks export."""

import importlib.util
import json
from pathlib import Path

from kind_checks import GALLERY_EXAMPLES, export_to_gallery
from perdix.items import generate_plot
from perdix.plots.registry import all_plot_generators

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
    assert page.count('class="shot"') == GALLERY_EXAMPLES
    assert "tests/test_plot_line.py" in page and "0123456" in page
    site = index.parent
    assert (site / "assets" / "perdix-logo-light.svg").exists()
    png = site / "examples/plots/line/plot_line_000000/figures/fig01.png"
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_no_export_without_env(tmp_path, monkeypatch):
    monkeypatch.delenv("PERDIX_GALLERY_DIR", raising=False)
    export_to_gallery("plots", "line", [generate_plot(0, "line", tmp_path)], "x")
    assert not (tmp_path / "plots").exists()

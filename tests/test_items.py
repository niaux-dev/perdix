import json
import shutil
from pathlib import Path

import pytest

from perdix.config import Config
from perdix.generate import generate
from perdix.inventory import as_markdown
from perdix.items import generate_plot, generate_table
from perdix.plots.registry import all_plot_generators, get_plot_generator

ROOT = Path(__file__).resolve().parents[1]


def test_inventory_doc_is_current():
    assert (ROOT / "docs" / "generators.md").read_text() == as_markdown(), \
        "run: perdix list --markdown > docs/generators.md"


def test_registry_has_line_and_rejects_unknown():
    assert "line" in [g.kind for g in all_plot_generators()]
    with pytest.raises(KeyError):
        get_plot_generator("no_such_kind")


def test_standalone_plot_matches_paper_figure(tmp_path):
    single = generate_plot(42, "line", tmp_path / "s")
    paper = generate(42, Config(build_pdf=False), tmp_path / "p")
    truth = json.loads((single / "truth.json").read_text())
    assert truth["schema"] == "perdix/plot/1"
    for rel in ("data/fig01.csv", "specs/fig01.json"):
        assert (single / rel).read_bytes() == (paper / rel).read_bytes()
    for f in truth["figure"]["files"].values():
        assert (single / f).exists()


def test_standalone_table_truth(tmp_path):
    single = generate_table(42, tmp_path / "s", build=False)
    paper = generate(42, Config(build_pdf=False), tmp_path / "p")
    truth = json.loads((single / "truth.json").read_text())
    assert truth["schema"] == "perdix/table/1"
    assert (single / "data/tab01.csv").read_bytes() == (paper / "data/tab01.csv").read_bytes()


@pytest.mark.skipif(shutil.which("latexmk") is None, reason="needs latexmk")
def test_standalone_table_pdf(tmp_path):
    single = generate_table(7, tmp_path)
    files = json.loads((single / "truth.json").read_text())["table"]["files"]
    assert (single / files["vector"]).read_bytes()[:5] == b"%PDF-"


def test_paper_with_only_tables_or_only_figures(tmp_path):
    only_tables = generate(5, Config(figures={}, build_pdf=False), tmp_path / "t")
    assert json.loads((only_tables / "manifest.json").read_text())["figures"] == []
    only_figs = generate(5, Config(tables=0, build_pdf=False), tmp_path / "f")
    assert json.loads((only_figs / "manifest.json").read_text())["tables"] == []

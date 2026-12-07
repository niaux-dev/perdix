"""Perdix figures as Mneme items, registered in a Mneme catalogue."""

import json

import mneme
import pytest

from perdix.cli import main
from perdix.config import Config
from perdix.generate import generate
from perdix.items import generate_plot
from perdix.plots.registry import all_plot_generators
from perdix.truth.to_mneme import CONVERTERS


def test_every_plot_kind_has_a_converter():
    assert {g.kind for g in all_plot_generators()} == set(CONVERTERS)


def test_plot_registered_in_catalogue(tmp_path):
    cat_path = tmp_path / "cat.sqlite"
    bundle = generate_plot(3, "hist1d", tmp_path / "out", catalogue=cat_path)
    fig = json.loads((bundle / "truth.json").read_text())["figure"]
    with mneme.Catalogue(cat_path) as cat:
        assert len(cat) == 1
        rows = cat.search(source="perdix@3", stage="generated", kind="hist1d")
        assert [r["id"] for r in rows] == [fig["mneme"]["id"]]
        assert cat.locations(fig["mneme"]["id"]) == [str((bundle / fig["mneme"]["file"]).resolve())]
        assert cat.open(bundle / fig["mneme"]["file"]).id == fig["mneme"]["id"]


def test_same_seed_twice_keeps_one_history(tmp_path):
    cat_path = tmp_path / "cat.sqlite"
    a = generate_plot(4, "line", tmp_path / "a", catalogue=cat_path)
    b = generate_plot(4, "line", tmp_path / "b", catalogue=cat_path)
    ia = mneme.read(next((a / "mneme").iterdir()))
    ib = mneme.read(next((b / "mneme").iterdir()))
    assert ia.id == ib.id and ia.record == ib.record
    with mneme.Catalogue(cat_path) as cat:
        assert len(cat) == 1 and len(cat.locations(ia.id)) == 2


def test_id_independent_of_rendering_and_paper(tmp_path):
    single = generate_plot(42, "line", tmp_path / "s")
    paper = generate(42, Config(build_pdf=False), tmp_path / "p")
    fig1 = json.loads((single / "truth.json").read_text())["figure"]
    pfig1 = json.loads((paper / "manifest.json").read_text())["figures"][0]
    assert fig1["mneme"]["id"] == pfig1["mneme"]["id"]
    item = mneme.read(paper / pfig1["mneme"]["file"])
    assert item.record["core"]["sources"][0]["locator"]["bundle"] == paper.name


def test_source_date_epoch_gives_identical_files(tmp_path, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1796083200")
    a = generate_plot(5, "pie", tmp_path / "a")
    b = generate_plot(5, "pie", tmp_path / "b")
    fa, fb = sorted((a / "mneme").iterdir()), sorted((b / "mneme").iterdir())
    # the record names its bundle, which is the same here (same kind and seed)
    assert [f.read_bytes() for f in fa] == [f.read_bytes() for f in fb]
    assert mneme.read(fa[0]).record["core"]["created"] == "2026-12-01T00:00:00Z"


def test_large_items_are_parquet(tmp_path):
    bundle = generate_plot(1, "hist2d", tmp_path)
    fig = json.loads((bundle / "truth.json").read_text())["figure"]
    assert fig["mneme"]["file"].endswith(".mneme.parquet")
    assert (bundle / fig["mneme"]["file"]).read_bytes()[:4] == b"PAR1"


@pytest.mark.parametrize("extra", [[], ["--no-catalogue"]])
def test_cli_catalogue(tmp_path, extra, capsys):
    out = tmp_path / "out"
    assert main(["plot", "--kind", "pie", "--seed", "2", "--n", "2", "--out", str(out)] + extra) == 0
    assert main(["generate", "--seed", "2", "--no-pdf", "--out", str(out)] + extra) == 0
    cat_path = out / "catalogue.mneme.sqlite"
    if extra:
        assert not cat_path.exists()
        return
    with mneme.Catalogue(cat_path) as cat:
        assert len(cat.search(kind="pie", producer="perdix")) >= 2
        n_paper = len(json.loads((out / "paper_000002" / "manifest.json").read_text())["figures"])
        assert len(cat.search(source="perdix@2")) >= n_paper

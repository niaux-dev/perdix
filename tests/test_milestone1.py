import csv
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from perdix.config import Config
from perdix.generate import generate
from perdix.rng import Streams
from perdix.text.brief import fmt
from perdix.truth.manifest import read_manifest

NO_PDF = Config(build_pdf=False)


def test_streams_are_named_and_stable():
    a, b = Streams(7), Streams(7)
    assert np.array_equal(a.get("fig01/data").random(5), b.get("fig01/data").random(5))
    assert not np.array_equal(a.get("fig01/data").random(5), a.get("fig02/data").random(5))


def test_unknown_config_key(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("tabels: 2\n")
    with pytest.raises(ValueError):
        Config.load(p)


def test_same_seed_same_truth(tmp_path):
    m1 = read_manifest(generate(3, NO_PDF, tmp_path / "a"))
    m2 = read_manifest(generate(3, NO_PDF, tmp_path / "b"))
    assert m1["checksums"] == m2["checksums"]
    m3 = read_manifest(generate(4, NO_PDF, tmp_path / "c"))
    assert m1["checksums"] != m3["checksums"]


@pytest.mark.parametrize("seed", range(10))
def test_text_quotes_the_data(tmp_path, seed):
    bundle = generate(seed, NO_PDF, tmp_path)
    m = read_manifest(bundle)
    text = (bundle / "text" / "paper.txt").read_text()
    assert "{ref:" not in text
    for fig in m["figures"]:
        with (bundle / fig["data"]).open() as fh:
            rows = list(csv.DictReader(fh))
        spec = json.loads((bundle / fig["spec"]).read_text())
        for s in spec["series"]:
            assert fmt(float(rows[0][s["name"]])) in text
            assert fmt(float(rows[-1][s["name"]])) in text
        assert f"Figure {fig['number']}" in text
    for tab in m["tables"]:
        spec = json.loads((bundle / tab["spec"]).read_text())
        with (bundle / tab["data"]).open() as fh:
            rows = list(csv.reader(fh))
        assert rows[0] == [c["header"] for c in spec["columns"]]
        assert rows[1:] == spec["cells"]
        tex = (bundle / "latex" / "tables" / f"{tab['id']}.tex").read_text()
        for row in spec["cells"]:
            assert row[0] in tex


@pytest.mark.skipif(shutil.which("latexmk") is None, reason="needs latexmk")
def test_builds_both_pdfs(tmp_path):
    bundle = generate(42, Config(), tmp_path)
    m = read_manifest(bundle)
    for name in ("vector", "raster"):
        pdf = bundle / m["variants"][name]["pdf"]
        assert pdf.read_bytes()[:5] == b"%PDF-"

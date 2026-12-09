import numpy as np

from kind_checks import check_binning, check_plot_kind, options_seen


def test_hist1d(tmp_path):
    for spec, data, facts in check_plot_kind("hist1d", tmp_path):
        edges, counts = np.asarray(data["edges"]), np.asarray(data["counts"])
        check_binning(spec, edges)
        assert len(edges) == len(counts) + 1
        assert counts.dtype.kind == "i" and np.all(counts >= 0)
        assert counts.sum() <= spec.series[0].generator["n_generated"]   # overflow is dropped
        assert int(facts["entries"]) == counts.sum()
        assert spec.y.lim[1] >= counts.max()


def test_hist1d_binnings():
    seen = options_seen("hist1d", lambda s: (s.x.scale, s.extra.get("x_binning", "equal")))
    assert seen == {("linear", "equal"), ("linear", "variable"), ("log", "log"), ("log", "variable")}

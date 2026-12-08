import numpy as np

from kind_checks import check_binning, check_plot_kind, options_seen


def test_hist_stacked(tmp_path):
    for spec, data, facts in check_plot_kind("hist_stacked", tmp_path):
        edges = np.asarray(data["edges"])
        check_binning(spec, edges)
        comps = data["components"]
        assert 2 <= len(comps) <= 6
        assert list(comps) == [s.name for s in spec.series]          # stacking order recorded
        for counts in comps.values():
            counts = np.asarray(counts)
            assert len(counts) == len(edges) - 1
            assert counts.dtype.kind == "i" and np.all(counts >= 0)
        total = np.sum([np.asarray(c) for c in comps.values()], axis=0)
        assert spec.y.lim[1] >= total.max()
        assert int(facts["entries"]) == total.sum()
        assert abs(sum(float(c["percent"]) for c in facts["components"]) - 100.0) < 0.1 * len(comps)


def test_hist_stacked_binnings():
    seen = options_seen("hist_stacked", lambda s: (s.x.scale, s.extra.get("x_binning", "equal")))
    assert seen == {("linear", "equal"), ("linear", "variable"), ("log", "log"), ("log", "variable")}

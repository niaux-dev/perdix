import numpy as np

from kind_checks import check_binning, check_plot_kind, options_seen


def test_ratio(tmp_path):
    for spec, data, facts in check_plot_kind("ratio", tmp_path):
        edges = np.asarray(data["edges"])
        check_binning(spec, edges)
        d, p = np.asarray(data["data"]), np.asarray(data["prediction"])
        assert len(d) == len(p) == len(data["ratio"]) == len(data["ratio_err"]) == len(edges) - 1
        assert d.dtype.kind == "i" and np.all(d >= 0) and np.all(p >= 0)
        for di, pi, ri in zip(d, p, data["ratio"]):
            if pi > 0:
                assert abs(ri - di / pi) <= 1e-5 * max(1.0, ri)
            else:
                assert ri is None
        lo, hi = spec.extra["ratio_axis"]["lim"]
        assert lo <= 1.0 <= hi
        assert int(facts["data_entries"]) == d.sum()


def test_ratio_binnings():
    seen = options_seen("ratio", lambda s: (s.x.scale, s.extra.get("x_binning", "equal")))
    assert seen == {("linear", "equal"), ("linear", "variable"), ("log", "log"), ("log", "variable")}

import numpy as np

from kind_checks import check_plot_kind, options_seen


def test_markers(tmp_path):
    for spec, data, facts in check_plot_kind("markers", tmp_path):
        x = data["x"]
        assert np.all(np.diff(x) >= 0)
        assert 1 <= len(spec.series) <= 3
        lo, hi = spec.y.lim
        for s in spec.series:
            y, e = data[s.name], data[f"{s.name}:yerr"]
            assert len(y) == len(e) == len(x)
            assert np.all(e > 0)
            assert np.all((y - e >= lo) & (y + e <= hi))
        if "xerr" in data:
            assert np.all(data["xerr"] > 0)
        assert all("±" in st for st in facts["statements"])


def test_markers_axes():
    assert options_seen("markers", lambda s: (s.x.scale, s.y.scale)) == {
        ("linear", "linear"), ("log", "linear"), ("linear", "log"), ("log", "log")}

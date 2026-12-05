import numpy as np

from kind_checks import check_plot_kind


def test_line(tmp_path):
    for spec, data, facts in check_plot_kind("line", tmp_path):
        x = data["x"]
        assert np.all(np.diff(x) > 0)
        assert 1 <= len(spec.series) <= 4
        lo, hi = spec.y.lim
        for s in spec.series:
            y = data[s.name]
            assert len(y) == len(x)
            assert np.all((y >= lo) & (y <= hi))
        assert len(facts["statements"]) == len(spec.series)

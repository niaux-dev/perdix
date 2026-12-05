import numpy as np

from kind_checks import check_plot_kind


def test_twin_y(tmp_path):
    for spec, data, facts in check_plot_kind("twin_y", tmp_path):
        x, left, right = data["x"], data["left"], data["right"]
        assert len(x) == len(left) == len(right) and np.all(np.diff(x) > 0)
        assert spec.y.quantity["name"] != spec.extra["y2"]["quantity"]["name"]   # two different quantities
        lo, hi = spec.y.lim
        assert np.all((left >= lo) & (left <= hi))
        lo2, hi2 = spec.extra["y2"]["lim"]
        assert np.all((right >= lo2) & (right <= hi2))

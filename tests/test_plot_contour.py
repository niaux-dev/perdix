import numpy as np

from kind_checks import check_plot_kind, options_seen


def test_contour(tmp_path):
    for spec, data, facts in check_plot_kind("contour", tmp_path):
        x, y, z = np.asarray(data["x"]), np.asarray(data["y"]), np.asarray(data["z"])
        assert z.shape == (len(x), len(y))                       # z[ix][iy]
        assert z.min() == 0.0 and np.all(z >= 0)
        assert list(data["levels"]) == sorted(data["levels"])
        ix, iy = np.unravel_index(int(np.argmin(z)), z.shape)
        assert data["best_fit"] == [x[ix], y[iy]]
        assert np.any(z <= data["levels"][0])                     # the first region is on the grid
        assert len(data["levels"]) == len(data["level_names"]) in (2, 3)


def test_contour_axes():
    assert options_seen("contour", lambda s: (s.x.scale, s.y.scale), seeds=range(100)) == {
        ("linear", "linear"), ("log", "linear"), ("linear", "log"), ("log", "log")}

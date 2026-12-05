import numpy as np

from kind_checks import check_plot_kind


def test_matrix(tmp_path):
    types = set()
    for spec, data, facts in check_plot_kind("matrix", tmp_path, seeds=range(12)):
        m = np.asarray(data["values"], dtype=float)
        n = len(data["labels"])
        assert m.shape == (n, n) and len(set(data["labels"])) == n
        assert np.allclose(m, np.round(m, data["decimals"]))       # stored as printed
        t = spec.extra["matrix_type"]
        types.add(t)
        if t == "correlation":
            assert np.allclose(m, m.T) and np.all(np.diag(m) == 1.0) and np.all(np.abs(m) <= 1.0)
        else:
            assert np.all(m >= 0) and np.allclose(m.sum(axis=1), 1.0, atol=0.03)   # rows normalised (rounding)
    assert types == {"correlation", "confusion", "migration"}

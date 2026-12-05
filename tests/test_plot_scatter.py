import numpy as np

from kind_checks import check_plot_kind


def test_scatter(tmp_path):
    for spec, data, facts in check_plot_kind("scatter", tmp_path):
        assert 1 <= len(spec.series) <= 3
        (xlo, xhi), (ylo, yhi) = spec.x.lim, spec.y.lim
        for s in spec.series:
            x, y = np.asarray(data[f"{s.name}:x"]), np.asarray(data[f"{s.name}:y"])
            assert len(x) == len(y) == s.generator["n"]
            assert 20 <= len(x) <= 3000
            assert np.all((x >= xlo) & (x <= xhi) & (y >= ylo) & (y <= yhi))
        for g in facts["groups"]:
            assert -1.0 <= float(g["corr"]) <= 1.0

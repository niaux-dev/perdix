import numpy as np

from kind_checks import check_binning, check_plot_kind, options_seen


def test_profile(tmp_path):
    for spec, data, facts in check_plot_kind("profile", tmp_path):
        lo, hi = data["x_lo"], data["x_hi"]
        assert np.all(hi > lo) and np.allclose(lo[1:], hi[:-1])        # contiguous bins
        assert lo[0] == spec.x.lim[0] and hi[-1] == spec.x.lim[1]
        check_binning(spec, np.append(lo, hi[-1]))
        ylo, yhi = spec.y.lim
        for s in spec.series:
            m, e, n = data[f"{s.name}:mean"], data[f"{s.name}:err"], data[f"{s.name}:entries"]
            assert len(m) == len(e) == len(n) == len(lo)
            assert np.all(e > 0) and np.all(n >= 2) and np.all(n == np.round(n))
            assert np.all((m - e >= ylo) & (m + e <= yhi))


def test_profile_binnings():
    seen = options_seen("profile", lambda s: (s.x.scale, s.extra.get("x_binning", "equal")))
    assert seen == {("linear", "equal"), ("linear", "variable"), ("log", "log"), ("log", "variable")}

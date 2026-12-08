import numpy as np

from kind_checks import check_plot_kind, options_seen


def test_band(tmp_path):
    for spec, data, facts in check_plot_kind("band", tmp_path):
        x = data["x"]
        assert np.all(np.diff(x) > 0)
        lo_lim, hi_lim = spec.y.lim
        for s in spec.series:
            c, lo, hi = data[s.name], data[f"{s.name}:lo"], data[f"{s.name}:hi"]
            assert len(c) == len(lo) == len(hi) == len(x)
            assert np.all(lo <= c) and np.all(c <= hi)               # band encloses the curve
            assert np.all(lo >= lo_lim) and np.all(hi <= hi_lim)
        assert ("points" in data) == facts["has_points"]


def test_band_axes():
    assert options_seen("band", lambda s: (s.x.scale, s.y.scale)) == {
        ("linear", "linear"), ("log", "linear"), ("linear", "log"), ("log", "log")}
    spans = options_seen("band", lambda s: s.y.lim[1] / s.y.lim[0] if s.y.scale == "log" else 99)
    assert min(spans) >= 5 * (1 - 1e-9)

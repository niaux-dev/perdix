import numpy as np

from kind_checks import check_binning, check_plot_kind, options_seen


def test_hist2d(tmp_path):
    for spec, data, facts in check_plot_kind("hist2d", tmp_path):
        xe, ye = np.asarray(data["x_edges"]), np.asarray(data["y_edges"])
        counts = np.asarray(data["counts"])
        assert counts.shape == (len(xe) - 1, len(ye) - 1)          # counts[ix][iy]
        check_binning(spec, xe, "x")
        check_binning(spec, ye, "y")
        assert counts.dtype.kind == "i" and np.all(counts >= 0)
        assert counts.sum() <= spec.series[0].generator["n_generated"]
        assert int(facts["entries"]) == counts.sum()
        assert int(facts["max_bin"]["count"]) == counts.max()
        assert spec.extra["z_scale"] in ("linear", "log")


def test_hist2d_binnings():
    for a in ("x", "y"):
        seen = options_seen("hist2d", lambda s: (getattr(s, a).scale, s.extra.get(f"{a}_binning", "equal")))
        assert seen == {("linear", "equal"), ("linear", "variable"), ("log", "log"), ("log", "variable")}

import numpy as np

from kind_checks import check_plot_kind


def test_hist1d(tmp_path):
    for spec, data, facts in check_plot_kind("hist1d", tmp_path):
        edges, counts = np.asarray(data["edges"]), np.asarray(data["counts"])
        assert len(edges) == len(counts) + 1
        assert np.all(np.diff(edges) > 0)
        assert np.allclose(np.diff(edges), edges[1] - edges[0])          # equal bins
        assert counts.dtype.kind == "i" and np.all(counts >= 0)
        assert counts.sum() <= spec.series[0].generator["n_generated"]   # overflow is dropped
        assert int(facts["entries"]) == counts.sum()
        assert spec.y.lim[1] >= counts.max()

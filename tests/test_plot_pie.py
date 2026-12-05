import numpy as np

from kind_checks import check_plot_kind


def test_pie(tmp_path):
    for spec, data, facts in check_plot_kind("pie", tmp_path):
        labels, values = data["labels"], np.asarray(data["values"], dtype=float)
        assert 3 <= len(labels) <= 8
        assert len(set(labels)) == len(labels) == len(values)
        assert np.all(values > 0)
        assert spec.x is None and spec.y is None
        assert abs(sum(float(s["percent"]) for s in facts["slices"]) - 100.0) < 0.1 * len(labels)

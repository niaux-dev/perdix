import numpy as np

from kind_checks import check_plot_kind


def test_bar(tmp_path):
    modes = set()
    for spec, data, facts in check_plot_kind("bar", tmp_path, seeds=range(12)):
        cats, groups = data["categories"], data["groups"]
        assert 3 <= len(cats) <= 8 and len(set(cats)) == len(cats)
        assert list(groups) == [s.name for s in spec.series]
        for vals in groups.values():
            vals = np.asarray(vals, dtype=float)
            assert len(vals) == len(cats) and np.all(vals > 0)
        assert (len(groups) == 1) == (spec.extra["mode"] == "single")
        assert spec.extra["orientation"] in ("vertical", "horizontal")
        modes.add(spec.extra["mode"])
    assert modes == {"single", "grouped", "stacked"}   # the seeds cover all modes

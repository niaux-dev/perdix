import numpy as np

from kind_checks import check_plot_kind, options_seen


def test_multipanel(tmp_path):
    layouts = set()
    for spec, data, facts in check_plot_kind("multipanel", tmp_path, seeds=range(12)):
        rows, cols = spec.extra["layout"]
        layouts.add((rows, cols))
        assert len(data["panels"]) == len(spec.extra["panels"]) == rows * cols
        assert [p["label"] for p in data["panels"]] == [f"({c})" for c in "abcd"[: rows * cols]]
        names = [s.name for s in spec.series]
        x = np.asarray(data["x"])
        for pinfo, pdata in zip(spec.extra["panels"], data["panels"]):
            assert list(pdata["series"]) == names                     # same series in every panel
            lo, hi = pinfo["y"]["lim"]
            for v in pdata["series"].values():
                v = np.asarray(v)
                assert len(v) == len(x) and np.all((v >= lo) & (v <= hi))
        assert len({p["y"]["quantity"]["name"] for p in spec.extra["panels"]}) == rows * cols
    assert len(layouts) >= 3


def test_multipanel_axes():
    seen = options_seen("multipanel", lambda s: tuple(p["y"]["scale"] for p in s.extra["panels"]))
    assert {sc for t in seen for sc in t} == {"linear", "log"}
    # a log axis spans at least a factor 5 (over less it cannot be told from a linear one)
    spans = options_seen("multipanel", lambda s: tuple(
        p["y"]["lim"][1] / p["y"]["lim"][0] for p in s.extra["panels"] if p["y"]["scale"] == "log"))
    assert min(r for t in spans for r in t) >= 5 * (1 - 1e-9)

from kind_checks import check_table_kind


def test_numeric(tmp_path):
    for tab in check_table_kind("numeric", tmp_path):
        assert 3 <= tab.n_rows <= 10 and len(tab.cells) == tab.n_rows
        assert 3 <= len(tab.columns) <= 6          # row labels + 2-5 numeric columns
        assert tab.columns[0].quantity is None
        assert all(len(r) == len(tab.columns) for r in tab.cells)
        for col, c in enumerate(tab.columns[1:], start=1):
            if c.with_error:
                assert all(" ± " in r[col] for r in tab.cells)

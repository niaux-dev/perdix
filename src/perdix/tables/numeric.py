"""Random numeric tables. The printed strings are the extraction truth."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from perdix.data.quantities import TABLE_QUANTITIES

ROW_LABEL_SETS = [
    ("Layer", "L{i}"), ("Disk", "D{i}"), ("Module type", "M{i}"),
    ("Configuration", "Config {c}"), ("Sensor", "S{i}"),
]


@dataclass
class ColumnSpec:
    header: str            # printed header, e.g. "r [mm]"
    quantity: dict | None  # Quantity.to_dict(); None for the row-label column
    decimals: int | None
    with_error: bool


@dataclass
class TableSpec:
    id: str
    columns: list[ColumnSpec]
    n_rows: int
    values: list[list[float | str | None]]   # raw generated values per row (None for errors absent)
    errors: list[list[float | None]]
    cells: list[list[str]]                    # printed strings, row by row (no header)

    def to_dict(self) -> dict:
        return asdict(self)


def _decimals(lo: float, hi: float, rng: np.random.Generator) -> int:
    span = max(abs(lo), abs(hi))
    base = 0 if span >= 100 else 1 if span >= 10 else 2
    return int(max(0, base + rng.integers(-1, 2)))


def make_table(tab_id: str, rng: np.random.Generator) -> TableSpec:
    ncols = int(rng.integers(2, 6))
    nrows = int(rng.integers(3, 11))
    idx = rng.choice(len(TABLE_QUANTITIES), size=ncols, replace=False)
    quantities = [TABLE_QUANTITIES[i] for i in idx]

    label_header, pattern = ROW_LABEL_SETS[int(rng.integers(len(ROW_LABEL_SETS)))]
    labels = [pattern.format(i=i, c=chr(ord("A") + i)) for i in range(nrows)]

    columns = [ColumnSpec(label_header, None, None, False)]
    col_values, col_errors, col_cells = [], [], []
    for k, q in enumerate(quantities):
        if q.unit == "":
            dec = 0
        else:
            dec = _decimals(q.lo, q.hi, rng)
        with_err = bool(q.unit != "" and rng.random() < 0.3)
        v = rng.uniform(q.lo, q.hi, size=nrows)
        if k == 0:
            v = np.sort(v)
        v = np.round(v, dec)
        e = np.round(np.abs(v) * rng.uniform(0.01, 0.08, size=nrows), dec) if with_err else None
        if e is not None:
            e = np.maximum(e, 10.0 ** -dec)
        cells = []
        for i in range(nrows):
            txt = f"{v[i]:.{dec}f}"
            if e is not None:
                txt += f" ± {e[i]:.{dec}f}"
            cells.append(txt)
        columns.append(ColumnSpec(q.label(), q.to_dict(), dec, with_err))
        col_values.append([float(x) for x in v])
        col_errors.append([float(x) for x in e] if e is not None else [None] * nrows)
        col_cells.append(cells)

    values = [[labels[i]] + [col_values[c][i] for c in range(ncols)] for i in range(nrows)]
    errors = [[None] + [col_errors[c][i] for c in range(ncols)] for i in range(nrows)]
    cells = [[labels[i]] + [col_cells[c][i] for c in range(ncols)] for i in range(nrows)]
    return TableSpec(tab_id, columns, nrows, values, errors, cells)

"""Inventory of table generators (same idea as perdix.plots.registry)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

from perdix.tables.numeric import TableSpec, make_table


@dataclass(frozen=True)
class TableGenerator:
    kind: str
    make: Callable[[str, np.random.Generator], TableSpec]
    description: str


TABLE_GENERATORS: dict[str, TableGenerator] = {
    "numeric": TableGenerator(
        "numeric", make_table,
        "2-5 numeric columns (detector parameters with units) plus a row-label column, "
        "3-10 rows, mixed precision, some columns with ± errors"),
}


def get_table_generator(kind: str) -> TableGenerator:
    if kind not in TABLE_GENERATORS:
        raise KeyError(f"unknown table kind {kind!r}; available: {sorted(TABLE_GENERATORS)}")
    return TABLE_GENERATORS[kind]

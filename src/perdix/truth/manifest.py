"""Writing and reading the bundle files and manifest.json."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from perdix import MANIFEST_SCHEMA


def sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def to_jsonable(obj):
    """numpy arrays / scalars -> lists / floats, recursively (values kept exactly)."""
    import numpy as np
    if isinstance(obj, dict):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return to_jsonable(obj.tolist())
    if isinstance(obj, np.generic):
        return obj.item()
    return obj


def write_columns_csv(path: Path, columns: dict) -> None:
    """Columns of equal length -> CSV. Floats written with repr(), i.e. exactly."""
    names = list(columns)
    n = len(columns[names[0]])
    with path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(names)
        for i in range(n):
            w.writerow([repr(float(columns[k][i])) for k in names])


def write_rows_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def read_manifest(bundle: str | Path) -> dict:
    m = json.loads((Path(bundle) / "manifest.json").read_text())
    if m.get("schema") != MANIFEST_SCHEMA:
        raise ValueError(f"unsupported manifest schema {m.get('schema')!r}")
    return m

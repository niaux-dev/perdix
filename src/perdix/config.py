"""Generation config, loaded from YAML."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml


@dataclass
class Config:
    text_provider: str = "template"
    figures: dict[str, int] = field(default_factory=lambda: {"line": 1})
    figure_style: str = "matplotlib"     # "matplotlib" or "root" (real ROOT, needs PyROOT)
    tables: int = 1
    raster_dpi: int = 150
    build_pdf: bool = True

    @classmethod
    def load(cls, path: str | Path | None) -> "Config":
        if path is None:
            return cls()
        data = yaml.safe_load(Path(path).read_text()) or {}
        unknown = set(data) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"unknown config keys: {sorted(unknown)}")
        return cls(**data)

    def to_dict(self) -> dict:
        return asdict(self)

    def hash(self) -> str:
        blob = json.dumps(self.to_dict(), sort_keys=True).encode()
        return "sha256:" + hashlib.sha256(blob).hexdigest()

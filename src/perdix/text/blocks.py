"""Text blocks. References are written as {ref:fig01} and resolved per output."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

REF = re.compile(r"\{ref:([A-Za-z0-9_]+)\}")


@dataclass
class TextBlock:
    role: str             # title | abstract | section | paragraph | caption
    text: str             # plain text with {ref:...} placeholders
    target: str | None = None   # for captions: the figure/table id

    def to_dict(self) -> dict:
        return asdict(self)


def plain(text: str, numbers: dict[str, int]) -> str:
    """Resolve references to their printed numbers ("Figure 1")."""
    return REF.sub(lambda m: str(numbers[m.group(1)]), text)

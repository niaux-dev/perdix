"""TextProvider interface.

Implementations: `template` (offline, milestone 1). Planned: `acp` (default, drives a
local coding agent over the Agent Client Protocol), `api`, `mcp_sampling`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

from perdix.text.blocks import TextBlock


class TextProvider(ABC):
    name = "base"

    @abstractmethod
    def write(self, brief: dict, rng: np.random.Generator) -> list[TextBlock]:
        """Return the ordered text blocks of the paper."""

    def info(self) -> dict:
        return {"name": self.name}


def get_provider(name: str) -> TextProvider:
    if name == "template":
        from perdix.text.providers.template import TemplateProvider
        return TemplateProvider()
    raise KeyError(f"text provider {name!r} not available yet (milestone 1 has: template)")

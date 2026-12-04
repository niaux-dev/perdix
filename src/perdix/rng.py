"""Seed handling: one master seed per paper, named child streams.

Each consumer asks for a stream by name (e.g. "topic", "fig01/data"). The stream
depends only on the master seed and the name, so adding a new consumer does not
change the random numbers of existing ones.
"""

from __future__ import annotations

import zlib

import numpy as np


class Streams:
    def __init__(self, seed: int):
        self.seed = int(seed)

    def get(self, name: str) -> np.random.Generator:
        key = zlib.crc32(name.encode("utf-8"))
        ss = np.random.SeedSequence(entropy=self.seed, spawn_key=(key,))
        return np.random.default_rng(ss)

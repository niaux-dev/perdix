"""Helpers for the `facts` that each plot kind gives to the text writer.

A facts dict always has:
  id, kind
  subject     what the figure shows ("the time resolution as a function of ...")
  statements  sentences with the numbers the text may quote
  abstract    one sentence for the abstract
  caption     the figure caption
  quoted      the number strings used in statements (checked by the tests)
plus kind-specific structured fields for LLM text providers.
"""

from __future__ import annotations


def fmt(v: float, sig: int = 3) -> str:
    """Format a number with `sig` significant digits, as quoted in the text."""
    return f"{float(v):.{sig}g}"


def unit(u: str) -> str:
    return f" {u}" if u else ""


def join_names(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]

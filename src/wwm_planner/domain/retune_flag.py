"""A soft retune rule's warning that an outcome may not roll."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RetuneFlag:
    """reason: the report text, e.g. "already in lines 2–5". names_the_outcome: False when
    the flag only says some outcome may already be excluded (incomplete history), not this one
    in particular.

    There is no confidence level: the in-game preview shows for certain what cannot roll, so the
    player checks it there instead of weighing a guess (owner decision, 2026-12-09)."""

    reason: str
    names_the_outcome: bool = True

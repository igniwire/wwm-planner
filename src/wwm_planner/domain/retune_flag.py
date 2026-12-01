"""A soft retune rule's warning that an outcome may not roll."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Confidence(Enum):
    """How sure the tool is that a flagged outcome will not roll.

    There is no "confirmed" value: what a hard rule rules out is not offered at all, and an
    outcome without flags is the confirmed case."""

    LIKELY = "likely"
    UNCERTAIN = "uncertain"


@dataclass(frozen=True)
class RetuneFlag:
    """rule: the soft rule's name. reason: the report text, e.g. "already in lines 2–5".
    names_the_outcome: False when the flag only says some outcome may already be excluded
    (incomplete history), not this one in particular."""

    rule: str
    confidence: Confidence
    reason: str
    names_the_outcome: bool = True

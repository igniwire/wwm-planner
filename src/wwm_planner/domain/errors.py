"""Exceptions raised when there is no trustworthy answer to give."""
from __future__ import annotations

from collections.abc import Sequence


class DataError(ValueError):
    """Invalid input data: a piece, guide or profile was entered wrong."""


class SolverError(RuntimeError):
    """The solver stopped without an answer: the data may be right, but the result is unknown."""


def any_of(options: Sequence[str]) -> str:
    """'Yes, No or Origin': the accepted values, as the messages list them."""
    return f"{', '.join(options[:-1])} or {options[-1]}"

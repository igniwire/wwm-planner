"""A piece of equipment in the shared inventory."""
from __future__ import annotations

from dataclasses import dataclass

from wwm_planner.domain.errors import DataError
from wwm_planner.domain.lines import LINES_PER_PIECE, RETUNABLE_LINE_NUMBERS


@dataclass(frozen=True)
class Piece:
    """One piece with its 5 lines and what is known about its retune history. Its slot is
    checked against the catalog (Catalog.check_slot) by the reader and the validation.

    relayed: the piece was relayed (frozen) and can no longer be retuned.
    retuned_line: the line already retuned (the "R" line), or None if never retuned; once a
        piece has an R line, only that line can be retuned again.
    excluded_outcomes: what already rolled on the R line (it cannot roll again).
    retune_history_known: False when the R-line history is incomplete.
    """

    name: str
    slot: str
    lines: tuple[str, ...]
    relayed: bool = False
    retuned_line: int | None = None
    excluded_outcomes: frozenset[str] = frozenset()
    retune_history_known: bool = True

    def __post_init__(self) -> None:
        if len(self.lines) != LINES_PER_PIECE:
            raise DataError(f"{self.name}: has {len(self.lines)} lines "
                            f"(must have {LINES_PER_PIECE})")
        if self.retuned_line is not None and self.retuned_line not in RETUNABLE_LINE_NUMBERS:
            raise DataError(f"{self.name}: invalid R line {self.retuned_line} "
                            f"(must be 2 to 5; line 1 is never retuned)")

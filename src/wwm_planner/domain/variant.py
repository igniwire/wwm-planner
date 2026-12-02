"""A piece as it is, or as it would be after one retune."""
from __future__ import annotations

from dataclasses import dataclass

from wwm_planner.domain.retune_flag import RetuneFlag


@dataclass(frozen=True)
class LibraryOdds:
    """hits wanted outcomes among what the library can roll on that line.

    fewest_options: if every outcome a flag names really cannot roll (wanted ones still count;
        an incomplete history names no outcome, so it does not narrow the odds).
    most_options: if none of them is excluded."""

    library: str
    hits: int
    fewest_options: int
    most_options: int


@dataclass(frozen=True)
class Variant:
    """One option for a piece.

    line_number: the retuned line (2 to 5), or None when the piece stays as it is.
    libraries: the libraries that can roll new_line on that line.
    flags: soft rules that warn new_line may not roll; the retune is still offered.
    odds: each library's odds of rolling new_line, best first.
    """

    piece_name: str
    lines: tuple[str, ...]
    line_number: int | None = None
    old_line: str | None = None
    new_line: str | None = None
    libraries: tuple[str, ...] = ()
    flags: tuple[RetuneFlag, ...] = ()
    odds: tuple[LibraryOdds, ...] = ()

    @property
    def is_retune(self) -> bool:
        return self.line_number is not None

"""A piece as it is, or as it would be after one retune."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Variant:
    """One option for a piece.

    line_number: the retuned line (2 to 5), or None when the piece stays as it is.
    libraries: the libraries that can roll new_line on that line.
    confirm_in_preview: the result depends on an unknown R-line history.
    """

    piece_name: str
    lines: tuple[str, ...]
    line_number: int | None = None
    old_line: str | None = None
    new_line: str | None = None
    libraries: tuple[str, ...] = ()
    confirm_in_preview: bool = False

    @property
    def is_retune(self) -> bool:
        return self.line_number is not None

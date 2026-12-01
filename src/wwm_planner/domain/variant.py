"""A piece as it is, or as it would be after one retune."""
from __future__ import annotations

from dataclasses import dataclass

from wwm_planner.domain.retune_flag import RetuneFlag


@dataclass(frozen=True)
class Variant:
    """One option for a piece.

    line_number: the retuned line (2 to 5), or None when the piece stays as it is.
    libraries: the libraries that can roll new_line on that line.
    flags: soft rules that warn new_line may not roll; the retune is still offered.
    """

    piece_name: str
    lines: tuple[str, ...]
    line_number: int | None = None
    old_line: str | None = None
    new_line: str | None = None
    libraries: tuple[str, ...] = ()
    flags: tuple[RetuneFlag, ...] = ()

    @property
    def is_retune(self) -> bool:
        return self.line_number is not None

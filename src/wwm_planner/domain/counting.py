"""Counting a set of lines against a guide."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping

from wwm_planner.domain.lines import count_key
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.variant import Variant


def diff(lines: Iterable[str], guide: Mapping[str, int]) -> dict[str, int]:
    """Guide row -> lines over the guide (positive) or under it (negative); equal rows omitted."""
    counts = Counter(count_key(line) for line in lines)
    rows = set(counts) | set(guide)
    return {row: counts.get(row, 0) - guide.get(row, 0)
            for row in rows if counts.get(row, 0) != guide.get(row, 0)}


def changes(lines: Iterable[str], guide: Mapping[str, int]) -> int:
    """Number of line changes needed to match the guide.

    Each change replaces one extra line with one missing line, so it is the larger of the two
    totals."""
    difference = diff(lines, guide)
    extra = sum(count for count in difference.values() if count > 0)
    missing = -sum(count for count in difference.values() if count < 0)
    return max(extra, missing)


def lines_of(selection: Iterable[str | Variant], pieces: Mapping[str, Piece]) -> list[str]:
    """All lines of a selection given as piece names or variants."""
    lines: list[str] = []
    for item in selection:
        lines += list(item.lines) if isinstance(item, Variant) else list(pieces[item].lines)
    return lines

"""Counting a set of lines against a guide."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping

from wwm_planner.domain.lines import count_key
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.variant import Variant


def diff(lines: Iterable[str], guide: Mapping[str, int], path: str | None) -> dict[str, int]:
    """Guide row -> lines over the guide (positive) or under it (negative); equal rows omitted.
    path: the one the build selected, which its Formless lines count as."""
    counts = Counter(count_key(line, path) for line in lines)
    difference = {row: counts[row] - guide.get(row, 0) for row in set(counts) | set(guide)}
    return {row: value for row, value in difference.items() if value}


def changes(lines: Iterable[str], guide: Mapping[str, int], path: str | None) -> int:
    """Number of line changes needed to match the guide.

    Each change replaces one extra line with one missing line, so it is the larger of the two
    totals."""
    difference = diff(lines, guide, path).values()
    extra = sum(max(value, 0) for value in difference)
    missing = sum(max(-value, 0) for value in difference)
    return max(extra, missing)


def lines_of(variants: Iterable[Variant]) -> list[str]:
    """All lines of a selection of variants (retuned or as they are)."""
    return [line for variant in variants for line in variant.lines]


def equipped_lines(names: Iterable[str], pieces: Mapping[str, Piece]) -> list[str]:
    """All lines of the named pieces, as they are."""
    return [line for name in names for line in pieces[name].lines]

"""What a retune can roll, the odds of each library, and the variants of a piece."""
from __future__ import annotations

from collections.abc import Iterable, Sequence

from wwm_planner.domain.lines import RETUNABLE_LINE_NUMBERS
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.variant import Variant
from wwm_planner.retuning.libraries import LIBRARIES, LIBRARY_NAMES
from wwm_planner.retuning.rules import (PIECE_LINES_RULES, RETUNE_RULES, RetuneCandidate)


def piece_lines_are_valid(lines: Sequence[str], slot: str) -> bool:
    """True when the lines respect every piece rule for that slot."""
    return all(rule.is_satisfied_by(lines, slot) for rule in PIECE_LINES_RULES)


def retune_is_allowed(candidate: RetuneCandidate) -> bool:
    return (all(rule.is_satisfied_by(candidate) for rule in RETUNE_RULES)
            and piece_lines_are_valid(candidate.resulting_lines, candidate.piece.slot))


def retune_outcomes(piece: Piece, line_number: int) -> dict[str, tuple[str, ...]]:
    """What retuning that line can roll -> the libraries that can roll it."""
    outcomes: dict[str, list[str]] = {}
    for library in LIBRARIES:
        for outcome in library.options(piece.slot):
            if retune_is_allowed(RetuneCandidate(piece, line_number, outcome)):
                outcomes.setdefault(outcome, []).append(library.name)
    return {outcome: tuple(names) for outcome, names in outcomes.items()}


def library_odds(piece: Piece, line_number: int,
                 wanted: str | Iterable[str]) -> list[tuple[str, int, int]]:
    """For each library that can roll something in `wanted`: (library, hits, options).

    The options are what that library can roll on that line; the best library has the most
    hits per option. Sorted best first; ties keep the library order."""
    wanted_lines = {wanted} if isinstance(wanted, str) else set(wanted)
    options_per_library: dict[str, list[str]] = {}
    for outcome, library_names in retune_outcomes(piece, line_number).items():
        for name in library_names:
            options_per_library.setdefault(name, []).append(outcome)
    odds = [(name, len(wanted_lines & set(options)), len(options))
            for name, options in options_per_library.items() if wanted_lines & set(options)]
    return sorted(odds, key=lambda entry: (-entry[1] / entry[2], LIBRARY_NAMES.index(entry[0])))


def piece_variants(piece: Piece) -> list[Variant]:
    """The piece as it is, plus every piece it can become with one retune."""
    variants = [Variant(piece.name, tuple(piece.lines))]
    for line_number in RETUNABLE_LINE_NUMBERS:
        for outcome, library_names in retune_outcomes(piece, line_number).items():
            candidate = RetuneCandidate(piece, line_number, outcome)
            variants.append(Variant(
                piece.name, candidate.resulting_lines, line_number, candidate.current_line,
                outcome, library_names, confirm_in_preview=not piece.retune_history_known))
    return variants

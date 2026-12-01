"""What a retune can roll, the odds of each library, and the variants of a piece."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from wwm_planner.domain.lines import RETUNABLE_LINE_NUMBERS
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.retune_flag import RetuneFlag
from wwm_planner.domain.variant import Variant
from wwm_planner.retuning.libraries import LIBRARIES, LIBRARY_NAMES
from wwm_planner.retuning.rules import (HARD_RETUNE_RULES, SOFT_RETUNE_RULES,
                                        RetuneCandidate)


@dataclass(frozen=True)
class RetuneOutcome:
    """A line a retune can roll, the libraries that can roll it, and the soft rules that warn
    it may not."""

    line: str
    libraries: tuple[str, ...]
    flags: tuple[RetuneFlag, ...]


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


def retune_is_allowed(candidate: RetuneCandidate) -> bool:
    """True when no hard rule rules the retune out."""
    return all(rule.is_satisfied_by(candidate) for rule in HARD_RETUNE_RULES)


def retune_flags(candidate: RetuneCandidate) -> tuple[RetuneFlag, ...]:
    return tuple(rule.flag() for rule in SOFT_RETUNE_RULES if rule.flags(candidate))


def retune_outcomes(piece: Piece, line_number: int) -> dict[str, RetuneOutcome]:
    """What retuning that line can roll, by outcome."""
    libraries_per_outcome: dict[str, list[str]] = {}
    for library in LIBRARIES:
        for outcome in library.options(piece.slot):
            if retune_is_allowed(RetuneCandidate(piece, line_number, outcome)):
                libraries_per_outcome.setdefault(outcome, []).append(library.name)
    return {outcome: RetuneOutcome(outcome, tuple(names),
                                   retune_flags(RetuneCandidate(piece, line_number, outcome)))
            for outcome, names in libraries_per_outcome.items()}


def library_odds(piece: Piece, line_number: int,
                 wanted: str | Iterable[str]) -> list[LibraryOdds]:
    """The odds of each library that can roll something in `wanted`, best first.

    Sorted by the odds when no flag holds, then when every flag holds; ties keep the library
    order."""
    wanted_lines = {wanted} if isinstance(wanted, str) else set(wanted)
    outcomes = retune_outcomes(piece, line_number)
    odds = []
    for name in LIBRARY_NAMES:
        options = [outcome for outcome in outcomes.values() if name in outcome.libraries]
        hits = sum(1 for outcome in options if outcome.line in wanted_lines)
        if not hits:
            continue
        fewest = sum(1 for outcome in options
                     if outcome.line in wanted_lines
                     or not any(flag.names_the_outcome for flag in outcome.flags))
        odds.append(LibraryOdds(name, hits, fewest, len(options)))
    return sorted(odds, key=lambda entry: (-entry.hits / entry.most_options,
                                           -entry.hits / entry.fewest_options,
                                           LIBRARY_NAMES.index(entry.library)))


def piece_variants(piece: Piece) -> list[Variant]:
    """The piece as it is, plus every piece it can become with one retune."""
    variants = [Variant(piece.name, tuple(piece.lines))]
    for line_number in RETUNABLE_LINE_NUMBERS:
        for outcome in retune_outcomes(piece, line_number).values():
            candidate = RetuneCandidate(piece, line_number, outcome.line)
            variants.append(Variant(
                piece.name, candidate.resulting_lines, line_number, candidate.current_line,
                outcome.line, outcome.libraries, outcome.flags))
    return variants

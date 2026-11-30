"""Retune and piece rules, one class per rule (Specification).

Two families:
- PieceLinesRule: whether a piece's 5 lines are valid for its slot.
- RetuneRule: whether one retune outcome can roll on one line of one piece.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass

from wwm_planner.domain.lines import FIRST_LINE, PATH_MAX, PATH_MIN
from wwm_planner.domain.piece import Piece

# Helm and Chest carry at most one Max Phys and one Power each.
HELM_AND_CHEST = frozenset({"Helm", "Chest"})
HELM_AND_CHEST_MAX_PHYS_LIMIT = 1
HELM_AND_CHEST_POWER_LIMIT = 1

# General limit for any piece. It can never trigger while lines 2 to 5 are distinct; it is
# kept so the rule list matches the game.
MAX_PHYS_LIMIT = 2
MAX_PHYS_PLUS_POWER_LIMIT = 3


# --- Piece lines --------------------------------------------------------------------------

class PieceLinesRule(ABC):
    @abstractmethod
    def is_satisfied_by(self, lines: Sequence[str], slot: str) -> bool:
        """True when these lines respect the rule for a piece in that slot."""


class LinesTwoToFiveAreDistinct(PieceLinesRule):
    """Only line 1 may repeat another line."""

    def is_satisfied_by(self, lines: Sequence[str], slot: str) -> bool:
        lines_two_to_five = list(lines[FIRST_LINE:])
        return len(set(lines_two_to_five)) == len(lines_two_to_five)


class HelmAndChestLimit(PieceLinesRule):
    def is_satisfied_by(self, lines: Sequence[str], slot: str) -> bool:
        if slot not in HELM_AND_CHEST:
            return True
        return (list(lines).count("Max Phys") <= HELM_AND_CHEST_MAX_PHYS_LIMIT
                and list(lines).count("Power") <= HELM_AND_CHEST_POWER_LIMIT)


class MaxPhysAndPowerLimit(PieceLinesRule):
    def is_satisfied_by(self, lines: Sequence[str], slot: str) -> bool:
        max_phys = list(lines).count("Max Phys")
        power = list(lines).count("Power")
        return max_phys <= MAX_PHYS_LIMIT and max_phys + power <= MAX_PHYS_PLUS_POWER_LIMIT


PIECE_LINES_RULES: tuple[PieceLinesRule, ...] = (
    HelmAndChestLimit(), MaxPhysAndPowerLimit(), LinesTwoToFiveAreDistinct())


# --- Retunes ------------------------------------------------------------------------------

@dataclass(frozen=True)
class RetuneCandidate:
    """One possible retune: rolling `outcome` on line `line_number` of `piece`."""

    piece: Piece
    line_number: int
    outcome: str

    @property
    def current_line(self) -> str:
        return self.piece.lines[self.line_number - 1]

    @property
    def other_lines_two_to_five(self) -> list[str]:
        """Lines 2 to 5 of the piece, without the one being retuned."""
        return [line for number, line in enumerate(self.piece.lines, start=1)
                if number != FIRST_LINE and number != self.line_number]

    @property
    def resulting_lines(self) -> tuple[str, ...]:
        lines = list(self.piece.lines)
        lines[self.line_number - 1] = self.outcome
        return tuple(lines)


class RetuneRule(ABC):
    @abstractmethod
    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        """True when the rule allows this retune."""


class LineOneIsNeverRetuned(RetuneRule):
    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        return candidate.line_number != FIRST_LINE


class RelayedPieceIsNeverRetuned(RetuneRule):
    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        return not candidate.piece.relayed


class OnlyTheRetunedLineAgain(RetuneRule):
    """Once a piece has an R line, only that line can be retuned."""

    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        retuned_line = candidate.piece.retuned_line
        return retuned_line is None or candidate.line_number == retuned_line


class CannotRollCurrentLine(RetuneRule):
    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        return candidate.outcome != candidate.current_line


class CannotRollExcludedOutcome(RetuneRule):
    """What already rolled on the R line cannot roll again."""

    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        return candidate.outcome not in candidate.piece.excluded_outcomes


class AtMostOnePathMax(RetuneRule):
    """A retune cannot roll a path Max if lines 2 to 5 already have one.

    It limits what a retune can roll, not what a piece can have: some origin pieces come
    with two (e.g. Greaves E) and are valid."""

    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        return not (candidate.outcome in PATH_MAX
                    and any(line in PATH_MAX for line in candidate.other_lines_two_to_five))


class AtMostOnePathMin(RetuneRule):
    """Same as AtMostOnePathMax, for path Min lines.

    No library rolls a path Min today, so it never triggers; it is kept so the rule list
    matches the game."""

    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        return not (candidate.outcome in PATH_MIN
                    and any(line in PATH_MIN for line in candidate.other_lines_two_to_five))


RETUNE_RULES: tuple[RetuneRule, ...] = (
    LineOneIsNeverRetuned(), RelayedPieceIsNeverRetuned(), OnlyTheRetunedLineAgain(),
    CannotRollCurrentLine(), CannotRollExcludedOutcome(), AtMostOnePathMax(),
    AtMostOnePathMin())

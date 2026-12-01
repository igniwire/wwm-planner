"""Retune rules, one class per rule (Specification).

Two families:
- HardRetuneRule: the game makes the outcome impossible for certain; it is not offered.
- SoftRetuneRule: the outcome may not roll (learned by playing, or it depends on a history the
  sheet may not have). It is still offered, flagged with a confidence level, and the player
  checks it in the in-game preview.

What each library can roll is the last hard rule; it lives in libraries.py.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from wwm_planner.domain.lines import FIRST_LINE
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.retune_flag import Confidence, RetuneFlag

# Helm and Chest carry at most one Max Phys and one Power each.
HELM_AND_CHEST = frozenset({"Helm", "Chest"})
HELM_AND_CHEST_MAX_PHYS_LIMIT = 1
HELM_AND_CHEST_POWER_LIMIT = 1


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


# --- Hard rules ---------------------------------------------------------------------------

class HardRetuneRule(ABC):
    @abstractmethod
    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        """True when the game allows this retune."""


class LineOneIsNeverRetuned(HardRetuneRule):
    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        return candidate.line_number != FIRST_LINE


class RelayedPieceIsNeverRetuned(HardRetuneRule):
    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        return not candidate.piece.relayed


class OnlyTheRetunedLineAgain(HardRetuneRule):
    """Once a piece has an R line, only that line can be retuned."""

    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        retuned_line = candidate.piece.retuned_line
        return retuned_line is None or candidate.line_number == retuned_line


class CannotRollCurrentLine(HardRetuneRule):
    def is_satisfied_by(self, candidate: RetuneCandidate) -> bool:
        return candidate.outcome != candidate.current_line


HARD_RETUNE_RULES: tuple[HardRetuneRule, ...] = (
    LineOneIsNeverRetuned(), RelayedPieceIsNeverRetuned(), OnlyTheRetunedLineAgain(),
    CannotRollCurrentLine())


# --- Soft rules ---------------------------------------------------------------------------

class SoftRetuneRule(ABC):
    confidence: Confidence
    reason: str
    # True when the rule names this outcome as the one that may not roll; False when it only
    # says some outcome might (then it cannot narrow the odds).
    names_the_outcome: bool = True

    @abstractmethod
    def flags(self, candidate: RetuneCandidate) -> bool:
        """True when this rule warns that the outcome may not roll."""

    def flag(self) -> RetuneFlag:
        return RetuneFlag(type(self).__name__, self.confidence, self.reason,
                          self.names_the_outcome)


class AlreadyInLinesTwoToFive(SoftRetuneRule):
    """A line the piece already has in lines 2 to 5 does not roll; line 1 may repeat."""

    confidence = Confidence.LIKELY
    reason = "already in lines 2–5"

    def flags(self, candidate: RetuneCandidate) -> bool:
        return candidate.outcome in candidate.other_lines_two_to_five


class RecordedAsRetunedOut(SoftRetuneRule):
    """What the sheet records as already retuned out of the piece does not roll again."""

    confidence = Confidence.UNCERTAIN
    reason = "recorded as already retuned out"

    def flags(self, candidate: RetuneCandidate) -> bool:
        return candidate.outcome in candidate.piece.excluded_outcomes


class IncompleteRetuneHistory(SoftRetuneRule):
    """The R-line history is incomplete, so any outcome may already be excluded (including the
    line overwritten by the first retune, which the sheet does not record)."""

    confidence = Confidence.UNCERTAIN
    reason = "R-line history incomplete"
    names_the_outcome = False

    def flags(self, candidate: RetuneCandidate) -> bool:
        return not candidate.piece.retune_history_known


class HelmAndChestLimit(SoftRetuneRule):
    confidence = Confidence.LIKELY
    reason = "Helm/Chest limit (1 Max Phys, 1 Power)"

    def flags(self, candidate: RetuneCandidate) -> bool:
        if candidate.piece.slot not in HELM_AND_CHEST:
            return False
        lines = candidate.resulting_lines
        return (lines.count("Max Phys") > HELM_AND_CHEST_MAX_PHYS_LIMIT
                or lines.count("Power") > HELM_AND_CHEST_POWER_LIMIT)


SOFT_RETUNE_RULES: tuple[SoftRetuneRule, ...] = (
    AlreadyInLinesTwoToFive(), RecordedAsRetunedOut(), IncompleteRetuneHistory(),
    HelmAndChestLimit())

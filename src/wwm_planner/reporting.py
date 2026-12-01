"""Turns verification results into the report text that Claude explains to the player
(Presenter)."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from string import ascii_uppercase

from wwm_planner.domain.lines import CAPPED, GODSTATS
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.variant import Variant
from wwm_planner.retuning.outcomes import LibraryOdds, library_odds
from wwm_planner.solving.alternatives import (DIMENSIONS, MAX_SAME_SCORE_COUNTED, Alternative,
                                              AlternativeScore)
from wwm_planner.solving.solver import ProfileEffect
from wwm_planner.verification import ProfileResult, SharedPieceConflict, Verification

INDENT = "   "
NESTED_INDENT = INDENT * 2
DEEP_INDENT = INDENT * 3

# How each dimension is named in the report, and the order of the score line.
DIMENSION_NAMES = {
    "possible_changes": "possible",
    "guaranteed_changes": "guaranteed",
    "pieces_moved": "moved",
    "godstat_lines_lost": "godstats lost",
    "crit_precision_short": "Crit/Precision short",
    "changes_added_to_others": "added to others",
    "flagged_retunes": "flagged retunes",
}


def format_counts(counts: Mapping[str, int]) -> str:
    """{'Power': 2, 'Max Phys': 1} -> '2 Power, 1 Max Phys' (most first, then by name), the
    same format as the sheet's Resumen tab."""
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ", ".join(f"{count} {row}" for row, count in ordered)


def format_odds(odds: LibraryOdds) -> str:
    """'1 in 3', or '1 in 1–3' when flagged outcomes make the number of options uncertain."""
    if odds.fewest_options == odds.most_options:
        return f"{odds.hits} in {odds.most_options}"
    return f"{odds.hits} in {odds.fewest_options}–{odds.most_options}"


def format_score(score: AlternativeScore) -> str:
    """Every dimension, always: 'possible 1 · guaranteed 3 · moved 0 · …'."""
    return " · ".join(f"{name} {getattr(score, dimension)}"
                      for dimension, name in DIMENSION_NAMES.items())


def format_best_on(dimensions: Sequence[str]) -> str:
    if len(dimensions) == len(DIMENSIONS):
        return "every dimension"
    return ", ".join(DIMENSION_NAMES[dimension] for dimension in dimensions)


def deviation_labels(alternative: Alternative) -> list[str]:
    """'Crit short by 1', 'loses 1 DMG vs Boss (godstat)': every capped line or godstat the
    alternative leaves under the guide, if the retunes roll."""
    labels = [f"{row} short by {count}" for row, count in sorted(alternative.missing.items())
              if row in CAPPED]
    labels += [f"loses {count} {row} (godstat)"
               for row, count in sorted(alternative.missing.items()) if row in GODSTATS]
    return labels


def describe_variant(variant: Variant) -> str:
    """'as it is', or 'line 3 Agility → Power'."""
    if not variant.is_retune:
        return "as it is"
    return f"line {variant.line_number} {variant.old_line} → {variant.new_line}"


def effect_text(effect: ProfileEffect, numbers: Mapping[str, int]) -> str:
    """'also improves 3. Healer PvP (3 → 2)' or 'makes 5. Tanque PvE worse (2 → 3)'."""
    named = f"{numbers[effect.profile_name]}. {effect.profile_name}"
    counts = f"({effect.changes_before} → {effect.changes_after})"
    if effect.makes_worse:
        return f"makes {named} worse {counts}"
    return f"also improves {named} {counts}"


def same_score_text(count: int) -> str:
    if count > MAX_SAME_SCORE_COUNTED:
        return f"+more than {MAX_SAME_SCORE_COUNTED} options with the same values"
    return f"+{count} option{'s' if count != 1 else ''} with the same values"


class ReportPresenter:
    """Profiles are numbered in priority order; the number is information for the player and
    is repeated wherever another profile is named. Alternatives are lettered A, B, C…"""

    def render(self, verification: Verification,
               pieces: Mapping[str, Piece] | None = None) -> str:
        """pieces: when given, each retune shows every library's odds instead of only the
        libraries that can roll it."""
        numbers = {result.profile_name: result.priority for result in verification.profiles}
        lines: list[str] = []
        for result in verification.profiles:
            lines += self._profile_lines(result, numbers, pieces)
        if verification.conflicts:
            lines += self._conflict_lines(verification.conflicts, numbers)
        return "\n".join(lines)

    def _profile_lines(self, result: ProfileResult, numbers: Mapping[str, int],
                       pieces: Mapping[str, Piece] | None) -> list[str]:
        best = result.best_values
        lines = [f"## {result.priority}. {result.profile_name}: today {result.current_changes} "
                 f"→ possible {best['possible_changes']} · "
                 f"guaranteed {best['guaranteed_changes']}"]
        for letter, alternative in zip(ascii_uppercase, result.alternatives):
            lines += self._alternative_lines(letter, alternative, numbers, pieces)
        lines += [f"{INDENT}best on {DIMENSION_NAMES[dimension]}: see alternative not shown"
                  for dimension in result.best_not_shown]
        return lines

    def _alternative_lines(self, letter: str, alternative: Alternative,
                           numbers: Mapping[str, int],
                           pieces: Mapping[str, Piece] | None) -> list[str]:
        lines = [f"{INDENT}{letter}. {format_score(alternative.score)}"]
        if alternative.best_on:
            lines.append(f"{NESTED_INDENT}best on: {format_best_on(alternative.best_on)}")
        labels = deviation_labels(alternative)
        if labels:
            lines.append(f"{NESTED_INDENT}{' · '.join(labels)}")
        if alternative.missing or alternative.extra:
            prefix = "if the retunes roll: " if alternative.retunes else ""
            lines.append(f"{NESTED_INDENT}{prefix}missing "
                         f"{format_counts(alternative.missing) or 'nothing'} · "
                         f"extra {format_counts(alternative.extra) or 'nothing'}")
        for unequipped, equipped in alternative.swaps:
            lines.append(f"{NESTED_INDENT}equip {equipped} instead of {unequipped}")
        for retune in alternative.retunes:
            lines += self._retune_lines(retune, pieces)
            lines += [f"{DEEP_INDENT}{effect_text(effect, numbers)}"
                      for effect in alternative.effects.get(retune.piece_name, ())]
        if alternative.same_score_options:
            lines.append(f"{NESTED_INDENT}{same_score_text(alternative.same_score_options)}")
        return lines

    @staticmethod
    def _retune_lines(retune: Variant, pieces: Mapping[str, Piece] | None) -> list[str]:
        """The retune, then one line per soft-rule flag."""
        libraries = ", ".join(retune.libraries)
        if pieces is not None:
            odds = library_odds(pieces[retune.piece_name], retune.line_number, retune.new_line)
            libraries = " · ".join(f"{entry.library} {format_odds(entry)}" for entry in odds)
        lines = [f"{NESTED_INDENT}retune {retune.piece_name}: line {retune.line_number} "
                 f"{retune.old_line} → {retune.new_line} [{libraries}]"]
        lines += [f"{DEEP_INDENT}confirm in the in-game preview: {flag.reason} "
                  f"({flag.confidence.value})" for flag in retune.flags]
        return lines

    @staticmethod
    def _conflict_lines(conflicts: Sequence[SharedPieceConflict],
                        numbers: Mapping[str, int]) -> list[str]:
        """Shared pieces the A alternatives configure differently: what each profile wants."""
        lines = ["## Shared-piece conflicts between the A alternatives (the player decides)"]
        for conflict in conflicts:
            wanted = " · ".join(f"{numbers[name]}. {name} wants {describe_variant(variant)}"
                                for name, variant in conflict.proposals)
            lines.append(f"{INDENT}{conflict.piece_name}: {wanted}")
        return lines

"""Turns verification results into the report text that Claude explains to the player
(Presenter)."""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from wwm_planner.domain.piece import Piece
from wwm_planner.domain.variant import Variant
from wwm_planner.retuning.outcomes import LibraryOdds, library_odds
from wwm_planner.solving.solver import ProfileEffect
from wwm_planner.verification import ProfileResult, SharedPieceConflict, Verification

INDENT = "   "
NESTED_INDENT = INDENT * 2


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


def describe_variant(variant: Variant) -> str:
    """'as it is', or 'line 3 Agility → Power'."""
    if not variant.is_retune:
        return "as it is"
    return f"line {variant.line_number} {variant.old_line} → {variant.new_line}"


class ReportPresenter:
    """Profiles are numbered in priority order; the number is information for the player and
    is repeated wherever another profile is named."""

    def render(self, verification: Verification,
               pieces: Mapping[str, Piece] | None = None) -> str:
        """pieces: when given, each retune shows every library's odds instead of only the
        libraries that can roll it."""
        numbers = {result.profile_name: number
                   for number, result in enumerate(verification.profiles, start=1)}
        lines: list[str] = []
        for result in verification.profiles:
            lines += self._profile_lines(result, numbers, pieces)
        if verification.conflicts:
            lines += self._conflict_lines(verification.conflicts, numbers)
        return "\n".join(lines)

    def _profile_lines(self, result: ProfileResult, numbers: Mapping[str, int],
                       pieces: Mapping[str, Piece] | None) -> list[str]:
        lines = [f"## {numbers[result.profile_name]}. {result.profile_name}: today "
                 f"{result.current_changes} → best possible {result.best_changes}"]
        if result.missing or result.extra:
            lines.append(f"{INDENT}missing {format_counts(result.missing) or 'nothing'} · "
                         f"extra {format_counts(result.extra) or 'nothing'}")
        for unequipped, equipped in result.swaps:
            lines.append(f"{INDENT}equip {equipped} instead of {unequipped}")
        for retune in result.retunes:
            lines += self._retune_lines(retune, pieces)
            lines += [f"{NESTED_INDENT}{effect_text(effect, numbers)}"
                      for effect in result.effects.get(retune.piece_name, ())]
        if result.changes_if_godstat_dropped is not None:
            lines.append(f"{INDENT}dropping a godstat would lower it to "
                         f"{result.changes_if_godstat_dropped}")
        return lines

    @staticmethod
    def _retune_lines(retune: Variant, pieces: Mapping[str, Piece] | None) -> list[str]:
        """The retune, then one line per soft-rule flag."""
        libraries = ", ".join(retune.libraries)
        if pieces is not None:
            odds = library_odds(pieces[retune.piece_name], retune.line_number, retune.new_line)
            libraries = " · ".join(f"{entry.library} {format_odds(entry)}" for entry in odds)
        lines = [f"{INDENT}retune {retune.piece_name}: line {retune.line_number} "
                 f"{retune.old_line} → {retune.new_line} [{libraries}]"]
        lines += [f"{NESTED_INDENT}confirm in the in-game preview: {flag.reason} "
                  f"({flag.confidence.value})" for flag in retune.flags]
        return lines

    @staticmethod
    def _conflict_lines(conflicts: Sequence[SharedPieceConflict],
                        numbers: Mapping[str, int]) -> list[str]:
        """Shared pieces the proposals configure differently: what each profile wants."""
        lines = ["## Shared-piece conflicts (the player decides)"]
        for conflict in conflicts:
            wanted = " · ".join(f"{numbers[name]}. {name} wants {describe_variant(variant)}"
                                for name, variant in conflict.proposals)
            lines.append(f"{INDENT}{conflict.piece_name}: {wanted}")
        return lines


def effect_text(effect: ProfileEffect, numbers: Mapping[str, int]) -> str:
    """'also improves 3. Healer PvP (3 → 2)' or 'makes 5. Tanque PvE worse (2 → 3)'."""
    named = f"{numbers[effect.profile_name]}. {effect.profile_name}"
    counts = f"({effect.changes_before} → {effect.changes_after})"
    if effect.makes_worse:
        return f"makes {named} worse {counts}"
    return f"also improves {named} {counts}"

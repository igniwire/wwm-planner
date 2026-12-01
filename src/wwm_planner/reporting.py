"""Turns verification results into the report text that Claude explains to the player
(Presenter)."""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from wwm_planner.domain.piece import Piece
from wwm_planner.domain.variant import Variant
from wwm_planner.retuning.outcomes import LibraryOdds, library_odds
from wwm_planner.verification import ProfileResult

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


class ReportPresenter:
    def render(self, results: Sequence[ProfileResult],
               pieces: Mapping[str, Piece] | None = None) -> str:
        """pieces: when given, each retune shows every library's odds instead of only the
        libraries that can roll it."""
        lines: list[str] = []
        for result in results:
            lines += self._profile_lines(result, pieces)
        return "\n".join(lines)

    def _profile_lines(self, result: ProfileResult,
                       pieces: Mapping[str, Piece] | None) -> list[str]:
        lines = [f"## {result.profile_name}: today {result.current_changes} → "
                 f"best possible {result.best_changes}"]
        if result.missing or result.extra:
            lines.append(f"{INDENT}missing {format_counts(result.missing) or 'nothing'} · "
                         f"extra {format_counts(result.extra) or 'nothing'}")
        for unequipped, equipped in result.swaps:
            lines.append(f"{INDENT}equip {equipped} instead of {unequipped}")
        for retune in result.retunes:
            lines += self._retune_lines(retune, pieces)
            for worse in result.made_worse.get(retune.piece_name, ()):
                lines.append(f"{NESTED_INDENT}makes {worse.profile_name} worse "
                             f"({worse.changes_before} → {worse.changes_after}): player "
                             f"decides; lower-priority profiles below assume this retune is done")
        if result.made_worse:
            alternative = result.changes_without_making_others_worse
            lines.append(f"{INDENT}without making lower-priority profiles worse: "
                         f"{alternative if alternative is not None else 'no option'}")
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

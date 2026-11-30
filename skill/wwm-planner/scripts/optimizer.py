"""Where Winds Meet build optimizer (being migrated into the wwm_planner package).

Implements the skill's "full verification": for each profile, in priority order, finds the
combination of 8 inventory pieces (with each piece's possible retunes) that leaves the fewest
changes against its guide.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

from wwm_planner.domain import (ARMOR_SLOTS, CAPPED, GODSTATS, GUIDE_KEYS, KNOWN_LINES,  # noqa: F401
                                ORIGIN_ONLY, WEAPON_SLOTS, DataError,
                                NoSolution, Piece, Profile, Variant, changes, diff,
                                lines_of)
from wwm_planner.retuning import library_odds
from wwm_planner.solving import (MilpSolver, ProfileMadeWorse, SelectionRequest,
                                 profiles_made_worse)


@dataclass
class ProfileResult:
    profile: str
    current_changes: int
    best_changes: int
    selection: list[Variant]
    missing: dict[str, int]
    extra: dict[str, int]
    changes_if_godstat_dropped: int | None = None
    swaps: list[tuple[str, str]] = field(default_factory=list)  # (unequip, equip)
    # Retunes chosen for this profile that make lower-priority profiles worse (piece -> who).
    # The player decides on them; lower-priority results assume they are done.
    made_worse: dict[str, list[ProfileMadeWorse]] = field(default_factory=dict)
    changes_without_making_others_worse: int | None = None

    @property
    def retunes(self) -> list[Variant]:
        return [v for v in self.selection if v.is_retune]


# --- Validation ---------------------------------------------------------------------------

def validate(pieces: dict[str, Piece], profiles: list[Profile]) -> None:
    if not profiles:
        raise DataError("There are no profiles")
    for p in profiles:
        bad = set(p.guide) - GUIDE_KEYS
        if bad:
            raise DataError(f"The guide for {p.name} has unknown rows: {sorted(bad)}")
        total = sum(p.guide.values())
        if total != 40:
            raise DataError(f"The guide for {p.name} adds up to {total} lines (must be 40)")
        if any(v < 0 for v in p.guide.values()):
            raise DataError(f"The guide for {p.name} has negative values")
        missing = [x for x in p.equipped if x not in pieces]
        if missing:
            raise DataError(f"{p.name} has equipped pieces that are not in the inventory: {missing}")
        slots = [pieces[x].slot for x in p.equipped]
        if len(slots) != 8 or len(set(slots)) != 8:
            raise DataError(f"{p.name} has {len(slots)} equipped pieces in {len(set(slots))} slots "
                            f"(must be 8 pieces, one per slot)")
        if len([s for s in slots if s in WEAPON_SLOTS]) != 2:
            raise DataError(f"{p.name} must have exactly 2 weapons equipped")
    for pc in pieces.values():
        bad = [l for l in pc.lines if l not in KNOWN_LINES]
        if bad:
            raise DataError(f"{pc.name}: unknown line {bad} (typo?)")


def verify(pieces: dict[str, Piece], profiles: list[Profile]) -> list[ProfileResult]:
    """Full verification in priority order (the order of the list)."""
    validate(pieces, profiles)
    locked: dict[str, Variant] = {}
    results = []
    for position, p in enumerate(profiles):
        lower_priority = tuple(profiles[position + 1:])
        request = SelectionRequest(p, pieces, locked, lower_priority)
        sel = MilpSolver().solve(request)
        made_worse = {v.piece_name: profiles_made_worse(v, pieces, lower_priority)
                      for v in sel if v.is_retune and v.piece_name not in locked}
        made_worse = {name: worse for name, worse in made_worse.items() if worse}
        without_harm = None
        if made_worse:
            try:
                harmless = MilpSolver().solve(replace(request, allow_harmful_retunes=False))
                without_harm = changes(lines_of(harmless, pieces), p.guide)
            except NoSolution:
                pass
        lines = lines_of(sel, pieces)
        d = diff(lines, p.guide)
        cur_lines = lines_of(p.equipped, pieces)
        best = changes(lines, p.guide)
        alt = None
        try:
            rel = MilpSolver().solve(replace(request, keep_godstats=False))
            ch = changes(lines_of(rel, pieces), p.guide)
            if ch < best:
                alt = ch
        except NoSolution:
            pass
        swaps = []
        for v in sel:
            if v.piece_name not in p.equipped:
                out = [x for x in p.equipped if pieces[x].slot == pieces[v.piece_name].slot]
                swaps.append((out[0], v.piece_name))
        results.append(ProfileResult(
            profile=p.name, current_changes=changes(cur_lines, p.guide), best_changes=best,
            selection=sel, missing={k: -v for k, v in d.items() if v < 0},
            extra={k: v for k, v in d.items() if v > 0}, changes_if_godstat_dropped=alt,
            swaps=swaps, made_worse=made_worse, changes_without_making_others_worse=without_harm))
        for v in sel:
            locked.setdefault(v.piece_name, v)
    return results


def report(results: list[ProfileResult], pieces: dict[str, Piece] | None = None) -> str:
    out = []
    for r in results:
        out.append(f"## {r.profile}: today {r.current_changes} → best possible {r.best_changes}")
        if r.missing or r.extra:
            out.append(f"   missing {r.missing} · extra {r.extra}")
        for unequip, equip in r.swaps:
            out.append(f"   equip {equip} instead of {unequip}")
        for v in r.retunes:
            note = " (confirm in the in-game preview)" if v.confirm_in_preview else ""
            libs = ", ".join(v.libraries)
            if pieces is not None:
                odds = library_odds(pieces[v.piece_name], v.line_number, v.new_line)
                libs = " · ".join(f"{lib} 1 in {n}" for lib, _, n in odds)
            out.append(f"   retune {v.piece_name}: line {v.line_number} {v.old_line} → "
                       f"{v.new_line} [{libs}]{note}")
            for worse in r.made_worse.get(v.piece_name, []):
                out.append(f"      makes {worse.profile_name} worse ({worse.changes_before} → "
                           f"{worse.changes_after}): player decides; lower-priority profiles "
                           f"below assume this retune is done")
        if r.made_worse:
            alternative = (r.changes_without_making_others_worse
                           if r.changes_without_making_others_worse is not None else "no option")
            out.append(f"   without making lower-priority profiles worse: {alternative}")
        if r.changes_if_godstat_dropped is not None:
            out.append(f"   dropping a godstat would lower it to {r.changes_if_godstat_dropped}")
    return "\n".join(out)

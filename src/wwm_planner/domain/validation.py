"""Checks on the input data; every message tells the player what to fix."""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from wwm_planner.domain.catalog import DEFAULT_CATALOG, Catalog
from wwm_planner.domain.errors import DataError
from wwm_planner.domain.lines import FORMLESS_LINES, LINES_PER_BUILD, PATH_GUIDE_ROWS, PATHS
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.profile import Profile
from wwm_planner.domain.slots import PIECES_PER_BUILD, WEAPONS_PER_BUILD, is_weapon


def validate_inventory_and_profiles(pieces: Mapping[str, Piece],
                                    profiles: Sequence[Profile],
                                    catalog: Catalog = DEFAULT_CATALOG) -> None:
    """Raise DataError on the first problem found in the profiles or the inventory."""
    for piece in pieces.values():
        catalog.check_slot(piece.name, piece.slot)
    if not profiles:
        raise DataError("There are no profiles")
    for profile in profiles:
        _validate_guide(profile, catalog)
        _validate_equipped_pieces(profile, pieces)
        _validate_path(profile, pieces)
    for piece in pieces.values():
        _validate_piece_lines(piece, catalog)


def _validate_guide(profile: Profile, catalog: Catalog) -> None:
    unknown_rows = set(profile.guide) - catalog.guide_keys
    if unknown_rows:
        raise DataError(f"The guide for {profile.name} has unknown rows: {sorted(unknown_rows)}")
    total = sum(profile.guide.values())
    if total != LINES_PER_BUILD:
        raise DataError(f"The guide for {profile.name} adds up to {total} lines "
                        f"(must be {LINES_PER_BUILD})")
    if any(count < 0 for count in profile.guide.values()):
        raise DataError(f"The guide for {profile.name} has negative values")


def _validate_equipped_pieces(profile: Profile, pieces: Mapping[str, Piece]) -> None:
    not_in_inventory = [name for name in profile.equipped if name not in pieces]
    if not_in_inventory:
        raise DataError(f"{profile.name} has equipped pieces that are not in the inventory: "
                        f"{not_in_inventory}")
    slots = [pieces[name].slot for name in profile.equipped]
    if len(slots) != PIECES_PER_BUILD or len(set(slots)) != PIECES_PER_BUILD:
        raise DataError(f"{profile.name} has {len(slots)} equipped pieces in {len(set(slots))} "
                        f"slots (must be {PIECES_PER_BUILD} pieces, one per slot)")
    if len([slot for slot in slots if is_weapon(slot)]) != WEAPONS_PER_BUILD:
        raise DataError(f"{profile.name} must have exactly {WEAPONS_PER_BUILD} weapons equipped")


def _validate_path(profile: Profile, pieces: Mapping[str, Piece]) -> None:
    """A build needs its path when its guide asks for path lines or its pieces have Formless ones:
    a guess would count them in the wrong row."""
    if profile.path is not None:
        if profile.path not in PATHS:
            raise DataError(f"{profile.name}: unknown path '{profile.path}' "
                            f"(must be {', '.join(PATHS[:-1])} or {PATHS[-1]})")
        return
    reason = why_path_is_needed(profile, pieces)
    if reason:
        raise DataError(f"{profile.name} has no path and {reason}: ask the player which path the "
                        f"build uses ({', '.join(PATHS[:-1])} or {PATHS[-1]})")


def why_path_is_needed(profile: Profile, pieces: Mapping[str, Piece]) -> str | None:
    """Why this build cannot be counted without its path, or None when it can."""
    asked = sorted(row for row in PATH_GUIDE_ROWS if profile.guide.get(row, 0) > 0)
    if asked:
        return f"its guide asks for {', '.join(asked)}"
    formless = sorted(name for name in profile.equipped if FORMLESS_LINES & set(pieces[name].lines))
    return f"it equips Formless lines ({', '.join(formless)})" if formless else None


def _validate_piece_lines(piece: Piece, catalog: Catalog) -> None:
    unknown_lines = [line for line in piece.lines if line not in catalog.known_lines]
    if unknown_lines:
        raise DataError(f"{piece.name}: unknown line {unknown_lines} (typo?)")
    unknown_outcomes = sorted(outcome for outcome in piece.excluded_outcomes
                              if outcome not in catalog.known_lines)
    if unknown_outcomes:
        raise DataError(f"{piece.name}: unknown line {unknown_outcomes} recorded as retuned out "
                        f"(typo?)")

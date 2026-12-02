"""Checks on the input data; every message tells the player what to fix."""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from wwm_planner.domain.errors import DataError
from wwm_planner.domain.lines import GUIDE_KEYS, KNOWN_LINES, LINES_PER_BUILD
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.profile import Profile
from wwm_planner.domain.slots import PIECES_PER_BUILD, WEAPON_SLOTS, WEAPONS_PER_BUILD


def validate_inventory_and_profiles(pieces: Mapping[str, Piece],
                                    profiles: Sequence[Profile]) -> None:
    """Raise DataError on the first problem found in the profiles or the inventory."""
    if not profiles:
        raise DataError("There are no profiles")
    for profile in profiles:
        _validate_guide(profile)
        _validate_equipped_pieces(profile, pieces)
    for piece in pieces.values():
        _validate_piece_lines(piece)


def _validate_guide(profile: Profile) -> None:
    unknown_rows = set(profile.guide) - GUIDE_KEYS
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
    if len([slot for slot in slots if slot in WEAPON_SLOTS]) != WEAPONS_PER_BUILD:
        raise DataError(f"{profile.name} must have exactly {WEAPONS_PER_BUILD} weapons equipped")


def _validate_piece_lines(piece: Piece) -> None:
    unknown_lines = [line for line in piece.lines if line not in KNOWN_LINES]
    if unknown_lines:
        raise DataError(f"{piece.name}: unknown line {unknown_lines} (typo?)")
    unknown_outcomes = sorted(outcome for outcome in piece.excluded_outcomes
                              if outcome not in KNOWN_LINES)
    if unknown_outcomes:
        raise DataError(f"{piece.name}: unknown line {unknown_outcomes} recorded as retuned out "
                        f"(typo?)")

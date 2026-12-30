"""What a solver is asked, the options it chooses from, and its interface (Strategy)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING

from wwm_planner.domain.counting import changes, equipped_lines
from wwm_planner.domain.lines import count_key
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.profile import Profile
from wwm_planner.domain.variant import Variant
from wwm_planner.retuning.outcomes import piece_variants

if TYPE_CHECKING:
    from wwm_planner.solving.alternatives import Alternative


@dataclass(frozen=True)
class SelectionRequest:
    """Find the best 8 pieces for one profile, with the whole inventory (no piece is locked).

    other_profiles: every other profile; the changes a retune adds to them is a dimension of
        the score, and the report shows every retune's effect on them.
    """

    profile: Profile
    pieces: Mapping[str, Piece]
    other_profiles: tuple[Profile, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "pieces", MappingProxyType(dict(self.pieces)))
        object.__setattr__(self, "other_profiles", tuple(self.other_profiles))


class Solver(ABC):
    @abstractmethod
    def alternatives(self, request: SelectionRequest) -> tuple[Alternative, ...]:
        """Non-dominated alternatives, each with its selection in the profile's slot order:
        at least the best on every dimension."""


def profile_slots(request: SelectionRequest) -> list[str]:
    """The profile's slots, in the order of its equipped pieces."""
    return [request.pieces[name].slot for name in request.profile.equipped]


@dataclass(frozen=True)
class ProfileEffect:
    """How a retune changes another profile that equips the piece today: its change count
    with today's pieces, before and after the retune."""

    profile_name: str
    changes_before: int
    changes_after: int

    @property
    def makes_worse(self) -> bool:
        return self.changes_after > self.changes_before


def effects_on_other_profiles(variant: Variant, pieces: Mapping[str, Piece],
                              other_profiles: Sequence[Profile]) -> list[ProfileEffect]:
    """The other profiles that equip the piece today and whose change count this retune
    changes, in either direction."""
    effects = []
    for other in other_profiles:
        if variant.piece_name not in other.equipped:
            continue
        before = changes(equipped_lines(other.equipped, pieces), other.guide, other.path)
        others_lines = equipped_lines([name for name in other.equipped
                                       if name != variant.piece_name], pieces)
        after = changes(others_lines + list(variant.lines), other.guide, other.path)
        if after != before:
            effects.append(ProfileEffect(other.name, before, after))
    return effects


def candidate_variants(request: SelectionRequest) -> list[Variant]:
    """Every option the solver may pick, for the pieces in the profile's slots."""
    slots = profile_slots(request)
    retunes_allowed = not request.profile.on_hold
    candidates: list[Variant] = []
    for name, piece in request.pieces.items():
        if piece.slot not in slots:
            continue
        if retunes_allowed:
            candidates += [variant for variant in piece_variants(piece)
                           if retune_can_help(variant, request.profile)]
        else:
            candidates.append(Variant(name, tuple(piece.lines)))
    return candidates


def retune_can_help(variant: Variant, profile: Profile) -> bool:
    """False for a retune to a line the guide does not ask for, or to a line that counts as the
    one it replaces: compared with the piece as it is, it is never better on any dimension of
    the score, so it can never be part of a non-dominated alternative. Leaving it out only
    speeds up the search."""
    if variant.old_line is None or variant.new_line is None:    # not a retune
        return True
    new_row = count_key(variant.new_line, profile.path)
    return (profile.guide.get(new_row, 0) > 0
            and new_row != count_key(variant.old_line, profile.path))


def candidates_in_slot(request: SelectionRequest, candidates: Sequence[Variant],
                       slot: str) -> list[tuple[int, Variant]]:
    """(index in candidates, variant) for every candidate of a piece in that slot."""
    return [(index, variant) for index, variant in enumerate(candidates)
            if request.pieces[variant.piece_name].slot == slot]


def in_slot_order(request: SelectionRequest, selection: list[Variant]) -> list[Variant]:
    order = {slot: position for position, slot in enumerate(profile_slots(request))}
    return sorted(selection, key=lambda variant: order[request.pieces[variant.piece_name].slot])


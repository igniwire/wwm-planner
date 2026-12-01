"""What a solver is asked, the options it chooses from, and its interface (Strategy)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

from wwm_planner.domain.counting import changes, lines_of
from wwm_planner.domain.errors import NoSolution
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.profile import Profile
from wwm_planner.domain.variant import Variant
from wwm_planner.retuning.outcomes import piece_variants


@dataclass(frozen=True)
class SelectionRequest:
    """Find the best 8 pieces for one profile, with the whole inventory (no piece is locked).

    other_profiles: every other profile; with equal changes, a retune that makes one of them
        worse is avoided, and the report shows every retune's effect on them.
    keep_godstats: True = losing a godstat the guide asks for is not allowed.
    allow_retunes: False = pieces can only be used as they are.
    """

    profile: Profile
    pieces: Mapping[str, Piece]
    other_profiles: tuple[Profile, ...] = ()
    keep_godstats: bool = True
    allow_retunes: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "pieces", MappingProxyType(dict(self.pieces)))
        object.__setattr__(self, "other_profiles", tuple(self.other_profiles))


class Solver(ABC):
    @abstractmethod
    def solve(self, request: SelectionRequest) -> list[Variant]:
        """The selected variants, one per slot, in the profile's slot order.

        Raises NoSolution when no combination meets Crit, Precision (and the godstats when
        keep_godstats is set)."""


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
        before = changes(lines_of(other.equipped, pieces), other.guide)
        after = changes(lines_of([variant if name == variant.piece_name else name
                                  for name in other.equipped], pieces), other.guide)
        if after != before:
            effects.append(ProfileEffect(other.name, before, after))
    return effects


def harms_other_profiles(variant: Variant, pieces: Mapping[str, Piece],
                         other_profiles: Sequence[Profile]) -> bool:
    return any(effect.makes_worse
               for effect in effects_on_other_profiles(variant, pieces, other_profiles))


def candidate_variants(request: SelectionRequest) -> list[Variant]:
    """Every option the solver may pick, for the pieces in the profile's slots."""
    slots = profile_slots(request)
    retunes_allowed = request.allow_retunes and not request.profile.on_hold
    candidates: list[Variant] = []
    for name, piece in request.pieces.items():
        if piece.slot not in slots:
            continue
        if retunes_allowed:
            candidates += piece_variants(piece)
        else:
            candidates.append(Variant(name, tuple(piece.lines)))
    _ensure_every_slot_has_a_candidate(request, slots, candidates)
    return candidates


def _ensure_every_slot_has_a_candidate(request: SelectionRequest, slots: list[str],
                                       candidates: list[Variant]) -> None:
    covered = {request.pieces[variant.piece_name].slot for variant in candidates}
    for slot in slots:
        if slot not in covered:
            raise NoSolution(f"{request.profile.name}: there is no {slot} piece in the inventory")


def in_slot_order(request: SelectionRequest, selection: list[Variant]) -> list[Variant]:
    order = {slot: position for position, slot in enumerate(profile_slots(request))}
    return sorted(selection, key=lambda variant: order[request.pieces[variant.piece_name].slot])


def no_solution_message(request: SelectionRequest) -> str:
    return (f"{request.profile.name}: no combination meets Crit, Precision"
            + (" and the godstats" if request.keep_godstats else ""))

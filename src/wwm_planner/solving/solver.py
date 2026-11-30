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
    """Find the best 8 pieces for one profile.

    locked_variants: pieces fixed by a higher-priority profile; only usable as they ended up.
    other_profiles: the lower-priority profiles; a retune that makes one of them worse is
        avoided when an equally good option exists, and the player decides on it otherwise.
    keep_godstats: True = losing a godstat the guide asks for is not allowed.
    allow_retunes: False = pieces can only be used as they are.
    allow_harmful_retunes: False = retunes that make another profile worse are not offered
        (used to show the player the alternative).
    """

    profile: Profile
    pieces: Mapping[str, Piece]
    locked_variants: Mapping[str, Variant] = MappingProxyType({})
    other_profiles: tuple[Profile, ...] = ()
    keep_godstats: bool = True
    allow_retunes: bool = True
    allow_harmful_retunes: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "pieces", MappingProxyType(dict(self.pieces)))
        object.__setattr__(self, "locked_variants", MappingProxyType(dict(self.locked_variants)))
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
class ProfileMadeWorse:
    """A profile that a retune makes worse, with its change count before and after."""

    profile_name: str
    changes_before: int
    changes_after: int


def profiles_made_worse(variant: Variant, pieces: Mapping[str, Piece],
                        other_profiles: Sequence[Profile]) -> list[ProfileMadeWorse]:
    """The other profiles that use the piece today and that this retune makes worse."""
    made_worse = []
    for other in other_profiles:
        if variant.piece_name not in other.equipped:
            continue
        before = changes(lines_of(other.equipped, pieces), other.guide)
        after = changes(lines_of([variant if name == variant.piece_name else name
                                  for name in other.equipped], pieces), other.guide)
        if after > before:
            made_worse.append(ProfileMadeWorse(other.name, before, after))
    return made_worse


def harms_other_profiles(variant: Variant, pieces: Mapping[str, Piece],
                         other_profiles: Sequence[Profile]) -> bool:
    return bool(profiles_made_worse(variant, pieces, other_profiles))


def candidate_variants(request: SelectionRequest) -> list[Variant]:
    """Every option the solver may pick, for the pieces in the profile's slots."""
    slots = profile_slots(request)
    retunes_allowed = request.allow_retunes and not request.profile.on_hold
    candidates: list[Variant] = []
    for name, piece in request.pieces.items():
        if piece.slot not in slots:
            continue
        if name in request.locked_variants:
            candidates.append(request.locked_variants[name])
        elif retunes_allowed:
            candidates += [variant for variant in piece_variants(piece)
                           if request.allow_harmful_retunes or not variant.is_retune
                           or not harms_other_profiles(variant, request.pieces,
                                                       request.other_profiles)]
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

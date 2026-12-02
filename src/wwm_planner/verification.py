"""Full verification: every profile against the whole inventory, sharing one inventory
(Service)."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from wwm_planner.domain.counting import changes, equipped_lines
from wwm_planner.domain.inventory import Inventory
from wwm_planner.domain.validation import validate_inventory_and_profiles
from wwm_planner.domain.variant import Variant
from wwm_planner.solving.alternatives import Alternative, rank_alternatives
from wwm_planner.solving.solver import SelectionRequest, Solver


@dataclass(frozen=True)
class ProfileResult:
    """What the verification found for one profile.

    priority: 1 for the first profile; information for the player, never a constraint.
    alternatives: up to MAX_ALTERNATIVES non-dominated options, the best on each dimension
        first. best_values: the best value found on each dimension.
    best_not_shown: dimensions whose best alternative did not fit in the list.
    guide_derived_from: Profile.guide_derived_from, for the report."""

    profile_name: str
    priority: int
    current_changes: int
    alternatives: tuple[Alternative, ...]
    best_values: Mapping[str, int]
    best_not_shown: tuple[str, ...] = ()
    guide_derived_from: str | None = None


@dataclass(frozen=True)
class SharedPieceConflict:
    """A piece that two or more profiles' first alternatives configure differently.

    proposals: (profile name, variant) for every profile whose first alternative uses it."""

    piece_name: str
    proposals: tuple[tuple[str, Variant], ...]


@dataclass(frozen=True)
class Verification:
    """profiles: one result per profile, in the order given (priority, as information).
    conflicts: shared pieces the first alternatives configure differently; the player decides."""

    profiles: tuple[ProfileResult, ...]
    conflicts: tuple[SharedPieceConflict, ...]


class BuildVerifier:
    """Finds the alternatives of each profile with the whole inventory. No piece is locked by
    another profile: priority is information for the player, not a constraint."""

    def __init__(self, solver: Solver) -> None:
        self._solver = solver

    def verify(self, inventory: Inventory) -> Verification:
        pieces, profiles = inventory.pieces, inventory.profiles
        validate_inventory_and_profiles(pieces, profiles)
        results = tuple(
            self._verify_profile(priority, SelectionRequest(
                profile, pieces, tuple(other for other in profiles if other is not profile)))
            for priority, profile in enumerate(profiles, start=1))
        return Verification(results, shared_piece_conflicts(results))

    def _verify_profile(self, priority: int, request: SelectionRequest) -> ProfileResult:
        profile = request.profile
        ranked = rank_alternatives(self._solver.alternatives(request))
        return ProfileResult(
            profile_name=profile.name,
            priority=priority,
            current_changes=changes(equipped_lines(profile.equipped, request.pieces),
                                    profile.guide),
            alternatives=ranked.shown,
            best_values=ranked.best_values,
            best_not_shown=ranked.best_not_shown,
            guide_derived_from=profile.guide_derived_from)


def shared_piece_conflicts(results: Sequence[ProfileResult]) -> tuple[SharedPieceConflict, ...]:
    """Pieces whose lines differ between the profiles' first alternatives, in order of first
    appearance."""
    proposals: dict[str, list[tuple[str, Variant]]] = {}
    for result in results:
        for variant in result.alternatives[0].selection:
            proposals.setdefault(variant.piece_name, []).append((result.profile_name, variant))
    return tuple(SharedPieceConflict(name, tuple(found)) for name, found in proposals.items()
                 if len({variant.lines for _, variant in found}) > 1)

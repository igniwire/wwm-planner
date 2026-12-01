"""Full verification: every profile against the whole inventory, sharing one inventory
(Service)."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from types import MappingProxyType

from wwm_planner.domain.counting import changes, diff, lines_of
from wwm_planner.domain.errors import NoSolution
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.profile import Profile
from wwm_planner.domain.validation import validate_inventory_and_profiles
from wwm_planner.domain.variant import Variant
from wwm_planner.solving.milp_solver import MilpSolver
from wwm_planner.solving.solver import (ProfileEffect, SelectionRequest, Solver,
                                        effects_on_other_profiles)


@dataclass(frozen=True)
class ProfileResult:
    """What the verification found for one profile.

    swaps: (unequip, equip) pairs.
    changes_if_godstat_dropped: fewer changes reachable by losing a godstat, if any.
    effects: for each retune of this profile (piece name), how it changes every other profile
        that equips the piece today, either direction. The player decides.
    """

    profile_name: str
    current_changes: int
    best_changes: int
    selection: tuple[Variant, ...]
    missing: Mapping[str, int]
    extra: Mapping[str, int]
    changes_if_godstat_dropped: int | None = None
    swaps: tuple[tuple[str, str], ...] = ()
    effects: Mapping[str, tuple[ProfileEffect, ...]] = field(
        default_factory=lambda: MappingProxyType({}))

    @property
    def retunes(self) -> list[Variant]:
        return [variant for variant in self.selection if variant.is_retune]


@dataclass(frozen=True)
class SharedPieceConflict:
    """A piece that two or more profiles' proposals configure differently.

    proposals: (profile name, variant) for every profile whose proposal uses the piece."""

    piece_name: str
    proposals: tuple[tuple[str, Variant], ...]


@dataclass(frozen=True)
class Verification:
    """profiles: one result per profile, in the order given (priority, as information).
    conflicts: shared pieces the proposals configure differently; the player decides."""

    profiles: tuple[ProfileResult, ...]
    conflicts: tuple[SharedPieceConflict, ...]


class BuildVerifier:
    """Solves each profile with the whole inventory. No piece is locked by another profile:
    priority is information for the player, not a constraint."""

    def __init__(self, solver: Solver | None = None) -> None:
        self._solver = solver if solver is not None else MilpSolver()

    def verify(self, pieces: Mapping[str, Piece], profiles: Sequence[Profile]) -> Verification:
        validate_inventory_and_profiles(pieces, profiles)
        results = tuple(
            self._verify_profile(SelectionRequest(
                profile, pieces, tuple(other for other in profiles if other is not profile)))
            for profile in profiles)
        return Verification(results, shared_piece_conflicts(results))

    def _verify_profile(self, request: SelectionRequest) -> ProfileResult:
        profile, pieces = request.profile, request.pieces
        selection = self._solver.solve(request)
        best_changes = changes(lines_of(selection, pieces), profile.guide)
        difference = diff(lines_of(selection, pieces), profile.guide)
        return ProfileResult(
            profile_name=profile.name,
            current_changes=changes(lines_of(profile.equipped, pieces), profile.guide),
            best_changes=best_changes,
            selection=tuple(selection),
            missing=MappingProxyType({row: -count for row, count in difference.items()
                                      if count < 0}),
            extra=MappingProxyType({row: count for row, count in difference.items()
                                    if count > 0}),
            changes_if_godstat_dropped=self._changes_if_godstat_dropped(request, best_changes),
            swaps=self._swaps(request, selection),
            effects=MappingProxyType(self._retune_effects(request, selection)))

    def _changes_if_godstat_dropped(self, request: SelectionRequest,
                                    best_changes: int) -> int | None:
        try:
            selection = self._solver.solve(replace(request, keep_godstats=False))
        except NoSolution:
            return None
        fewer = changes(lines_of(selection, request.pieces), request.profile.guide)
        return fewer if fewer < best_changes else None

    @staticmethod
    def _retune_effects(request: SelectionRequest,
                        selection: list[Variant]) -> dict[str, tuple[ProfileEffect, ...]]:
        effects = {}
        for variant in selection:
            if not variant.is_retune:
                continue
            found = effects_on_other_profiles(variant, request.pieces, request.other_profiles)
            if found:
                effects[variant.piece_name] = tuple(found)
        return effects

    @staticmethod
    def _swaps(request: SelectionRequest,
               selection: list[Variant]) -> tuple[tuple[str, str], ...]:
        pieces, equipped = request.pieces, request.profile.equipped
        swaps = []
        for variant in selection:
            if variant.piece_name in equipped:
                continue
            slot = pieces[variant.piece_name].slot
            unequipped = next(name for name in equipped if pieces[name].slot == slot)
            swaps.append((unequipped, variant.piece_name))
        return tuple(swaps)


def shared_piece_conflicts(results: Sequence[ProfileResult]) -> tuple[SharedPieceConflict, ...]:
    """Pieces whose proposed lines differ between profiles, in order of first appearance."""
    proposals: dict[str, list[tuple[str, Variant]]] = {}
    for result in results:
        for variant in result.selection:
            proposals.setdefault(variant.piece_name, []).append((result.profile_name, variant))
    return tuple(SharedPieceConflict(name, tuple(found)) for name, found in proposals.items()
                 if len({variant.lines for _, variant in found}) > 1)

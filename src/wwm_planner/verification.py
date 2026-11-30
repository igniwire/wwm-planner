"""Full verification: every profile in priority order, sharing one inventory (Service)."""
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
from wwm_planner.solving.solver import (ProfileMadeWorse, SelectionRequest, Solver,
                                        profiles_made_worse)


@dataclass(frozen=True)
class ProfileResult:
    """What the verification found for one profile.

    swaps: (unequip, equip) pairs.
    changes_if_godstat_dropped: fewer changes reachable by losing a godstat, if any.
    made_worse: retunes chosen for this profile that make lower-priority profiles worse
        (piece name -> who). The player decides on them; lower-priority results assume they
        are done.
    changes_without_making_others_worse: the best change count without those retunes.
    """

    profile_name: str
    current_changes: int
    best_changes: int
    selection: tuple[Variant, ...]
    missing: Mapping[str, int]
    extra: Mapping[str, int]
    changes_if_godstat_dropped: int | None = None
    swaps: tuple[tuple[str, str], ...] = ()
    made_worse: Mapping[str, tuple[ProfileMadeWorse, ...]] = field(
        default_factory=lambda: MappingProxyType({}))
    changes_without_making_others_worse: int | None = None

    @property
    def retunes(self) -> list[Variant]:
        return [variant for variant in self.selection if variant.is_retune]


class BuildVerifier:
    """Solves each profile in priority order (the order of the list).

    A piece selected by a higher-priority profile is locked as it ended up for the profiles
    after it."""

    def __init__(self, solver: Solver | None = None) -> None:
        self._solver = solver if solver is not None else MilpSolver()

    def verify(self, pieces: Mapping[str, Piece],
               profiles: Sequence[Profile]) -> list[ProfileResult]:
        validate_inventory_and_profiles(pieces, profiles)
        locked: dict[str, Variant] = {}
        results = []
        for position, profile in enumerate(profiles):
            request = SelectionRequest(profile, pieces, locked, tuple(profiles[position + 1:]))
            result = self._verify_profile(request)
            results.append(result)
            for variant in result.selection:
                locked.setdefault(variant.piece_name, variant)
        return results

    def _verify_profile(self, request: SelectionRequest) -> ProfileResult:
        profile, pieces = request.profile, request.pieces
        selection = self._solver.solve(request)
        best_changes = changes(lines_of(selection, pieces), profile.guide)
        difference = diff(lines_of(selection, pieces), profile.guide)
        made_worse = self._retunes_that_make_others_worse(request, selection)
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
            made_worse=MappingProxyType(made_worse),
            changes_without_making_others_worse=(
                self._changes_without_making_others_worse(request) if made_worse else None))

    def _changes_if_godstat_dropped(self, request: SelectionRequest,
                                    best_changes: int) -> int | None:
        fewer = self._best_changes_or_none(replace(request, keep_godstats=False))
        return fewer if fewer is not None and fewer < best_changes else None

    def _changes_without_making_others_worse(self, request: SelectionRequest) -> int | None:
        return self._best_changes_or_none(replace(request, allow_harmful_retunes=False))

    def _best_changes_or_none(self, request: SelectionRequest) -> int | None:
        try:
            selection = self._solver.solve(request)
        except NoSolution:
            return None
        return changes(lines_of(selection, request.pieces), request.profile.guide)

    @staticmethod
    def _retunes_that_make_others_worse(
            request: SelectionRequest,
            selection: list[Variant]) -> dict[str, tuple[ProfileMadeWorse, ...]]:
        made_worse = {}
        for variant in selection:
            if not variant.is_retune or variant.piece_name in request.locked_variants:
                continue
            worse = profiles_made_worse(variant, request.pieces, request.other_profiles)
            if worse:
                made_worse[variant.piece_name] = tuple(worse)
        return made_worse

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

"""Reference solver: tries every combination. Only for small inventories; tests use it to
cross-check the production solver."""
from __future__ import annotations

from itertools import product

from wwm_planner.domain.counting import changes, diff
from wwm_planner.domain.errors import NoSolution
from wwm_planner.domain.lines import CAPPED, GODSTATS
from wwm_planner.domain.variant import Variant
from wwm_planner.solving.solver import (SelectionRequest, Solver, candidate_variants,
                                        no_solution_message, profile_slots)


class BruteForceSolver(Solver):
    """Returns a selection with the fewest changes; ignores the tie-break costs."""

    def solve(self, request: SelectionRequest) -> list[Variant]:
        candidates = candidate_variants(request)
        options_per_slot = [
            [v for v in candidates if request.pieces[v.piece_name].slot == slot]
            for slot in profile_slots(request)]
        best: list[Variant] | None = None
        best_changes = 0
        for combination in product(*options_per_slot):
            lines = [line for variant in combination for line in variant.lines]
            if not self._meets_constraints(request, lines):
                continue
            combination_changes = changes(lines, request.profile.guide)
            if best is None or combination_changes < best_changes:
                best, best_changes = list(combination), combination_changes
        if best is None:
            raise NoSolution(no_solution_message(request))
        return best

    @staticmethod
    def _meets_constraints(request: SelectionRequest, lines: list[str]) -> bool:
        guide = request.profile.guide
        difference = diff(lines, guide)
        if any(difference.get(row, 0) < 0 for row in CAPPED):
            return False
        if request.keep_godstats and any(difference.get(row, 0) < 0
                                         for row in GODSTATS if guide.get(row, 0) > 0):
            return False
        return True

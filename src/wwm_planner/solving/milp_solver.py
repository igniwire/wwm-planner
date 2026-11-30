"""Production solver: mixed-integer linear program (scipy MILP).

Variables, in this order:
- one binary per candidate variant (1 = selected);
- one "extra" count per guide row (lines over the guide);
- one "missing" count per guide row (lines under the guide).
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from wwm_planner.domain.counting import changes, lines_of
from wwm_planner.domain.errors import NoSolution
from wwm_planner.domain.lines import CAPPED, GODSTATS, LINES_PER_BUILD, count_key
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.profile import Profile
from wwm_planner.domain.variant import Variant
from wwm_planner.solving.solver import (SelectionRequest, Solver, candidate_variants,
                                        in_slot_order, no_solution_message, profile_slots)

# Objective weights. Each missing line is one change; it weighs more than every tie-break cost
# a selection can add up (8 pieces x (10 + 20 + 1) = 248), so fewer changes always wins and the
# costs below only decide between options with the same change count.
MISSING_LINE_COST = 1000
# Prefer not to retune.
RETUNE_COST = 10
# Avoid even more a retune that makes another profile using the piece worse.
HARMFUL_RETUNE_EXTRA_COST = 20
# Prefer the pieces equipped today.
SWAP_COST = 1

# A solved binary is "selected" when above this (the solver returns floats).
SELECTED_THRESHOLD = 0.5
MILP_SUCCESS = 0


def harms_other_profiles(variant: Variant, pieces: Mapping[str, Piece],
                         other_profiles: Sequence[Profile]) -> bool:
    """Does this retune make worse any other profile that uses the piece today?"""
    for other in other_profiles:
        if variant.piece_name not in other.equipped:
            continue
        before = lines_of(other.equipped, pieces)
        after = lines_of([variant if name == variant.piece_name else name
                          for name in other.equipped], pieces)
        if changes(after, other.guide) > changes(before, other.guide):
            return True
    return False


class MilpSolver(Solver):
    def solve(self, request: SelectionRequest) -> list[Variant]:
        candidates = candidate_variants(request)
        guide = request.profile.guide
        rows = sorted(set(guide) | {count_key(line) for v in candidates for line in v.lines})
        result = milp(
            self._objective(request, candidates, rows),
            constraints=self._constraints(request, candidates, rows),
            integrality=np.r_[np.ones(len(candidates)), np.zeros(2 * len(rows))],
            bounds=self._bounds(request, candidates, rows))
        if result.status != MILP_SUCCESS:
            raise NoSolution(no_solution_message(request))
        selection = [candidate for index, candidate in enumerate(candidates)
                     if result.x[index] > SELECTED_THRESHOLD]
        return in_slot_order(request, selection)

    @staticmethod
    def _variable_count(candidates: list[Variant], rows: list[str]) -> int:
        return len(candidates) + 2 * len(rows)

    def _objective(self, request: SelectionRequest, candidates: list[Variant],
                   rows: list[str]) -> np.ndarray:
        costs = np.zeros(self._variable_count(candidates, rows))
        for index, candidate in enumerate(candidates):
            costs[index] = self._tie_break_cost(request, candidate)
        costs[len(candidates) + len(rows):] = MISSING_LINE_COST
        return costs

    @staticmethod
    def _tie_break_cost(request: SelectionRequest, candidate: Variant) -> int:
        cost = 0
        if candidate.is_retune and candidate.piece_name not in request.locked_variants:
            cost += RETUNE_COST
            if harms_other_profiles(candidate, request.pieces, request.other_profiles):
                cost += HARMFUL_RETUNE_EXTRA_COST
        if candidate.piece_name not in request.profile.equipped:
            cost += SWAP_COST
        return cost

    def _constraints(self, request: SelectionRequest, candidates: list[Variant],
                     rows: list[str]) -> LinearConstraint:
        size = self._variable_count(candidates, rows)
        matrix, lower, upper = [], [], []

        def add(coefficients: np.ndarray, low: float, high: float) -> None:
            matrix.append(coefficients)
            lower.append(low)
            upper.append(high)

        for slot in profile_slots(request):                 # exactly one piece per slot
            coefficients = np.zeros(size)
            coefficients[[i for i, v in enumerate(candidates)
                          if request.pieces[v.piece_name].slot == slot]] = 1
            add(coefficients, 1, 1)
        for name in {v.piece_name for v in candidates}:     # at most one variant per piece
            coefficients = np.zeros(size)
            coefficients[[i for i, v in enumerate(candidates) if v.piece_name == name]] = 1
            add(coefficients, 0, 1)
        guide = request.profile.guide
        for row_index, row in enumerate(rows):              # lines - extra + missing = guide
            coefficients = np.zeros(size)
            for i, candidate in enumerate(candidates):
                coefficients[i] = sum(1 for line in candidate.lines if count_key(line) == row)
            coefficients[len(candidates) + row_index] = -1
            coefficients[len(candidates) + len(rows) + row_index] = 1
            add(coefficients, guide.get(row, 0), guide.get(row, 0))
        return LinearConstraint(np.array(matrix), lower, upper)

    def _bounds(self, request: SelectionRequest, candidates: list[Variant],
                rows: list[str]) -> Bounds:
        upper = np.ones(self._variable_count(candidates, rows))
        upper[len(candidates):] = LINES_PER_BUILD
        guide = request.profile.guide
        for row_index, row in enumerate(rows):
            must_not_be_missing = row in CAPPED or (
                request.keep_godstats and row in GODSTATS and guide.get(row, 0) > 0)
            if must_not_be_missing:
                upper[len(candidates) + len(rows) + row_index] = 0
        return Bounds(np.zeros(len(upper)), upper)

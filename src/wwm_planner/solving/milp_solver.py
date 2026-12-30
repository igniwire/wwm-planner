"""Production solver: mixed-integer linear programs (scipy MILP).

Base variables, in this order:
- one binary per candidate variant (1 = selected);
- per guide row, the lines over and under the guide if the retunes roll ("extra", "missing");
- per guide row, the same with the pieces as they are ("guaranteed extra", "guaranteed missing").
Each dimension of the score is a linear expression of these variables.

Search, so every alternative found is non-dominated:
1. For each dimension in table order, the best on it that beats every alternative found so far
   on that dimension (none = an alternative found already is the best on it).
2. Then, up to MAX_ALTERNATIVES, the best on possible changes among the alternatives no found
   one dominates (one binary per found alternative and dimension: "at least 1 less here").
Each search minimizes its dimension first, then the sum of all dimensions (so the result is
non-dominated), then the tie-break.
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from wwm_planner.domain.errors import SolverError
from wwm_planner.domain.lines import CAPPED, LINES_PER_BUILD, count_key
from wwm_planner.domain.variant import Variant
from wwm_planner.solving.alternatives import (DIMENSIONS, MAX_ALTERNATIVES,
                                              MAX_SAME_SCORE_COUNTED, Alternative,
                                              AlternativeScore, Scorer, asked_godstats,
                                              build_alternative, is_moved, names_its_outcome,
                                              tie_break_cost)
from wwm_planner.solving.solver import (SelectionRequest, Solver, candidate_variants,
                                        candidates_in_slot, in_slot_order, profile_slots)

# HiGHS stops at a relative gap of 1e-4 by default, too coarse for the tie-break weights.
SOLVER_OPTIONS = {"mip_rel_gap": 0}
# A solved binary is "selected" when above this (the solver returns floats).
SELECTED_THRESHOLD = 0.5
# scipy.optimize.milp statuses; any other one (a limit, numerical difficulties) is no answer.
MILP_SUCCESS = 0
MILP_INFEASIBLE = 2
# Lines a selection can lack or have over the guide on one row, at most.
ROW_BOUND = LINES_PER_BUILD
# Blocks of row variables after the candidate binaries.
ROW_BLOCKS = 4
EXTRA, MISSING, GUARANTEED_EXTRA, GUARANTEED_MISSING = range(ROW_BLOCKS)


@dataclass(frozen=True)
class _Constraint:
    """low <= sum(coefficient * variable) <= high. Indices past the base variables are extra
    binaries added for this solve."""

    coefficients: dict[int, float]
    low: float
    high: float


class MilpSolver(Solver):
    def alternatives(self, request: SelectionRequest) -> tuple[Alternative, ...]:
        model = _Model(request)
        found: list[list[Variant]] = []
        scores: list[AlternativeScore] = []

        def add(selection: list[Variant]) -> None:
            found.append(selection)
            scores.append(model.scorer.score(selection))

        for dimension in DIMENSIONS:
            best_found = min((getattr(score, dimension) for score in scores), default=None)
            if best_found == 0:
                continue
            bound = None if best_found is None else best_found - 1
            selection = model.best(dimension, model.at_most(dimension, bound))
            if selection is not None:
                add(selection)
        # After step 1 the best value of every dimension is among the scores found.
        best_values = [min(values) for values in zip(*(score.values() for score in scores),
                                                      strict=True)]
        while len(found) < MAX_ALTERNATIVES:
            selection = model.best("possible_changes",
                                   model.not_dominated_by(scores, best_values))
            if selection is None:
                break
            add(selection)
        return tuple(build_alternative(model.scorer, selection, score,
                                       model.count_same_score(selection, score))
                     for selection, score in zip(found, scores, strict=True))


class _Model:
    def __init__(self, request: SelectionRequest) -> None:
        self.request = request
        self.scorer = Scorer(request)
        self.candidates = candidate_variants(request)
        self.rows = sorted(set(request.profile.guide)
                           | {count_key(line, request.profile.path) for variant in self.candidates
                              for line in variant.lines + self._as_it_is(variant)})
        self.size = len(self.candidates) + ROW_BLOCKS * len(self.rows)
        self.base = self._base_constraints()
        self.dimensions = self._dimension_vectors()
        self.upper_bounds = {dimension: self._upper_bound(dimension) for dimension in DIMENSIONS}
        self.tie_break = self._per_variant(
            lambda v: tie_break_cost(v, self.scorer.effects(v)))
        # The objective is lexicographic: the dimension searched, then the sum of all
        # dimensions, then the tie-break. Each weight is larger than the most everything after
        # it can add up for this request, so a lower level never outweighs a higher one.
        self.score_sum_weight = self._most_per_slot(self.tie_break) + 1
        self.primary_weight = self.score_sum_weight * (sum(self.upper_bounds.values()) + 1)

    def _row_variable(self, block: int, row_index: int) -> int:
        return len(self.candidates) + block * len(self.rows) + row_index

    def _as_it_is(self, variant: Variant) -> tuple[str, ...]:
        return tuple(self.request.pieces[variant.piece_name].lines)

    # --- constraints -------------------------------------------------------------------------

    def _base_constraints(self) -> list[_Constraint]:
        guide, path = self.request.profile.guide, self.request.profile.path
        constraints = []
        for slot in profile_slots(self.request):                       # one piece per slot
            constraints.append(_Constraint(
                {i: 1 for i, _ in candidates_in_slot(self.request, self.candidates, slot)}, 1, 1))
        for name in {v.piece_name for v in self.candidates}:           # one variant per piece
            constraints.append(_Constraint(
                {i: 1 for i, v in enumerate(self.candidates) if v.piece_name == name}, 0, 1))
        line_sources: tuple[tuple[int, Callable[[Variant], Sequence[str]]], ...] = (
            (EXTRA, lambda v: v.lines), (GUARANTEED_EXTRA, self._as_it_is))
        for row_index, row in enumerate(self.rows):    # lines - extra + missing = guide, twice
            for extra_block, lines_source in line_sources:
                coefficients: dict[int, float] = {
                    i: sum(1 for line in lines_source(v) if count_key(line, path) == row)
                    for i, v in enumerate(self.candidates)}
                coefficients[self._row_variable(extra_block, row_index)] = -1
                coefficients[self._row_variable(extra_block + 1, row_index)] = 1
                constraints.append(_Constraint(coefficients, guide.get(row, 0),
                                               guide.get(row, 0)))
        return constraints

    def _missing_on(self, block: int, rows: Collection[str]) -> np.ndarray:
        vector = np.zeros(self.size)
        for row_index, row in enumerate(self.rows):
            if row in rows:
                vector[self._row_variable(block, row_index)] = 1
        return vector

    def _per_variant(self, term: Callable[[Variant], int]) -> np.ndarray:
        vector = np.zeros(self.size)
        for index, candidate in enumerate(self.candidates):
            vector[index] = term(candidate)
        return vector

    def _dimension_vectors(self) -> dict[str, np.ndarray]:
        return {
            "guaranteed_changes": self._missing_on(GUARANTEED_MISSING, self.rows),
            "possible_changes": self._missing_on(MISSING, self.rows),
            "pieces_moved": self._per_variant(lambda v: is_moved(self.request, v)),
            "godstat_lines_lost": self._missing_on(MISSING,
                                                   asked_godstats(self.request.profile.guide)),
            "crit_precision_short": self._missing_on(MISSING, CAPPED),
            "changes_added_to_others": self._per_variant(self.scorer.added_to_others),
            "flagged_retunes": self._per_variant(names_its_outcome),
        }

    def _upper_bound(self, dimension: str) -> int:
        """The most a dimension can take: per slot, the largest term of its candidates; on the
        rows, the lines the guide asks for (nothing can lack more)."""
        vector = self.dimensions[dimension]
        guide = self.request.profile.guide
        per_slot = self._most_per_slot(vector)
        on_rows = sum(guide.get(row, 0) for row_index, row in enumerate(self.rows)
                      if any(vector[self._row_variable(block, row_index)]
                             for block in (MISSING, GUARANTEED_MISSING)))
        return round(per_slot + on_rows)

    def _most_per_slot(self, vector: np.ndarray) -> float:
        """The most the candidate terms of `vector` can add up: the largest in each slot."""
        return sum(max((vector[i] for i, _ in
                        candidates_in_slot(self.request, self.candidates, slot)), default=0)
                   for slot in profile_slots(self.request))

    def _on_dimension(self, dimension: str, low: float, high: float) -> _Constraint:
        vector = self.dimensions[dimension]
        return _Constraint({i: value for i, value in enumerate(vector) if value}, low, high)

    def at_most(self, dimension: str, bound: int | None) -> list[_Constraint]:
        return [] if bound is None else [self._on_dimension(dimension, -np.inf, bound)]

    def not_dominated_by(self, scores: Sequence[AlternativeScore],
                         best_values: Sequence[int]) -> list[_Constraint]:
        """For each score, at least 1 less on some dimension: one binary per dimension that
        switches "dimension <= value - 1" on. Off, the bound is the dimension's upper bound
        (the tightest that is always true, so the relaxation stays strong). A dimension where
        the score already has the best value cannot be beaten and gets no binary."""
        constraints = []
        binary = self.size
        for score in scores:
            switches: dict[int, float] = {}
            for dimension, value, best in zip(DIMENSIONS, score.values(), best_values,
                                              strict=True):
                slack = self.upper_bounds[dimension] - (value - 1)
                if value <= best or slack <= 0:
                    continue
                row = self._on_dimension(dimension, -np.inf, value - 1 + slack)
                row.coefficients[binary] = slack
                constraints.append(row)
                switches[binary] = 1
                binary += 1
            constraints.append(_Constraint(switches, 1, np.inf))
        return constraints

    def _same_score(self, score: AlternativeScore,
                    excluded: Sequence[list[int]]) -> list[_Constraint]:
        constraints = [self._on_dimension(dimension, value, value)
                       for dimension, value in zip(DIMENSIONS, score.values(), strict=True)]
        constraints += [_Constraint({i: 1 for i in chosen}, -np.inf, len(chosen) - 1)
                        for chosen in excluded]
        return constraints

    # --- solving -----------------------------------------------------------------------------

    def best(self, dimension: str, extra: list[_Constraint]) -> list[Variant] | None:
        """The best selection on `dimension`, then on the sum of all dimensions, then the
        tie-break; None when `extra` leaves nothing."""
        objective = (self.primary_weight * self.dimensions[dimension]
                     + self.score_sum_weight * sum(self.dimensions.values()) + self.tie_break)
        solution = self._solve(objective, extra)
        return None if solution is None else self._selection(solution)

    def count_same_score(self, selection: list[Variant], score: AlternativeScore) -> int:
        """Other selections with exactly this score; MAX_SAME_SCORE_COUNTED + 1 means "more"."""
        excluded = [self._indices(selection)]
        while len(excluded) <= MAX_SAME_SCORE_COUNTED + 1:
            other = self._solve(self.tie_break, self._same_score(score, excluded))
            if other is None:
                break
            excluded.append(self._indices(self._selection(other)))
        return len(excluded) - 1

    def _indices(self, selection: list[Variant]) -> list[int]:
        return [self.candidates.index(variant) for variant in selection]

    def _selection(self, solution: np.ndarray) -> list[Variant]:
        chosen = [candidate for index, candidate in enumerate(self.candidates)
                  if solution[index] > SELECTED_THRESHOLD]
        return in_slot_order(self.request, chosen)

    def _solve(self, objective: np.ndarray, extra: list[_Constraint]) -> np.ndarray | None:
        """None only when the solver proved that no selection meets the constraints. Raises
        SolverError when it gave up: taken as "none", it would hide options without a word."""
        constraints = self.base + extra
        total = max([self.size - 1] + [index for c in extra for index in c.coefficients]) + 1
        matrix = np.zeros((len(constraints), total))
        for row, constraint in enumerate(constraints):
            for index, value in constraint.coefficients.items():
                matrix[row, index] = value
        binary = np.zeros(total, dtype=bool)
        binary[:len(self.candidates)] = True
        binary[self.size:] = True
        upper = np.where(binary, 1.0, float(ROW_BOUND))
        result = milp(np.r_[objective, np.zeros(total - self.size)],
                      constraints=LinearConstraint(matrix, [c.low for c in constraints],
                                                   [c.high for c in constraints]),
                      integrality=binary.astype(float), bounds=Bounds(np.zeros(total), upper),
                      options=SOLVER_OPTIONS)
        if result.status == MILP_INFEASIBLE:
            return None
        if result.status != MILP_SUCCESS:
            raise SolverError(f"the solver stopped without an answer ({result.message}). The sheet "
                              f"is not the problem: run it again, and report it if it repeats")
        return result.x

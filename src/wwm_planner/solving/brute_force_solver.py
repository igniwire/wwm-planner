"""Reference solver: tries every combination. Only for small inventories; tests use it to
cross-check the production solver."""
from __future__ import annotations

from itertools import product

from wwm_planner.domain.variant import Variant
from wwm_planner.solving.alternatives import (Alternative, AlternativeScore, Scorer,
                                              build_alternative)
from wwm_planner.solving.solver import (SelectionRequest, Solver, candidate_variants,
                                        candidates_in_slot, profile_slots)


class BruteForceSolver(Solver):
    """Returns every non-dominated alternative (the complete set, unlike the production
    solver). Among selections with the same score it keeps the one the tie-break prefers and
    counts the others."""

    def alternatives(self, request: SelectionRequest) -> tuple[Alternative, ...]:
        scorer = Scorer(request)
        best_per_score: dict[AlternativeScore, tuple[int, list[Variant]]] = {}
        same_score: dict[AlternativeScore, int] = {}
        for combination in self._combinations(request):
            score = scorer.score(combination)
            cost = scorer.tie_break(combination)
            same_score[score] = same_score.get(score, -1) + 1
            if score not in best_per_score or cost < best_per_score[score][0]:
                best_per_score[score] = (cost, list(combination))
        non_dominated = [score for score in best_per_score
                         if not any(other.dominates(score) for other in best_per_score)]
        return tuple(build_alternative(scorer, best_per_score[score][1], score, same_score[score])
                     for score in non_dominated)

    @staticmethod
    def _combinations(request: SelectionRequest):
        candidates = candidate_variants(request)
        options_per_slot = [
            [variant for _, variant in candidates_in_slot(request, candidates, slot)]
            for slot in profile_slots(request)]
        return product(*options_per_slot)

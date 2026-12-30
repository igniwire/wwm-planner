"""Alternatives: a profile's 8 pieces plus the retunes they need, scored on seven dimensions.

Every dimension counts something the player gives up; lower is better. An alternative is shown
when no other one is equal or better on every dimension and better on at least one
(non-dominated). Library odds are information, not a dimension: the tool optimizes line counts,
not probabilities.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, fields, replace
from types import MappingProxyType

from wwm_planner.domain.counting import changes, diff, equipped_lines, lines_of
from wwm_planner.domain.lines import CAPPED, is_godstat
from wwm_planner.domain.profile import Profile
from wwm_planner.domain.slots import PIECES_PER_BUILD
from wwm_planner.domain.variant import Variant
from wwm_planner.solving.solver import (ProfileEffect, SelectionRequest,
                                        effects_on_other_profiles)

# How many alternatives a profile shows at most.
MAX_ALTERNATIVES = 5
# Other selections with the same score the production solver counts per alternative; one
# more than this is reported as "more than". Each one costs a solve.
MAX_SAME_SCORE_COUNTED = 9

# Tie-break between alternatives with the same score, in this order: no retune that makes
# another profile worse, no outcome a soft rule flags, no retune, retunes that also improve
# another profile. Each weight is larger than the most the ones after it can add up over a
# whole build, so the order holds (1, 9, 81, 729).
NO_IMPROVEMENT_TO_OTHERS_COST = 1
RETUNE_COST = PIECES_PER_BUILD * NO_IMPROVEMENT_TO_OTHERS_COST + 1
FLAGGED_OUTCOME_EXTRA_COST = (
    PIECES_PER_BUILD * (RETUNE_COST + NO_IMPROVEMENT_TO_OTHERS_COST) + 1)
HARMFUL_RETUNE_EXTRA_COST = (
    PIECES_PER_BUILD
    * (FLAGGED_OUTCOME_EXTRA_COST + RETUNE_COST + NO_IMPROVEMENT_TO_OTHERS_COST) + 1)


@dataclass(frozen=True)
class AlternativeScore:
    """guaranteed_changes: with the pieces as they are (no retune done).
    possible_changes: if every retune rolls as wanted.
    pieces_moved: pieces not equipped today.
    godstat_lines_lost, crit_precision_short: lines under the guide, if the retunes roll.
    changes_added_to_others: per retune, the changes it adds to every other profile it makes
        worse (approximate when two retunes hit the same profile).
    flagged_retunes: retunes whose outcome a soft rule names as one that may not roll."""

    guaranteed_changes: int
    possible_changes: int
    pieces_moved: int
    godstat_lines_lost: int
    crit_precision_short: int
    changes_added_to_others: int
    flagged_retunes: int

    def values(self) -> tuple[int, ...]:
        return tuple(getattr(self, dimension) for dimension in DIMENSIONS)

    @property
    def total(self) -> int:
        return sum(self.values())

    def dominates(self, other: AlternativeScore) -> bool:
        mine, theirs = self.values(), other.values()
        return mine != theirs and all(a <= b for a, b in zip(mine, theirs, strict=True))


# The dimensions, in table order (the fields of AlternativeScore): the best alternative on each
# is shown first, in this order.
DIMENSIONS: tuple[str, ...] = tuple(dimension.name for dimension in fields(AlternativeScore))


@dataclass(frozen=True)
class Alternative:
    """One option for a profile.

    best_on: the dimensions on which it is the best shown option.
    missing, extra: against the guide, if the retunes roll.
    swaps: (unequip, equip) pairs. effects: per retuned piece, how it changes other profiles.
    same_score_options: other selections with exactly the same score (not shown)."""

    selection: tuple[Variant, ...]
    score: AlternativeScore
    missing: Mapping[str, int]
    extra: Mapping[str, int]
    swaps: tuple[tuple[str, str], ...] = ()
    effects: Mapping[str, tuple[ProfileEffect, ...]] = field(
        default_factory=lambda: MappingProxyType({}))
    best_on: tuple[str, ...] = ()
    same_score_options: int = 0

    @property
    def retunes(self) -> list[Variant]:
        return [variant for variant in self.selection if variant.is_retune]


# --- Per-variant terms (shared by both solvers, so they score the same way) ---------------

def is_moved(request: SelectionRequest, variant: Variant) -> bool:
    return variant.piece_name not in request.profile.equipped


def names_its_outcome(variant: Variant) -> bool:
    """A soft rule names this retune's outcome as one that may not roll."""
    return any(flag.names_the_outcome for flag in variant.flags)


def tie_break_cost(variant: Variant, effects: Sequence[ProfileEffect]) -> int:
    """effects: Scorer.effects(variant), passed in because they are slow to compute."""
    if not variant.is_retune:
        return 0
    cost = RETUNE_COST
    if variant.flags:
        cost += FLAGGED_OUTCOME_EXTRA_COST
    if any(effect.makes_worse for effect in effects):
        cost += HARMFUL_RETUNE_EXTRA_COST
    if all(effect.makes_worse for effect in effects):    # improves no other profile
        cost += NO_IMPROVEMENT_TO_OTHERS_COST
    return cost


def asked_godstats(guide: Mapping[str, int]) -> frozenset[str]:
    """The godstats the guide asks for: only those can be lost."""
    return frozenset(row for row, count in guide.items() if is_godstat(row) and count > 0)


# --- Scoring and building -----------------------------------------------------------------

def lines_short(lines: Sequence[str], profile: Profile, rows: frozenset[str]) -> int:
    difference = diff(lines, profile.guide, profile.path)
    return sum(-difference.get(row, 0) for row in rows if difference.get(row, 0) < 0)


class Scorer:
    """Scores selections for one request, remembering each variant's effect on the other
    profiles (the slow part)."""

    def __init__(self, request: SelectionRequest) -> None:
        self.request = request
        self._asked_godstats = asked_godstats(request.profile.guide)
        self._effects: dict[Variant, tuple[ProfileEffect, ...]] = {}

    def effects(self, variant: Variant) -> tuple[ProfileEffect, ...]:
        """How this retune changes the other profiles that equip the piece today."""
        if variant not in self._effects:
            self._effects[variant] = (
                tuple(effects_on_other_profiles(variant, self.request.pieces,
                                                self.request.other_profiles))
                if variant.is_retune else ())
        return self._effects[variant]

    def added_to_others(self, variant: Variant) -> int:
        return sum(effect.changes_after - effect.changes_before
                   for effect in self.effects(variant) if effect.makes_worse)

    def score(self, selection: Sequence[Variant]) -> AlternativeScore:
        pieces, profile = self.request.pieces, self.request.profile
        possible = lines_of(selection)
        guaranteed = equipped_lines([variant.piece_name for variant in selection], pieces)
        return AlternativeScore(
            guaranteed_changes=changes(guaranteed, profile.guide, profile.path),
            possible_changes=changes(possible, profile.guide, profile.path),
            pieces_moved=sum(is_moved(self.request, variant) for variant in selection),
            godstat_lines_lost=lines_short(possible, profile, self._asked_godstats),
            crit_precision_short=lines_short(possible, profile, CAPPED),
            changes_added_to_others=sum(self.added_to_others(variant) for variant in selection),
            flagged_retunes=sum(names_its_outcome(variant) for variant in selection))

    def tie_break(self, selection: Sequence[Variant]) -> int:
        return sum(tie_break_cost(variant, self.effects(variant))
                   for variant in selection)


def build_alternative(scorer: Scorer, selection: Sequence[Variant], score: AlternativeScore,
                      same_score_options: int = 0) -> Alternative:
    """score: scorer.score(selection), already computed by the solver."""
    request = scorer.request
    difference = diff(lines_of(selection), request.profile.guide, request.profile.path)
    return Alternative(
        selection=tuple(selection),
        score=score,
        missing=MappingProxyType({row: -count for row, count in difference.items()
                                  if count < 0}),
        extra=MappingProxyType({row: count for row, count in difference.items() if count > 0}),
        swaps=swaps(request, selection),
        effects=MappingProxyType(retune_effects(scorer, selection)),
        same_score_options=same_score_options)


def swaps(request: SelectionRequest,
          selection: Sequence[Variant]) -> tuple[tuple[str, str], ...]:
    pieces, equipped = request.pieces, request.profile.equipped
    found = []
    for variant in selection:
        if variant.piece_name in equipped:
            continue
        slot = pieces[variant.piece_name].slot
        unequipped = next(name for name in equipped if pieces[name].slot == slot)
        found.append((unequipped, variant.piece_name))
    return tuple(found)


def retune_effects(scorer: Scorer,
                   selection: Sequence[Variant]) -> dict[str, tuple[ProfileEffect, ...]]:
    """Per retuned piece of the selection, its effects on other profiles (pieces with none are
    left out)."""
    return {variant.piece_name: scorer.effects(variant)
            for variant in selection if scorer.effects(variant)}


# --- Ranking ------------------------------------------------------------------------------

@dataclass(frozen=True)
class RankedAlternatives:
    """shown: up to MAX_ALTERNATIVES, the best on each dimension first (table order), then the
    rest by possible changes. best_values: the best value found on each dimension.
    best_not_shown: dimensions whose best alternative did not fit."""

    shown: tuple[Alternative, ...]
    best_values: Mapping[str, int]
    best_not_shown: tuple[str, ...]


def rank_alternatives(found: Sequence[Alternative]) -> RankedAlternatives:
    order = list(range(len(found)))
    best_on: dict[int, list[str]] = {}
    for dimension in DIMENSIONS:
        best = min(order, key=lambda i: (getattr(found[i].score, dimension),
                                         found[i].score.total, i))
        best_on.setdefault(best, []).append(dimension)
    leaders = list(best_on)
    rest = sorted((i for i in order if i not in best_on),
                  key=lambda i: (found[i].score.possible_changes, found[i].score.total, i))
    chosen = (leaders + rest)[:MAX_ALTERNATIVES]
    shown = tuple(_with_best_on(found[i], best_on.get(i, ())) for i in chosen)
    not_shown = tuple(dimension for i in leaders if i not in chosen for dimension in best_on[i])
    best_values = MappingProxyType({
        dimension: min(getattr(alternative.score, dimension) for alternative in found)
        for dimension in DIMENSIONS})
    return RankedAlternatives(shown, best_values, not_shown)


def _with_best_on(alternative: Alternative, dimensions: Sequence[str]) -> Alternative:
    return replace(alternative, best_on=tuple(dimensions))

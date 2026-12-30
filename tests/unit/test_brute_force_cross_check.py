"""Completeness: the production solver against trying every combination.

On small random inventories the brute force lists every non-dominated alternative. The
production solver must find only non-dominated ones, the best value on every dimension, and all
of them when there are MAX_ALTERNATIVES or fewer; with equal scores, it counts the same number
of other options.
"""
import random

import pytest

from wwm_planner.domain import ARMOR_SLOTS, Piece, Profile, count_key
from wwm_planner.solving import (DIMENSIONS, MAX_ALTERNATIVES, BruteForceSolver, MilpSolver,
                                 SelectionRequest)
from wwm_planner.solving.alternatives import MAX_SAME_SCORE_COUNTED

POOL = ["Max Phys", "Power", "Crit", "Agility", "Min Phys", "Momentum", "Affinity", "Precision",
        "All Martial", "DMG vs Boss", "Max Silkbind", "Max Formless"]
# The two profiles count the same Formless line in different rows.
PATH, OTHER_PATH = "Silkbind", "Stonesplit"
SLOTS = ["Fan", "Umbrella", *ARMOR_SLOTS]


def random_piece(rng, name, slot, retunable):
    lines = (rng.choice(POOL), *rng.sample(POOL, 4))
    retuned_line = rng.choice([None, 2, 3, 4, 5]) if retunable else None
    return Piece(name, slot, lines, relayed=not retunable, retuned_line=retuned_line,
                 retune_history_known=rng.random() < 0.7)


def random_guide(rng, pieces, slots, path):
    """The counts of a random combination, with a few lines moved (sometimes Crit too)."""
    combination = [rng.choice([n for n in pieces if pieces[n].slot == s]) for s in slots]
    guide = {}
    for name in combination:
        for line in pieces[name].lines:
            row = count_key(line, path)
            guide[row] = guide.get(row, 0) + 1
    for _ in range(rng.randint(0, 4)):
        taken = rng.choice([row for row, count in guide.items() if count > 0])
        added = rng.choice(["Max Phys", "Power", "Momentum", "Agility", "Crit", "DMG vs Boss"])
        guide[taken] -= 1
        guide[added] = guide.get(added, 0) + 1
    return {row: count for row, count in guide.items() if count}


def random_case(seed, retunable_slots=()):
    rng = random.Random(seed)
    pieces = {}
    for slot in SLOTS:
        options = rng.choice([2, 3]) if slot in retunable_slots else rng.choice([1, 2])
        for number in range(options):
            name = f"{slot} {number}"
            pieces[name] = random_piece(rng, name, slot, slot in retunable_slots)
    equipped = [f"{slot} 0" for slot in SLOTS]
    profile = Profile("P", random_guide(rng, pieces, SLOTS, PATH), equipped, path=PATH)
    other = Profile("Q", random_guide(rng, pieces, SLOTS, OTHER_PATH), equipped,
                    path=OTHER_PATH)
    return SelectionRequest(profile, pieces, (other,))


def check_completeness(request):
    expected = {alternative.score: alternative for alternative in
                BruteForceSolver().alternatives(request)}
    found = {alternative.score: alternative for alternative in
             MilpSolver().alternatives(request)}
    assert set(found) <= set(expected), "the solver listed a dominated alternative"
    for dimension in DIMENSIONS:
        assert (min(getattr(score, dimension) for score in found)
                == min(getattr(score, dimension) for score in expected)), dimension
    if len(expected) <= MAX_ALTERNATIVES:
        assert set(found) == set(expected)
    for score, alternative in found.items():
        assert alternative.same_score_options == min(expected[score].same_score_options,
                                                     MAX_SAME_SCORE_COUNTED + 1)


@pytest.mark.parametrize("seed", range(30))
def test_without_retunes(seed):
    check_completeness(random_case(seed))


@pytest.mark.parametrize("seed", range(30, 50))
def test_with_retunes_in_two_slots(seed):
    check_completeness(random_case(seed, retunable_slots=("Disc", "Bracer")))
